# JARVIS

Asistente personal inteligente, modular, privado y extensible.

Este repositorio se construye por entregables verificables. Cada entregable debe
tener pruebas, evidencias y aprobación antes de iniciar el siguiente.

## Estado actual

**D1 está completada.**

**D2 contiene el dominio y los contratos iniciales, y está pendiente de
auditoría y aprobación.**

D1 incluye:

- configuración mínima del paquete Python;
- entorno virtual aislado;
- configuración de `pytest`;
- documentación inicial de arquitectura y decisiones;
- una prueba mínima de fundación.

D2 incluye las entidades conversacionales, excepciones de dominio, el contrato
asíncrono `AIProvider`, el contrato `MemoryRepository` y sus pruebas unitarias y
de contrato.

Los contratos de D2 son interfaces y reglas verificables; todavía no son
funcionalidades terminadas ni tienen adaptadores concretos.

Todavía no existe:

- un proveedor de IA real;
- una implementación persistente de memoria;
- SQLite o FTS5;
- una CLI funcional;
- un servicio de aplicación.

D3 aún no ha comenzado.

## Requisitos

- Python 3.12 o superior;
- Git para control de versiones;
- PowerShell, Bash u otra terminal compatible.

## Preparar el entorno

En PowerShell, usando el intérprete del entorno virtual:

```powershell
& .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Ejecutar las pruebas

```powershell
& .\.venv\Scripts\python.exe -m pytest
```

## Documentación

- `docs/architecture.md`: límites de los módulos y dirección de dependencias.
- `docs/phase-1.md`: alcance, evidencias y criterios de aceptación de la Fase 1.
- `docs/adr/ADR-001-architecture.md`: decisiones arquitectónicas iniciales.
