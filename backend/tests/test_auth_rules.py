"""Test-first specifications for registration input validation.

These tests intentionally precede the implementation in app.domain.auth_rules.
The first run should be RED because that module does not exist yet.
"""
import pytest

from app.domain.auth_rules import AuthRuleError, normalize_email, validate_password


@pytest.mark.parametrize(
    ("email", "expected"),
    [
        ("student@example.com", "student@example.com"),
        ("  Student@Example.COM  ", "student@example.com"),
    ],
)
def test_normalize_email_trims_whitespace_and_uses_lowercase(email, expected):
    assert normalize_email(email) == expected


@pytest.mark.parametrize("email", ["", "not-an-email", "missing-domain@", None, 123])
def test_normalize_email_rejects_invalid_values(email):
    with pytest.raises(AuthRuleError, match="valid email"):
        normalize_email(email)


def test_password_accepts_at_least_eight_characters():
    validate_password("secure123")


@pytest.mark.parametrize("password", ["", "short7", "1234567", None, 123])
def test_password_rejects_values_shorter_than_eight_or_non_strings(password):
    with pytest.raises(AuthRuleError, match="at least 8 characters"):
        validate_password(password)
