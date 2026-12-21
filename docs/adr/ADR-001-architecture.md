# ADR-001: arquitectura modular inicial

- **Estado:** aceptada
- **Fecha:** 2026-12-21

## Contexto

JARVIS debe crecer desde una CLI hacia un sistema con memoria, voz,
automatización, aplicaciones cliente e integraciones, sin acoplar el núcleo a
una tecnología concreta.

## Decisiones

1. El lenguaje base será Python.
2. La arquitectura separará dominio, aplicación, contratos, infraestructura e
   interfaces.
3. SQLite será la persistencia inicial.
4. La recuperación inicial de memoria será textual; FTS5 se evaluará antes de
   adoptarlo.
5. El proveedor de IA se conectará mediante una interfaz que permita configurar
   endpoint, modelo, credenciales y tiempos de espera.
6. Los proveedores simulados estarán únicamente en las pruebas automatizadas.
7. Las credenciales no se almacenarán en el código ni se escribirán en logs.
8. Cada entregable tendrá pruebas, evidencia y aprobación independiente.

## Consecuencias

- El núcleo podrá probarse sin red ni credenciales.
- SQLite simplifica el desarrollo local y conserva una ruta de migración.
- La recuperación textual no resolverá inicialmente equivalencia semántica; esa
  capacidad se evaluará en una fase posterior.
- El sistema tendrá más interfaces y archivos que un prototipo monolítico, a
  cambio de una evolución más controlada.

## Alcance de esta decisión

Esta ADR define la base del proyecto y no selecciona todavía un proveedor
comercial o modelo concreto.
