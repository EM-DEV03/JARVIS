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
        self._indexed_hits: list[MemoryHit] = []

    def save(self, conversation: Conversation) -> None:
        self._conversations[conversation.id] = conversation
        self._indexed_hits.extend(
            MemoryHit(conversation.id, item) for item in conversation.messages
        )

    def add_indexed_hit(self, hit: MemoryHit) -> None:
        """Añade resultados controlados para probar el contrato de búsqueda."""

        self._indexed_hits.append(hit)

    def get(self, conversation_id: UUID) -> Conversation | None:
        return self._conversations.get(conversation_id)

    def search(self, query: str, *, limit: int) -> tuple[MemoryHit, ...]:
        if not isinstance(query, str):
            raise TypeError("query must be str")
        if not query.strip():
            raise ValueError("query must not be blank")
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise TypeError("limit must be int")
        if limit <= 0:
            raise ValueError("limit must be positive")

        query_lower = query.casefold()
        matching_hits = [
            hit
            for hit in self._indexed_hits
            if query_lower in hit.message.content.casefold()
        ]

        unique: dict[UUID, MemoryHit] = {}
        for hit in matching_hits:
            current = unique.get(hit.message.id)
            if current is None or self._candidate_is_better(hit, current):
                unique[hit.message.id] = hit

        ordered = sorted(unique.values(), key=self._ordering_key)
        return tuple(ordered[:limit])

    @staticmethod
    def _tie_break_key(hit: MemoryHit) -> tuple[float, str, str]:
        return (
            -hit.message.created_at.timestamp(),
            str(hit.conversation_id),
            str(hit.message.id),
        )

    @classmethod
    def _candidate_is_better(
        cls,
        candidate: MemoryHit,
        current: MemoryHit,
    ) -> bool:
        candidate_score = candidate.relevance_score
        current_score = current.relevance_score

        if candidate_score is not None and current_score is None:
            return True
        if candidate_score is None and current_score is not None:
            return False
        if candidate_score is not None and current_score is not None:
            if candidate_score != current_score:
                return candidate_score > current_score

        return cls._tie_break_key(candidate) < cls._tie_break_key(current)

    @staticmethod
    def _ordering_key(hit: MemoryHit) -> tuple[bool, float, float, str, str]:
        return (
            hit.relevance_score is None,
            0.0 if hit.relevance_score is None else -hit.relevance_score,
            -hit.message.created_at.timestamp(),
            str(hit.conversation_id),
            str(hit.message.id),
        )


def timestamp(minute: int) -> datetime:
    return datetime(2026, 12, 21, 12, minute, tzinfo=timezone.utc)


def fixed_uuid(value: int) -> UUID:
    return UUID(int=value)


