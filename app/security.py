"""Security helpers using Python's built-in cryptographic libraries.

Uses OpenSSL-backed hashlib.scrypt with a random per-user salt and
constant-time hmac.compare_digest verification—no extra packages required.
"""

import hashlib
import hmac
import re
import secrets

SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SALT_BYTES = 16

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using scrypt with a random salt."""
    salt = secrets.token_bytes(SALT_BYTES)
    derived = hashlib.scrypt(
        plain_password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${derived.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a password against a stored scrypt hash in constant time."""
    try:
        algorithm, n_str, r_str, p_str, salt_hex, expected_hex = stored_hash.split("$")
        if algorithm != "scrypt":
            return False
        derived = hashlib.scrypt(
            plain_password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n_str),
            r=int(r_str),
            p=int(p_str),
            dklen=len(bytes.fromhex(expected_hex)),
        )
        return hmac.compare_digest(derived.hex(), expected_hex)
    except (ValueError, TypeError):
        return False


# Used to equalize timing when a login email does not exist.
_DUMMY_PASSWORD_HASH = hash_password("ArogyaMitraDummy1")


def dummy_verify(plain_password: str) -> None:
    """Perform a constant-cost hash check for unknown email addresses."""
    verify_password(plain_password, _DUMMY_PASSWORD_HASH)


def generate_session_token() -> str:
    """Generate a cryptographically secure opaque session token."""
    return secrets.token_urlsafe(32)


def hash_session_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest stored in the database for a session token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def normalize_and_validate_email(email: str) -> str:
    """Normalize an email address and enforce basic format validation."""
    cleaned = email.strip().lower()
    if not cleaned or len(cleaned) > 254 or not EMAIL_PATTERN.match(cleaned):
        raise ValueError("Please enter a valid email address.")
    return cleaned


def validate_password_strength(password: str) -> str:
    """Require at least 8 characters including both a letter and a number."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(password) > 128:
        raise ValueError("Password must be 128 characters or fewer.")
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        raise ValueError("Password must include at least one letter and one number.")
    return password
