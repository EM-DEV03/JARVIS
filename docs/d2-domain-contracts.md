# D2 — Dominio y contratos

## Alcance

D2 define las entidades conversacionales, las reglas del dominio y los
contratos que desacoplan JARVIS de proveedores de IA y persistencia. No incluye
SQLite, FTS5, HTTP, CLI, servicios de aplicación ni proveedores reales.

## Entidades

`Message` es una entidad inmutable con UUID, rol, contenido, fecha normalizada
a UTC y metadata escalar. La metadata se copia defensivamente y se expone como
un mapping de solo lectura. No se aceptan estructuras anidadas, objetos
arbitrarios, números no finitos ni claves que representen credenciales. La
normalización de separadores permite rechazar `API_KEY` y `api-key` sin bloquear
nombres legítimos de telemetría como `token_count`, `request_count` o
`password_attempt_count`. La detección separa límites camelCase y también
reconoce las formas compactas como `apiKey` y `APIKEY` sin aplicar coincidencias
parciales indiscriminadas.

`Conversation` es el agregado raíz. Mantiene los mensajes en orden, rechaza
identificadores duplicados y expone una tupla inmutable. `updated_at` nunca
retrocede: al añadir un mensaje se conserva el máximo entre el valor actual y
la fecha UTC del mensaje.

## Contrato de IA

`AIProvider` es un `Protocol` asíncrono. Recibe una secuencia de mensajes y
devuelve un `AIResponse` normalizado. Endpoint, modelo, credenciales y timeout
pertenecen a infraestructura, no al dominio.

Los errores se representan mediante tipos estables: proveedor no disponible,
timeout, autenticación y respuesta inválida. Sus mensajes solo contienen
códigos seguros; no incluyen credenciales, cuerpos externos ni prompts.

## Contrato de memoria

`MemoryRepository` permite guardar y recuperar conversaciones completas y
buscar mensajes relevantes. `MemoryHit` contiene el UUID de la conversación de
origen, el mensaje y una puntuación opcional. Una puntuación ausente permanece
como `None`; el contrato no inventa valores.

Los resultados deben estar deduplicados y ordenados de forma estable:

1. puntuación descendente cuando exista;
2. resultados sin puntuación;
3. fecha del mensaje descendente;
4. UUID de conversación ascendente;
5. UUID de mensaje ascendente.

Las búsquedas requieren una consulta textual no vacía y un límite entero
positivo. Los tipos incorrectos producen `TypeError`; una consulta vacía o un
límite no positivo producen `ValueError`.

La capa de aplicación futura será responsable de seleccionar resultados y
construir el contexto enviado al proveedor. La persistencia de mensajes
`system` será una decisión de esa capa.

## Pruebas

- Las entidades se cubren con pruebas unitarias.
- Los contratos se prueban con simuladores definidos exclusivamente en
  `tests/`.
- Las pruebas no realizan conexiones externas.
- La cancelación de una operación asíncrona del proveedor se propaga como
  `asyncio.CancelledError`.
- Los errores se inspeccionan para confirmar que no filtran datos sensibles.
- Las pruebas de SQLite, FTS5 y adaptadores reales quedan fuera de D2.

