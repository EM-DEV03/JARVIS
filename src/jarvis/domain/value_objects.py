"""Tipos de valor compartidos por las entidades del dominio."""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum
from typing import TypeAlias
from uuid import UUID

MessageId: TypeAlias = UUID
ConversationId: TypeAlias = UUID
MetadataScalar: TypeAlias = str | int | float | bool | None
MessageMetadata: TypeAlias = Mapping[str, MetadataScalar]


class MessageRole(str, Enum):
    """Roles admitidos por el contexto conversacional inicial."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"

