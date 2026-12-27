"""Patient authentication and protected dashboard routes for ArogyaMitra-AI.

Uses server-side opaque session tokens stored as SHA-256 hashes in SQLite and
delivered via HttpOnly, SameSite=Lax cookies. No plain-text passwords or raw
session tokens are ever stored in the database.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Patient, PatientSession, get_db, utc_now
from app.safety import LANGUAGE_NAMES, SAFETY_DISCLAIMER, SUPPORTED_LANGUAGES
from app.security import (
    dummy_verify,
    generate_session_token,
    hash_password,
    hash_session_token,
    normalize_and_validate_email,
    validate_password_strength,
    verify_password,
)

SupportedLanguage = Literal["en", "te", "hi", "kn", "ta", "ml"]

auth_router = APIRouter(prefix="/api/auth", tags=["auth"])
dashboard_router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


class RegisterRequest(BaseModel):
    """Validated patient registration request—no unnecessary medical fields."""

    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    preferred_language: SupportedLanguage = "en"

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        return cleaned

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        return normalize_and_validate_email(value)

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return validate_password_strength(value)


class LoginRequest(BaseModel):
    """Validated patient login request."""

    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return normalize_and_validate_email(value)


class UpdatePreferencesRequest(BaseModel):
    """Allow authenticated patients to update basic non-medical preferences."""

    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    preferred_language: Optional[SupportedLanguage] = None

    @field_validator("full_name")
    @classmethod
    def clean_optional_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        return cleaned


class PatientPublic(BaseModel):
    """Safe patient profile representation (never includes password_hash)."""

    id: int
    full_name: str
    email: str
    preferred_language: SupportedLanguage
    created_at: str


def _format_utc(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat() + "Z"


def _serialize_patient(patient: Patient) -> Dict[str, Any]:
    return {
        "id": patient.id,
        "full_name": patient.full_name,
        "email": patient.email,
        "preferred_language": patient.preferred_language,
        "created_at": _format_utc(patient.created_at),
    }


def _create_session_and_set_cookie(
    db: Session, patient: Patient, response: Response
) -> PatientSession:
    settings = get_settings()
    now = utc_now()

    # Clean up expired sessions for this patient to keep SQLite small.
    db.execute(
        delete(PatientSession).where(
            PatientSession.patient_id == patient.id,
            PatientSession.expires_at <= now,
        )
    )

    raw_token = generate_session_token()
    expires_at = now + timedelta(hours=settings.session_ttl_hours)

    session_row = PatientSession(
        token_hash=hash_session_token(raw_token),
        patient_id=patient.id,
        created_at=now,
        expires_at=expires_at,
    )
    db.add(session_row)
    db.commit()
    db.refresh(session_row)

    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )
    return session_row


def _lookup_active_session(
    request: Request, db: Session
) -> Optional[PatientSession]:
    settings = get_settings()
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        return None

    token_hash = hash_session_token(raw_token)
    session_row = db.execute(
        select(PatientSession).where(PatientSession.token_hash == token_hash)
    ).scalar_one_or_none()

    if session_row is None:
        return None

    if session_row.expires_at <= utc_now():
        db.delete(session_row)
        db.commit()
        return None

    return session_row


def get_current_session(
    request: Request, db: Session = Depends(get_db)
) -> PatientSession:
    """Protect routes by requiring a valid, non-expired session cookie."""
    session_row = _lookup_active_session(request, db)
    if session_row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in to continue.",
        )
    return session_row


def get_current_patient(
    session_row: PatientSession = Depends(get_current_session),
) -> Patient:
    """Return the authenticated Patient for the active session."""
    return session_row.patient


@auth_router.get("/session")
def session_status(request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Non-error session check used by the homepage to render signed-in/out UI."""
    session_row = _lookup_active_session(request, db)
    if session_row is None:
        return {"authenticated": False, "patient": None}
    return {
        "authenticated": True,
        "patient": _serialize_patient(session_row.patient),
        "session_expires_at": _format_utc(session_row.expires_at),
    }


@auth_router.post("/register", status_code=status.HTTP_201_CREATED)
def register_patient(
    payload: RegisterRequest, response: Response, db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Create a new patient account with a salted scrypt password hash."""
    existing = db.execute(
        select(Patient).where(Patient.email == payload.email)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    patient = Patient(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        preferred_language=payload.preferred_language,
    )
    db.add(patient)

    try:
        db.commit()
        db.refresh(patient)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    session_row = _create_session_and_set_cookie(db, patient, response)
    return {
        "message": "Account created successfully.",
        "patient": _serialize_patient(patient),
        "session_expires_at": _format_utc(session_row.expires_at),
    }


@auth_router.post("/login")
def login_patient(
    payload: LoginRequest, response: Response, db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Verify credentials and issue a fresh HttpOnly session cookie."""
    patient = db.execute(
        select(Patient).where(Patient.email == payload.email)
    ).scalar_one_or_none()

    if patient is None:
        dummy_verify(payload.password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not verify_password(payload.password, patient.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    session_row = _create_session_and_set_cookie(db, patient, response)
    return {
        "message": "Signed in successfully.",
        "patient": _serialize_patient(patient),
        "session_expires_at": _format_utc(session_row.expires_at),
    }


@auth_router.post("/logout")
def logout_patient(
    request: Request, response: Response, db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Revoke the active session in SQLite and clear the browser cookie."""
    settings = get_settings()
    raw_token = request.cookies.get(settings.session_cookie_name)
    if raw_token:
        db.execute(
            delete(PatientSession).where(
                PatientSession.token_hash == hash_session_token(raw_token)
            )
        )
        db.commit()

    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return {"message": "Logged out successfully."}


@auth_router.get("/me", response_model=PatientPublic)
def get_me(patient: Patient = Depends(get_current_patient)) -> Dict[str, Any]:
    """Protected endpoint returning the authenticated patient profile."""
    return _serialize_patient(patient)


@dashboard_router.get("")
def get_dashboard(
    session_row: PatientSession = Depends(get_current_session),
) -> Dict[str, Any]:
    """Protected patient dashboard returning minimal profile and platform info."""
    settings = get_settings()
    patient = session_row.patient
    return {
        "patient": _serialize_patient(patient),
        "session_expires_at": _format_utc(session_row.expires_at),
        "assistant": {
            "provider": settings.normalized_ai_provider,
            "configured": settings.ai_configured,
        },
        "supported_languages": [
            {"code": code, "name": LANGUAGE_NAMES[code]} for code in SUPPORTED_LANGUAGES
        ],
        "privacy_notice": (
            "For your privacy, this starter account stores only your name, email, "
            "salted password hash, and preferred language. No medical records or "
            "diagnoses are saved."
        ),
        "safety_policy": {
            "independent_diagnosis_allowed": False,
            "medicine_prescription_allowed": False,
            "disclaimer": SAFETY_DISCLAIMER,
        },
    }


@dashboard_router.patch("/preferences", response_model=PatientPublic)
def update_preferences(
    payload: UpdatePreferencesRequest,
    patient: Patient = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Protected endpoint to update basic name or preferred language."""
    if payload.full_name is not None:
        patient.full_name = payload.full_name
    if payload.preferred_language is not None:
        patient.preferred_language = payload.preferred_language

    patient.updated_at = utc_now()
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return _serialize_patient(patient)
