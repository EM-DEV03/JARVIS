"""Excepciones estables para las reglas del dominio."""

from __future__ import annotations

import re


_SAFE_CODE_PATTERN = re.compile(r"^[a-z0-9_.-]+$")


def _safe_code(value: str, fallback: str) -> str:
    if isinstance(value, str) and _SAFE_CODE_PATTERN.fullmatch(value):
        return value
    return fallback


class DomainError(Exception):
    """Clase base para errores producidos por invariantes del dominio."""


class DomainValidationError(DomainError):
    """Error de validación sin incluir el valor sensible que lo provocó."""

    def __init__(self, field: str, reason_code: str) -> None:
        safe_field = _safe_code(field, "unknown")
        safe_reason = _safe_code(reason_code, "invalid")
        self.field = safe_field
        self.reason_code = safe_reason
        super().__init__(f"Invalid {safe_field}: {safe_reason}")


class InvalidMessageError(DomainValidationError):
    """El mensaje incumple una regla del dominio."""


class InvalidConversationError(DomainValidationError):
    """La conversación o su agregado incumple una regla del dominio."""


class DuplicateMessageError(DomainError):
    """La conversación ya contiene un mensaje con el mismo identificador."""

    def __init__(self) -> None:
        super().__init__("Conversation already contains this message")

