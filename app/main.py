"""FastAPI entry point for the ArogyaMitra-AI backend."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from app.assistant import generate_health_reply
from app.auth import auth_router, dashboard_router
from app.config import get_settings
from app.conversation import session_store
from app.database import init_db
from app.safety import LANGUAGE_NAMES, SAFETY_DISCLAIMER, SUPPORTED_LANGUAGES

settings = get_settings()

SupportedLanguage = Literal["en", "te", "hi", "kn", "ta", "ml"]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite/SQLAlchemy tables once on startup."""
    init_db()
    yield


class ChatRequest(BaseModel):
    """Validated request body for POST /api/chat."""

    message: str = Field(
        ...,
        min_length=1,
        max_length=settings.ai_max_message_length,
        description="Patient's general health question.",
    )
    language: SupportedLanguage = Field(
        default="en",
        description="Preferred response language code: en, te, hi, kn, ta, or ml.",
    )
    session_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Optional ephemeral session ID for multi-turn symptom context.",
    )
    reset_context: bool = Field(
        default=False,
        description="Set true to clear prior session context before processing.",
    )

    @field_validator("message")
    @classmethod
    def validate_non_blank_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty or whitespace only.")
        return cleaned


class SafetyPolicy(BaseModel):
    """Explicit safety guarantees attached to every chat response."""

    independent_diagnosis_allowed: bool = False
    medicine_prescription_allowed: bool = False


class GuidanceSection(BaseModel):
    """Structured section inside a health information response."""

    heading: str
    items: List[str]


class ChatResponse(BaseModel):
    """Structured response body returned by POST /api/chat."""

    session_id: str
    language: SupportedLanguage
    category: Literal[
        "general_info",
        "emergency",
        "diagnosis_or_prescription_request",
    ]
    source: Literal[
        "safety_guard",
        "fallback",
        "ai_provider",
        "session_recall",
        "status_update",
        "session_reset",
    ]
    urgent: bool
    requires_professional_care: bool
    provider: str
    provider_configured: bool
    provider_error: bool = False
    topic: Optional[str] = None
    intro: Optional[str] = None
    mode_note: Optional[str] = None
    escalation_note: Optional[str] = None
    sections: List[GuidanceSection] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)
    trusted_sources: List[str] = Field(default_factory=list)
    conversation_context: Dict[str, Any] = Field(default_factory=dict)
    reply: str
    disclaimer: str
    safety_policy: SafetyPolicy


app = FastAPI(
    title=settings.app_name,
    description=(
        "Multilingual starter API for ArogyaMitra-AI. Provides general health "
        "information only—no independent diagnosis or medicine prescriptions."
    ),
    version="0.3.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(dashboard_router)


@app.get("/health", tags=["system"])
def health_check() -> Dict[str, Any]:
    """Basic health endpoint confirming the backend is running."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.app_env,
        "database_configured": settings.database_configured,
        "auth_storage": "postgresql" if settings.database_configured else "sqlite",
        "assistant": {
            "provider": settings.normalized_ai_provider,
            "configured": settings.ai_configured,
            "supported_languages": list(SUPPORTED_LANGUAGES),
        },
        "safety_policy": {
            "independent_diagnosis_allowed": False,
            "medicine_prescription_allowed": False,
            "disclaimer": SAFETY_DISCLAIMER,
        },
    }


@app.get("/api/assistant/info", tags=["assistant"])
def assistant_info() -> Dict[str, Any]:
    """Return safe, non-secret assistant configuration metadata."""
    return {
        "provider": settings.normalized_ai_provider,
        "configured": settings.ai_configured,
        "supported_languages": [
            {"code": code, "name": LANGUAGE_NAMES[code]} for code in SUPPORTED_LANGUAGES
        ],
        "max_message_length": settings.ai_max_message_length,
        "safety_policy": {
            "independent_diagnosis_allowed": False,
            "medicine_prescription_allowed": False,
            "disclaimer": SAFETY_DISCLAIMER,
        },
    }


@app.post("/api/chat", response_model=ChatResponse, tags=["assistant"])
def chat_with_assistant(payload: ChatRequest) -> Dict[str, Any]:
    """Answer general health questions safely with multi-turn session context."""
    return generate_health_reply(
        message=payload.message,
        language=payload.language,
        settings=settings,
        session_id=payload.session_id,
        reset_context=payload.reset_context,
    )


@app.delete("/api/chat/session/{session_id}", tags=["assistant"])
def clear_chat_session(session_id: str) -> Dict[str, Any]:
    """Clear ephemeral in-memory conversation context for the given session."""
    cleared = session_store.clear(session_id)
    return {"cleared": cleared}


# Serve the lightweight HTML/CSS/JS frontend if present.
# Registered after API routes so /health, /docs, and /api/* always take priority.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
