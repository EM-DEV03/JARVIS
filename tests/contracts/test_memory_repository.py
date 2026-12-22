"""Pruebas de contrato de memoria con un simulador solo de tests."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from jarvis.domain.entities import Conversation, Message
from jarvis.domain.value_objects import MessageRole
from jarvis.ports.memory_repository import MemoryHit, MemoryRepository


class InMemoryMemoryRepository:
    """Simulador de contrato; no forma parte de la aplicación."""

    def __init__(self) -> None:
        self._conversations: dict[UUID, Conversation] = {}

    def save(self, conversation: Conversation) -> None:
        self._conversations[conversation.id] = conversation

    def get(self, conversation_id: UUID) -> Conversation | None:
        return self._conversations.get(conversation_id)

    def search(self, query: str, *, limit: int) -> tuple[MemoryHit, ...]:
        if not query.strip():
            raise ValueError("Query must not be blank")
        if limit <= 0:
            raise ValueError("Limit must be positive")

        query_lower = query.casefold()
        hits: list[MemoryHit] = []
        for conversation in self._conversations.values():
            for message in conversation.messages:
                if query_lower in message.content.casefold():
                    hits.append(MemoryHit(conversation.id, message))

        unique: dict[UUID, MemoryHit] = {}
        for hit in hits:
            unique.setdefault(hit.message.id, hit)

        ordered = sorted(
            unique.values(),
            key=lambda hit: (
                1 if hit.relevance_score is None else 0,
                0.0 if hit.relevance_score is None else -hit.relevance_score,
                -hit.message.created_at.timestamp(),
                str(hit.conversation_id),
                str(hit.message.id),
            ),
        )
        return tuple(ordered[:limit])


def timestamp(minute: int) -> datetime:
    return datetime(2026, 12, 21, 12, minute, tzinfo=timezone.utc)


def message(content: str, minute: int) -> Message:
    return Message.create(
        id=uuid4(),
        role=MessageRole.USER,
        content=content,
        created_at=timestamp(minute),
    )


def test_memory_repository_simulator_satisfies_protocol_shape() -> None:
    assert isinstance(InMemoryMemoryRepository(), MemoryRepository)


def test_memory_repository_saves_and_recovers_complete_conversation() -> None:
    repository = InMemoryMemoryRepository()
    conversation = Conversation.create(id=uuid4(), created_at=timestamp(0))
    first = message("primer mensaje", 1)
    conversation.add_message(first)

    repository.save(conversation)
    recovered = repository.get(conversation.id)

    assert recovered is conversation
    assert recovered is not None
    assert recovered.messages == (first,)


def test_memory_search_identifies_origin_and_respects_limit() -> None:
    repository = InMemoryMemoryRepository()
    first_conversation = Conversation.create(id=uuid4(), created_at=timestamp(0))
    second_conversation = Conversation.create(id=uuid4(), created_at=timestamp(0))
    first_conversation.add_message(message("JARVIS recuerda este dato", 1))
    second_conversation.add_message(message("JARVIS recuerda otro dato", 2))
    repository.save(first_conversation)
    repository.save(second_conversation)

    hits = repository.search("JARVIS", limit=1)

    assert len(hits) == 1
    assert hits[0].conversation_id == second_conversation.id


def test_memory_search_is_deduplicated_and_stably_ordered() -> None:
    repository = InMemoryMemoryRepository()
    conversation = Conversation.create(id=uuid4(), created_at=timestamp(0))
    first = message("mismo termino", 1)
    second = message("mismo termino", 1)
    conversation.add_message(first)
    conversation.add_message(second)
    repository.save(conversation)

    first_result = repository.search("termino", limit=10)
    second_result = repository.search("termino", limit=10)

    assert len({hit.message.id for hit in first_result}) == len(first_result)
    assert first_result == second_result
    assert [hit.message.id for hit in first_result] == sorted(
        [first.id, second.id],
        key=str,
    )


def test_memory_hit_preserves_absent_score_and_is_immutable() -> None:
    hit = MemoryHit(
        conversation_id=uuid4(),
        message=message("resultado", 1),
    )

    assert hit.relevance_score is None
    with pytest.raises((AttributeError, TypeError)):
        hit.relevance_score = 1.0  # type: ignore[misc]


@pytest.mark.parametrize("score", [True, False, math.nan, math.inf, -math.inf])
def test_memory_hit_rejects_boolean_and_non_finite_scores(score: object) -> None:
    with pytest.raises(ValueError):
        MemoryHit(
            conversation_id=uuid4(),
            message=message("resultado", 1),
            relevance_score=score,  # type: ignore[arg-type]
        )


def test_memory_hit_normalizes_finite_numeric_score_to_float() -> None:
    hit = MemoryHit(
        conversation_id=uuid4(),
        message=message("resultado", 1),
        relevance_score=3,
    )

    assert hit.relevance_score == 3.0
    assert isinstance(hit.relevance_score, float)

