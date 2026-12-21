# JARVIS

Asistente personal inteligente, modular, privado y extensible.

Este repositorio se construye por entregables verificables. Cada entregable debe
tener pruebas, evidencias y aprobación antes de iniciar el siguiente.

## Estado actual

La implementación actual corresponde a **D1: fundaciones del proyecto**.

D1 incluye:

- configuración mínima del paquete Python;
- entorno virtual aislado;
- configuración de `pytest`;
- documentación inicial de arquitectura y decisiones;
- una prueba mínima de fundación.

D1 todavía no incluye CLI, memoria, SQLite, proveedor de IA ni conversación.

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
