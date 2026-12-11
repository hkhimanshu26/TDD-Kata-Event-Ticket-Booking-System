"""Pure validation rules for authentication inputs."""

from email_validator import EmailNotValidError, validate_email


class AuthRuleError(ValueError):
    """Raised when registration input violates an authentication rule."""


def normalize_email(email: object) -> str:
    """Validate an email address and return its normalized lowercase form."""
    if not isinstance(email, str) or not email.strip():
        raise AuthRuleError("Please provide a valid email address.")

    candidate = email.strip().lower()
    try:
        result = validate_email(candidate, check_deliverability=False)
    except EmailNotValidError as exc:
        raise AuthRuleError("Please provide a valid email address.") from exc

    return result.normalized.lower()


def validate_password(password: object) -> None:
    """Require a string password containing at least eight characters."""
    if not isinstance(password, str) or len(password) < 8:
        raise AuthRuleError("Password must contain at least 8 characters.")
