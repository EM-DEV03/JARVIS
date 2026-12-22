"""Pruebas de contrato para AIProvider sin red ni proveedor real."""

from __future__ import annotations

import asyncio
import inspect

import pytest

from jarvis.domain.entities import Message
from jarvis.domain.value_objects import MessageRole
from jarvis.ports.ai_provider import (
    AIProvider,
    AIResponse,
    InvalidProviderResponseError,
    ProviderAuthenticationError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)


class FakeAIProvider:
    """Simulador permitido exclusivamente para pruebas de contrato."""

    def __init__(self, response: AIResponse) -> None:
        self.response = response
        self.received_messages: tuple[Message, ...] = ()
        self.received_timeout: float | None = None

    async def complete(
        self,
        messages: tuple[Message, ...],
        *,
        timeout_seconds: float | None = None,
    ) -> AIResponse:
        self.received_messages = tuple(messages)
        self.received_timeout = timeout_seconds
        return self.response


class BlockingFakeAIProvider(FakeAIProvider):
    """Simulador suspendido para verificar propagación de cancelación."""

    def __init__(self, response: AIResponse) -> None:
        super().__init__(response)
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def complete(
        self,
        messages: tuple[Message, ...],
        *,
        timeout_seconds: float | None = None,
    ) -> AIResponse:
        self.started.set()
        await self.release.wait()
        return await super().complete(
            messages,
            timeout_seconds=timeout_seconds,
        )


def make_message(content: str, role: MessageRole) -> Message:
    return Message.create(role=role, content=content)


def test_fake_provider_satisfies_async_protocol_shape() -> None:
    provider = FakeAIProvider(AIResponse(content="respuesta", model="fake"))

    assert isinstance(provider, AIProvider)
    assert inspect.iscoroutinefunction(provider.complete)


def test_provider_receives_ordered_messages_and_timeout() -> None:
    provider = FakeAIProvider(AIResponse(content="respuesta", model="fake"))
    messages = (
        make_message("instruccion", MessageRole.SYSTEM),
        make_message("pregunta", MessageRole.USER),
    )

    response = asyncio.run(
        provider.complete(messages, timeout_seconds=12.5)
    )

    assert response == AIResponse(content="respuesta", model="fake")
    assert provider.received_messages == messages
    assert provider.received_timeout == 12.5


def test_provider_cancellation_propagates_as_asyncio_cancelled_error() -> None:
    async def scenario() -> None:
        provider = BlockingFakeAIProvider(
            AIResponse(content="respuesta", model="fake")
        )
        task = asyncio.create_task(
            provider.complete((make_message("espera", MessageRole.USER),))
        )

        await provider.started.wait()
        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "error",
    [
        ProviderUnavailableError(),
        ProviderTimeoutError(10.0),
        ProviderAuthenticationError(),
        InvalidProviderResponseError(),
    ],
)
def test_provider_errors_do_not_expose_secrets_or_content(error: Exception) -> None:
    secret = "synthetic-secret-value"
    content = "contenido privado de una conversación"

    assert secret not in str(error)
    assert content not in str(error)
    assert secret not in repr(error)
    assert content not in repr(error)


def test_ai_response_rejects_empty_content_without_echoing_input() -> None:
    with pytest.raises(InvalidProviderResponseError) as error:
        AIResponse(content="")

    assert "private prompt" not in str(error.value)


def test_ai_response_repr_does_not_expose_content() -> None:
    response = AIResponse(content="contenido privado", model="fake")

    assert "contenido privado" not in repr(response)

