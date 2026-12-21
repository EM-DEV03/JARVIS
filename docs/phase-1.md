# Fase 1 — CLI con IA y memoria persistente

## Entregables

1. **D1 — Fundaciones:** paquete, entorno, pruebas y documentación base.
2. **D2 — Dominio y contratos:** entidades y puertos de memoria/IA.
3. **D3 — Persistencia SQLite:** esquema y repositorio de conversaciones.
4. **D4 — Memoria contextual:** recuperación textual y construcción de contexto.
5. **D5 — Proveedor real:** adaptador configurable para un endpoint de IA.
6. **D6 — Servicio de conversación:** coordinación entre memoria y proveedor.
7. **D7 — CLI:** interfaz de conversación y comandos mínimos.
8. **D8 — Cierre:** documentación, pruebas completas y demostración reproducible.

No se iniciará un entregable sin la aprobación explícita del entregable anterior.

## D1 — Evidencia del entorno

La verificación realizada para este proyecto registró:

- Python: `3.15.0` en un entorno virtual `.venv`;
- pip: `26.2.1` dentro del mismo entorno;
- Git: no disponible en el `PATH` ni en las rutas estándar comprobadas;
- pytest: instalado en el entorno virtual para las pruebas de D1.

La ausencia de Git no se resolverá automáticamente en este entregable. No se
inicializará un repositorio hasta que Git esté disponible y exista autorización.

## Criterios de aceptación de D1

- El paquete tiene una configuración reproducible en `pyproject.toml`.
- El código de aplicación se ubicará bajo `src/`.
- Las pruebas se ubicarán bajo `tests/`.
- `pytest` puede descubrir y ejecutar la prueba de fundación.
- La documentación define alcance, límites y decisiones iniciales.
- No existen todavía funcionalidades simuladas de IA, memoria o CLI.
