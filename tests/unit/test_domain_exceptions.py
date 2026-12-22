"""Pruebas de la jerarquia y mensajes seguros de errores de dominio."""

from jarvis.domain.exceptions import (
    DomainError,
    DomainValidationError,
    DuplicateMessageError,
    InvalidMessageError,
)


def test_validation_errors_are_domain_errors() -> None:
    error = InvalidMessageError("metadata", "sensitive_key")

    assert isinstance(error, DomainValidationError)
    assert isinstance(error, DomainError)
    assert error.field == "metadata"
    assert error.reason_code == "sensitive_key"


def test_domain_error_does_not_include_untrusted_values() -> None:
    error = InvalidMessageError("content", "non_blank_required")

    assert "API_KEY_VALUE" not in str(error)
    assert "sensitive conversation content" not in str(error)


def test_duplicate_message_error_has_a_safe_message() -> None:
    error = DuplicateMessageError()

    assert str(error) == "Conversation already contains this message"

