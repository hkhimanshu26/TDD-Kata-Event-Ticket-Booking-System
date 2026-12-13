"""Authentication services for user registration and password verification."""

import hashlib
import hmac
import secrets
from datetime import UTC

from sqlalchemy.orm import Session

from app.domain.auth_rules import normalize_email, validate_password
from app.models.user import User

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SALT_BYTES = 16
_KEY_BYTES = 32


def _hash_password(password: str) -> str:
    """Hash a password with scrypt and a fresh random salt."""
    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_KEY_BYTES,
    )
    return "scrypt$" + str(_SCRYPT_N) + "$" + salt.hex() + "$" + digest.hex()


def verify_password(password: str, password_hash: str) -> bool:
    """Return whether a password matches a stored scrypt hash."""
    try:
        algorithm, n_value, salt_hex, digest_hex = password_hash.split("$", 3)
        if algorithm != "scrypt":
            return False
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n_value),
            r=_SCRYPT_R,
            p=_SCRYPT_P,
            dklen=len(expected),
        )
    except (AttributeError, TypeError, ValueError):
        return False

    return hmac.compare_digest(actual, expected)


def register_user(db: Session, email: object, password: object) -> User:
    """Validate, hash, and persist a new user account."""
    normalized_email = normalize_email(email)
    validate_password(password)

    existing_user = db.query(User).filter_by(email=normalized_email).first()
    if existing_user is not None:
        raise ValueError("This email is already registered.")

    user = User(
        email=normalized_email,
        password_hash=_hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user



def authenticate_user(db: Session, email: object, password: object) -> User | None:
    """Return the matching user when the supplied credentials are valid."""
    try:
        normalized_email = normalize_email(email)
    except (TypeError, ValueError):
        return None

    if not isinstance(password, str):
        return None

    user = db.query(User).filter_by(email=normalized_email).first()
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user


def create_access_token(
    user_id: int,
    secret_key: str | None = None,
    expires_delta=None,
) -> str:
    """Create a signed JWT containing the user's ID and an expiry timestamp."""
    import os
    from datetime import datetime, timedelta

    from jose import jwt

    signing_key = secret_key or os.getenv("JWT_SECRET_KEY")
    if not signing_key:
        raise ValueError("JWT_SECRET_KEY must be configured before creating access tokens.")
    lifetime = expires_delta or timedelta(minutes=30)
    expires_at = datetime.now(UTC) + lifetime
    payload = {"sub": str(user_id), "exp": expires_at}
    return jwt.encode(payload, signing_key, algorithm="HS256")
