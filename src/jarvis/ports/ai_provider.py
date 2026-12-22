"""Contrato asíncrono y errores seguros para proveedores de IA."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from jarvis.domain.entities import Message


_KNOWN_ERROR_CODES = frozenset(
    {
        "provider_error",
        "timeout",
        "unavailable",
        "authentication_failed",
        "invalid_response",
    }
)


class AIProviderError(Exception):
    """Error seguro y estable expuesto por el contrato de IA."""

    def __init__(self, reason_code: str = "provider_error") -> None:
        safe_code = (
            reason_code if reason_code in _KNOWN_ERROR_CODES else "provider_error"
        )
        self.reason_code = safe_code
        super().__init__(f"AI provider error: {safe_code}")


class ProviderUnavailableError(AIProviderError):
    """El proveedor no está disponible."""

    def __init__(self) -> None:
        super().__init__("unavailable")


class ProviderTimeoutError(AIProviderError):
    """La solicitud excedió el tiempo configurado."""

    def __init__(self, timeout_seconds: float | None = None) -> None:
        self.timeout_seconds = timeout_seconds
        super().__init__("timeout")


class ProviderAuthenticationError(AIProviderError):
    """El proveedor rechazó la autenticación."""

    def __init__(self) -> None:
        super().__init__("authentication_failed")


class InvalidProviderResponseError(AIProviderError):
    """La respuesta del proveedor no cumple el contrato esperado."""

    def __init__(self) -> None:
        super().__init__("invalid_response")


@dataclass(frozen=True, slots=True)
class AIResponse:
    """Respuesta normalizada sin transportar el cuerpo externo del proveedor."""

    content: str = field(repr=False)
    model: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.content, str) or not self.content.strip():
            raise InvalidProviderResponseError()
        if self.model is not None and (
            not isinstance(self.model, str) or not self.model.strip()
        ):
            raise InvalidProviderResponseError()


@runtime_checkable
class AIProvider(Protocol):
    """Contrato independiente de cualquier proveedor concreto."""

    async def complete(
        self,
        messages: Sequence[Message],
        *,
        timeout_seconds: float | None = None,
    ) -> AIResponse:
        """Genera una respuesta; la configuración real vive en infraestructura.

        Implementations must let ``asyncio.CancelledError`` propagate instead
        of wrapping cancellation in ``AIProviderError``.
        """

        ...