def message(
    content: str,
    minute: int,
    message_id: UUID | None = None,
) -> Message:
    return Message.create(
        id=uuid4() if message_id is None else message_id,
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


@pytest.mark.parametrize(
    ("query", "limit", "error_type"),
    [
        ("", 1, ValueError),
        ("   ", 1, ValueError),
        ("query", 0, ValueError),
        ("query", -1, ValueError),
        (None, 1, TypeError),
        (123, 1, TypeError),
        ("query", 1.5, TypeError),
        ("query", True, TypeError),
        ("query", "1", TypeError),
    ],
)
def test_memory_search_rejects_invalid_query_and_limit(
    query: object,
    limit: object,
    error_type: type[Exception],
) -> None:
    with pytest.raises(error_type):
        InMemoryMemoryRepository().search(query, limit=limit)  # type: ignore[arg-type]


def test_duplicate_scores_keep_the_highest_score() -> None:
    repository = InMemoryMemoryRepository()
    shared_message = message("duplicado puntuado", 1, fixed_uuid(100))
    first_conversation_id = fixed_uuid(1)
    second_conversation_id = fixed_uuid(2)
    repository.add_indexed_hit(
        MemoryHit(first_conversation_id, shared_message, relevance_score=0.25)
    )
    repository.add_indexed_hit(
        MemoryHit(second_conversation_id, shared_message, relevance_score=0.90)
    )

    hits = repository.search("puntuado", limit=10)

    assert len(hits) == 1
    assert hits[0].relevance_score == 0.90
    assert hits[0].conversation_id == second_conversation_id


def test_numeric_score_takes_precedence_over_none() -> None:
    repository = InMemoryMemoryRepository()
    shared_message = message("duplicado mixto", 1, fixed_uuid(101))
    repository.add_indexed_hit(MemoryHit(fixed_uuid(2), shared_message))
    repository.add_indexed_hit(
        MemoryHit(fixed_uuid(1), shared_message, relevance_score=0.50)
    )

    hits = repository.search("mixto", limit=10)

    assert len(hits) == 1
    assert hits[0].relevance_score == 0.50
    assert hits[0].conversation_id == fixed_uuid(1)


def test_duplicate_none_scores_use_deterministic_tie_breaking() -> None:
    repository = InMemoryMemoryRepository()
    shared_message = message("duplicado sin puntuacion", 1, fixed_uuid(102))
    repository.add_indexed_hit(MemoryHit(fixed_uuid(2), shared_message))
    repository.add_indexed_hit(MemoryHit(fixed_uuid(1), shared_message))

    hits = repository.search("puntuacion", limit=10)

    assert len(hits) == 1
    assert hits[0].relevance_score is None
    assert hits[0].conversation_id == fixed_uuid(1)


def test_memory_search_orders_scores_descending() -> None:
    repository = InMemoryMemoryRepository()
    for message_id, score in ((201, 0.20), (202, 0.90), (203, 0.50)):
        repository.add_indexed_hit(
            MemoryHit(
                fixed_uuid(1),
                message("orden puntuacion", 1, fixed_uuid(message_id)),
                relevance_score=score,
            )
        )

    hits = repository.search("puntuacion", limit=10)

    assert [hit.relevance_score for hit in hits] == [0.90, 0.50, 0.20]


def test_memory_search_places_unscored_results_after_scored_results() -> None:
    repository = InMemoryMemoryRepository()
    repository.add_indexed_hit(
        MemoryHit(fixed_uuid(1), message("orden mixto", 10))
    )
    repository.add_indexed_hit(
        MemoryHit(
            fixed_uuid(2),
            message("orden mixto", 1, fixed_uuid(301)),
            relevance_score=0.01,
        )
    )

    hits = repository.search("mixto", limit=10)

    assert hits[0].relevance_score == 0.01
    assert hits[1].relevance_score is None


def test_equal_scores_order_by_message_date_descending() -> None:
    repository = InMemoryMemoryRepository()
    for message_id, minute in ((401, 1), (402, 3), (403, 2)):
        repository.add_indexed_hit(
            MemoryHit(
                fixed_uuid(1),
                message("orden fecha", minute, fixed_uuid(message_id)),
                relevance_score=0.5,
            )
        )

    hits = repository.search("fecha", limit=10)

    assert [hit.message.created_at.minute for hit in hits] == [3, 2, 1]


def test_equal_scores_and_dates_order_by_conversation_id_ascending() -> None:
    repository = InMemoryMemoryRepository()
    repository.add_indexed_hit(
        MemoryHit(
            fixed_uuid(2),
            message("orden conversacion", 1, fixed_uuid(501)),
            relevance_score=0.5,
        )
    )
    repository.add_indexed_hit(
        MemoryHit(
            fixed_uuid(1),
            message("orden conversacion", 1, fixed_uuid(502)),
            relevance_score=0.5,
        )
    )

    hits = repository.search("conversacion", limit=10)

    assert [hit.conversation_id for hit in hits] == [fixed_uuid(1), fixed_uuid(2)]


def test_equal_scores_dates_and_conversations_order_by_message_id() -> None:
    repository = InMemoryMemoryRepository()
    repository.add_indexed_hit(
        MemoryHit(
            fixed_uuid(1),
            message("orden mensaje", 1, fixed_uuid(602)),
            relevance_score=0.5,
        )
    )
    repository.add_indexed_hit(
        MemoryHit(
            fixed_uuid(1),
            message("orden mensaje", 1, fixed_uuid(601)),
            relevance_score=0.5,
        )
    )

    hits = repository.search("mensaje", limit=10)

    assert [hit.message.id for hit in hits] == [fixed_uuid(601), fixed_uuid(602)]


def test_memory_search_is_reproducible_across_successive_runs() -> None:
    repository = InMemoryMemoryRepository()
    for message_id, conversation_id, score in (
        (701, 3, None),
        (702, 1, 0.5),
        (703, 2, 0.5),
        (704, 4, 0.9),
    ):
        repository.add_indexed_hit(
            MemoryHit(
                fixed_uuid(conversation_id),
                message("resultado repetible", 5, fixed_uuid(message_id)),
                relevance_score=score,
            )
        )

    results = [repository.search("repetible", limit=10) for _ in range(5)]

    assert all(result == results[0] for result in results)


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

