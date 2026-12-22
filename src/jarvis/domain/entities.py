"""Entidades inmutables y agregados del dominio conversacional."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Self, cast
from uuid import UUID, uuid4

from .exceptions import (
    DuplicateMessageError,
    InvalidConversationError,
    InvalidMessageError,
)
from .value_objects import (
    ConversationId,
    MessageId,
    MessageMetadata,
    MessageRole,
    MetadataScalar,
)


_METADATA_KEY_PART_PATTERN = re.compile(r"[a-z0-9]+")
_CAMEL_CASE_BOUNDARY_PATTERN = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_ACRONYM_BOUNDARY_PATTERN = re.compile(r"(?<=[A-Z])(?=[A-Z][a-z])")
_SENSITIVE_SINGLE_KEYS = frozenset(
    {
        "authorization",
        "credential",
        "credentials",
        "password",
        "passwd",
        "secret",
    }
)
_SENSITIVE_KEY_PAIRS = frozenset(
    {
        ("access", "key"),
        ("access", "token"),
        ("api", "key"),
        ("api", "secret"),
        ("auth", "token"),
        ("bearer", "token"),
        ("client", "secret"),
        ("private", "key"),
        ("refresh", "token"),
        ("secret", "key"),
    }
)
_SENSITIVE_COMPACT_KEYS = frozenset(
    {
        "apikey",
        "apisecret",
        "authorizationheader",
        "bearertoken",
        "clientsecret",
        "dbpassword",
        "privatekey",
        "refreshtoken",
        "sessiontoken",
        "userpassword",
    }
)


def _normalise_utc(
    value: datetime,
    *,
    error_type: type[InvalidMessageError] | type[InvalidConversationError],
    field: str,
) -> datetime:
    if not isinstance(value, datetime):
        raise error_type(field, "invalid_type")
    if value.tzinfo is None or value.utcoffset() is None:
        raise error_type(field, "timezone_required")
    return value.astimezone(timezone.utc)


def _is_sensitive_metadata_key(key: str) -> bool:
    expanded_key = _ACRONYM_BOUNDARY_PATTERN.sub(" ", key)
    expanded_key = _CAMEL_CASE_BOUNDARY_PATTERN.sub(" ", expanded_key)
    parts = tuple(_METADATA_KEY_PART_PATTERN.findall(expanded_key.casefold()))
    if not parts:
        return True

    # Telemetry counters such as token_count and password_attempt_count are
    # legitimate metadata. The terminal count component disambiguates them
    # from credential-bearing fields such as session_token or user_password.
    if parts[-1] == "count":
        return False

    if "".join(parts) in _SENSITIVE_COMPACT_KEYS:
        return True
    if any(part in _SENSITIVE_SINGLE_KEYS | {"token"} for part in parts):
        return True

    return any(pair in _SENSITIVE_KEY_PAIRS for pair in zip(parts, parts[1:]))


def _copy_metadata(metadata: MessageMetadata | None) -> MessageMetadata:
    source: Mapping[object, object] = {} if metadata is None else metadata
    if not isinstance(source, Mapping):
        raise InvalidMessageError("metadata", "mapping_required")

    copied: dict[str, MetadataScalar] = {}
    for key, value in source.items():
        if not isinstance(key, str) or not key.strip():
            raise InvalidMessageError("metadata", "invalid_key")
        if _is_sensitive_metadata_key(key):
            raise InvalidMessageError("metadata", "sensitive_key")

        if isinstance(value, bool) or value is None or isinstance(value, str):
            copied[key] = value
        elif isinstance(value, int):
            copied[key] = value
        elif isinstance(value, float) and math.isfinite(value):
            copied[key] = value
        else:
            raise InvalidMessageError("metadata", "scalar_value_required")

    return cast(MessageMetadata, MappingProxyType(copied))


@dataclass(frozen=True, slots=True)
class Message:
    """Mensaje inmutable que puede formar parte de un contexto."""

    id: MessageId
    role: MessageRole
    content: str = field(repr=False)
    created_at: datetime
    metadata: MessageMetadata = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.id, UUID):
            raise InvalidMessageError("id", "uuid_required")
        if not isinstance(self.role, MessageRole):
            raise InvalidMessageError("role", "unsupported_role")
        if not isinstance(self.content, str) or not self.content.strip():
            raise InvalidMessageError("content", "non_blank_required")

        object.__setattr__(
            self,
            "created_at",
            _normalise_utc(
                self.created_at,
                error_type=InvalidMessageError,
                field="created_at",
            ),
        )
        object.__setattr__(self, "metadata", _copy_metadata(self.metadata))

    @classmethod
    def create(
        cls,
        role: MessageRole,
        content: str,
        *,
        id: MessageId | None = None,
        created_at: datetime | None = None,
        metadata: MessageMetadata | None = None,
    ) -> Self:
        return cls(
            id=uuid4() if id is None else id,
            role=role,
            content=content,
            created_at=(
                datetime.now(timezone.utc)
                if created_at is None
                else created_at
            ),
            metadata={} if metadata is None else metadata,
        )


class Conversation:
    """Agregado raíz que controla una colección ordenada de mensajes."""

    __slots__ = ("_id", "_created_at", "_updated_at", "_messages")

    def __init__(
        self,
        id: ConversationId,
        created_at: datetime,
        updated_at: datetime,
        messages: Iterable[Message] = (),
    ) -> None:
        if not isinstance(id, UUID):
            raise InvalidConversationError("id", "uuid_required")

        normalised_created_at = _normalise_utc(
            created_at,
            error_type=InvalidConversationError,
            field="created_at",
        )
        normalised_updated_at = _normalise_utc(
            updated_at,
            error_type=InvalidConversationError,
            field="updated_at",
        )
        if normalised_updated_at < normalised_created_at:
            raise InvalidConversationError("updated_at", "before_created_at")

        message_list = list(messages)
        message_ids: set[MessageId] = set()
        for message in message_list:
            if not isinstance(message, Message):
                raise InvalidConversationError("messages", "message_required")
            if message.id in message_ids:
                raise DuplicateMessageError()
            if message.created_at < normalised_created_at:
                raise InvalidConversationError(
                    "message.created_at",
                    "before_conversation",
                )
            message_ids.add(message.id)

        latest_message_at = max(
            (message.created_at for message in message_list),
            default=normalised_created_at,
        )
        if normalised_updated_at < latest_message_at:
            raise InvalidConversationError(
                "updated_at",
                "before_latest_message",
            )

        self._id = id
        self._created_at = normalised_created_at
        self._updated_at = normalised_updated_at
        self._messages = message_list

    @classmethod
    def create(
        cls,
        *,
        id: ConversationId | None = None,
        created_at: datetime | None = None,
    ) -> Self:
        timestamp = (
            datetime.now(timezone.utc) if created_at is None else created_at
        )
        return cls(
            id=uuid4() if id is None else id,
            created_at=timestamp,
            updated_at=timestamp,
        )

    @classmethod
    def rehydrate(
        cls,
        *,
        id: ConversationId,
        created_at: datetime,
        updated_at: datetime,
        messages: Sequence[Message],
    ) -> Self:
        """Reconstruye un agregado validando todo su estado persistido."""

        return cls(
            id=id,
            created_at=created_at,
            updated_at=updated_at,
            messages=messages,
        )

    @property
    def id(self) -> ConversationId:
        return self._id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    @property
    def messages(self) -> tuple[Message, ...]:
        return tuple(self._messages)

    def add_message(self, message: Message) -> None:
        if not isinstance(message, Message):
            raise InvalidConversationError("message", "message_required")
        if message.id in {existing.id for existing in self._messages}:
            raise DuplicateMessageError()
        if message.created_at < self._created_at:
            raise InvalidConversationError(
                "message.created_at",
                "before_conversation",
            )

        self._messages.append(message)
        if message.created_at > self._updated_at:
            self._updated_at = message.created_at

