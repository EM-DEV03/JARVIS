# Arquitectura base de JARVIS

## Objetivo

Construir un asistente personal modular en el que el núcleo no dependa de una
interfaz concreta, una base de datos concreta ni un proveedor de inteligencia
artificial concreto.

## Capas previstas

```text
interfaces (CLI, API, escritorio, Android)
            |
application (casos de uso y orquestación)
            |
domain (entidades, reglas e invariantes)
            |
ports (contratos de memoria, IA y futuras herramientas)
            |
infrastructure (SQLite, proveedores HTTP, integraciones)
```

Las dependencias apuntan hacia el dominio y los contratos. Las implementaciones
concretas se conectarán en el punto de composición de la aplicación.

## Memoria

La primera versión utilizará SQLite con recuperación textual. La memoria tendrá
dos responsabilidades separadas:

1. persistir conversaciones y mensajes;
2. recuperar fragmentos relevantes para construir el contexto de una respuesta.

Se evaluará FTS5 cuando se implemente la persistencia. No se incorporarán
embeddings ni bases vectoriales en la Fase 1.

## Proveedor de IA

El núcleo dependerá de un contrato `AIProvider`. La implementación real deberá
permitir configurar, como mínimo:

- endpoint;
- modelo;
- credenciales;
- tiempo de espera.

Las credenciales se leerán desde configuración segura y nunca deberán aparecer
en registros. Los dobles simulados estarán exclusivamente bajo `tests/` y solo
se utilizarán en pruebas automatizadas.

## Alcance de D1

D1 establece el paquete, la configuración de pruebas y la documentación. No
implementa todavía los contratos, la base de datos, el proveedor, la CLI ni la
memoria contextual.
