"""Contrato de memoria independiente de SQLite y FTS5."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol, runtime_checkable
from uuid import UUID

from jarvis.domain.entities import Conversation, Message
from jarvis.domain.value_objects import ConversationId


class MemoryRepositoryError(Exception):
    """Error estable del contrato de memoria sin detalles de infraestructura."""

    def __init__(self) -> None:
        super().__init__("Memory repository error")


@dataclass(frozen=True, slots=True)
class MemoryHit:
    """Resultado inmutable de recuperar un mensaje y su conversación de origen."""

    conversation_id: ConversationId
    message: Message
    relevance_score: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.conversation_id, UUID):
            raise ValueError("Invalid memory hit conversation id")
        if not isinstance(self.message, Message):
            raise ValueError("Invalid memory hit message")
        if self.relevance_score is None:
            return
        if isinstance(self.relevance_score, bool) or not isinstance(
            self.relevance_score,
            (int, float),
        ):
            raise ValueError("Invalid memory hit relevance score")
        try:
            normalised_score = float(self.relevance_score)
        except (OverflowError, ValueError):
            raise ValueError("Invalid memory hit relevance score") from None
        if not math.isfinite(normalised_score):
            raise ValueError("Invalid memory hit relevance score")
        object.__setattr__(self, "relevance_score", normalised_score)


@runtime_checkable
class MemoryRepository(Protocol):
    """Contrato de memoria que no conoce la tecnología de persistencia."""

    def save(self, conversation: Conversation) -> None:
        """Guarda el agregado completo."""

        ...

    def get(self, conversation_id: ConversationId) -> Conversation | None:
        """Recupera el agregado completo o None si no existe."""

        ...

    def search(
        self,
        query: str,
        *,
        limit: int,
    ) -> tuple[MemoryHit, ...]:
        """Busca resultados deduplicados y ordenados de forma estable.

        Los resultados puntuados se ordenan por puntuación descendente, seguidos
        por los no puntuados. Los empates se resuelven por fecha descendente,
        conversation_id ascendente y message_id ascendente. El repositorio no
        debe inventar una puntuación cuando el motor no la proporciona. ``query``
        debe ser texto no vacío y ``limit`` un entero positivo que no sea bool;
        los tipos incorrectos producen TypeError y los valores inválidos
        producen ValueError.
        """

        ...

