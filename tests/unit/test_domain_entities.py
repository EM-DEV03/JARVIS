"""Pruebas unitarias de las entidades y objetos de valor de D2."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from jarvis.domain.entities import Conversation, Message
from jarvis.domain.exceptions import (
    DuplicateMessageError,
    InvalidConversationError,
    InvalidMessageError,
)
from jarvis.domain.value_objects import MessageRole


def utc_timestamp(minute: int = 0) -> datetime:
    return datetime(2026, 12, 21, 12, minute, tzinfo=timezone.utc)


def test_message_makes_a_defensive_metadata_copy() -> None:
    source = {"label": "original", "token_count": 3}

    message = Message.create(
        role=MessageRole.USER,
        content="Hola",
        created_at=utc_timestamp(),
        metadata=source,
    )

    source["label"] = "changed"

    assert message.metadata["label"] == "original"
    assert message.metadata["token_count"] == 3
    with pytest.raises(TypeError):
        message.metadata["label"] = "changed"  # type: ignore[index]


@pytest.mark.parametrize(
    "key",
    [
        "API_KEY",
        "api-key",
        "apiKey",
        "APIKEY",
        "api.secret",
        "apiSecret",
        "APISECRET",
        "my_api_key",
        "Secret-Key",
        "access_token",
        "bearerToken",
        "BEARERTOKEN",
        "clientSecret",
        "privateKey",
        "authorizationHeader",
        "sessionToken",
        "refreshToken",
        "userPassword",
        "dbPassword",
        "session_token",
        "SESSION-TOKEN",
        "user_password",
        "db_password",
        "secret_value",
        "auth_token",
        "AUTH.TOKEN",
        "authorization_header",
        "token",
    ],
)
def test_message_rejects_normalized_sensitive_metadata_keys(key: str) -> None:
    with pytest.raises(InvalidMessageError):
        Message.create(
            role=MessageRole.USER,
            content="Hola",
            created_at=utc_timestamp(),
            metadata={key: "value"},
        )


@pytest.mark.parametrize(
    "key",
    [
        "APIKEY",
        "api_key",
        "api-key",
        "api.key",
        "APISECRET",
        "api_secret",
        "api-secret",
        "api.secret",
        "BEARERTOKEN",
        "bearer_token",
        "bearer-token",
        "bearer.token",
        "CLIENTSECRET",
        "client_secret",
        "client-secret",
        "client.secret",
        "PRIVATEKEY",
        "private_key",
        "private-key",
        "private.key",
        "AUTHORIZATIONHEADER",
        "authorization_header",
        "authorization-header",
        "authorization.header",
        "SESSIONTOKEN",
        "session_token",
        "session-token",
        "session.token",
        "REFRESHTOKEN",
        "refresh_token",
        "refresh-token",
        "refresh.token",
        "USERPASSWORD",
        "user_password",
        "user-password",
        "user.password",
        "DBPASSWORD",
        "db_password",
        "db-password",
        "db.password",
    ],
)
def test_message_rejects_sensitive_metadata_separator_variants(key: str) -> None:
    with pytest.raises(InvalidMessageError):
        Message.create(
            role=MessageRole.USER,
            content="Hola",
            created_at=utc_timestamp(),
            metadata={key: "value"},
        )


@pytest.mark.parametrize(
    "key",
    [
        "token_count",
        "request_count",
        "password_attempt_count",
        "TOKEN-COUNT",
        "tokenCount",
        "requestCount",
        "PasswordAttemptCount",
        "PASSWORD.ATTEMPT.COUNT",
    ],
)
def test_message_allows_telemetry_count_metadata_keys(key: str) -> None:
    message = Message.create(
        role=MessageRole.ASSISTANT,
        content="Resultado",
        created_at=utc_timestamp(),
        metadata={key: 12},
    )

    assert message.metadata[key] == 12


@pytest.mark.parametrize("value", [[], {}, ("nested",), object()])
def test_message_rejects_nested_or_arbitrary_metadata_values(value: object) -> None:
    with pytest.raises(InvalidMessageError):
        Message.create(
            role=MessageRole.USER,
            content="Hola",
            created_at=utc_timestamp(),
            metadata={"value": value},  # type: ignore[dict-item]
        )


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_message_rejects_non_finite_metadata_numbers(value: float) -> None:
    with pytest.raises(InvalidMessageError):
        Message.create(
            role=MessageRole.USER,
            content="Hola",
            created_at=utc_timestamp(),
            metadata={"score": value},
        )


def test_message_is_immutable() -> None:
    message = Message.create(
        role=MessageRole.USER,
        content="Hola",
        created_at=utc_timestamp(),
    )

    with pytest.raises(FrozenInstanceError):
        message.content = "Adios"  # type: ignore[misc]


def test_message_dates_are_normalized_to_utc() -> None:
    offset = timezone(timedelta(hours=-5))
    message = Message.create(
        role=MessageRole.USER,
        content="Hola",
        created_at=datetime(2026, 12, 21, 7, 0, tzinfo=offset),
    )

    assert message.created_at == datetime(
        2026,
        12,
        21,
        12,
        0,
        tzinfo=timezone.utc,
    )


def test_message_rejects_naive_dates() -> None:
    with pytest.raises(InvalidMessageError):
        Message.create(
            role=MessageRole.USER,
            content="Hola",
            created_at=datetime(2026, 12, 21, 12, 0),
        )


def test_conversation_starts_with_equal_created_and_updated_dates() -> None:
    conversation = Conversation.create(created_at=utc_timestamp())

    assert conversation.created_at == utc_timestamp()
    assert conversation.updated_at == utc_timestamp()
    assert conversation.messages == ()


def test_conversation_adds_message_and_advances_updated_at() -> None:
    conversation = Conversation.create(created_at=utc_timestamp())
    message = Message.create(
        role=MessageRole.USER,
        content="Hola",
        created_at=utc_timestamp(5),
    )

    conversation.add_message(message)

    assert conversation.updated_at == message.created_at
    assert conversation.messages == (message,)


def test_older_message_does_not_move_updated_at_backwards() -> None:
    conversation = Conversation.create(created_at=utc_timestamp())
    newer = Message.create(
        role=MessageRole.USER,
        content="Nuevo",
        created_at=utc_timestamp(10),
    )
    older = Message.create(
        role=MessageRole.ASSISTANT,
        content="Anterior",
        created_at=utc_timestamp(5),
    )

    conversation.add_message(newer)
    conversation.add_message(older)

    assert conversation.updated_at == newer.created_at
    assert conversation.messages == (newer, older)


def test_conversation_rejects_message_before_created_at() -> None:
    conversation = Conversation.create(created_at=utc_timestamp(5))
    message = Message.create(
        role=MessageRole.USER,
        content="Historico",
        created_at=utc_timestamp(),
    )

    with pytest.raises(InvalidConversationError):
        conversation.add_message(message)


def test_conversation_rejects_duplicate_message_ids() -> None:
    conversation = Conversation.create(created_at=utc_timestamp())
    message = Message.create(
        role=MessageRole.USER,
        content="Unico",
        created_at=utc_timestamp(),
    )

    conversation.add_message(message)
    with pytest.raises(DuplicateMessageError):
        conversation.add_message(message)


def test_conversation_messages_are_exposed_as_an_immutable_tuple() -> None:
    conversation = Conversation.create(created_at=utc_timestamp())
    message = Message.create(
        role=MessageRole.USER,
        content="Hola",
        created_at=utc_timestamp(),
    )
    conversation.add_message(message)

    assert isinstance(conversation.messages, tuple)
    with pytest.raises(AttributeError):
        conversation.updated_at = utc_timestamp(1)  # type: ignore[misc]


def test_rehydrate_validates_persisted_updated_at() -> None:
    message = Message.create(
        role=MessageRole.USER,
        content="Persistido",
        created_at=utc_timestamp(10),
    )

    with pytest.raises(InvalidConversationError):
        Conversation.rehydrate(
            id=uuid4(),
            created_at=utc_timestamp(),
            updated_at=utc_timestamp(5),
            messages=(message,),
        )

