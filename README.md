# gestor-tareas

Gestor de tareas en Python con persistencia en SQLite utilizando únicamente la librería estándar y consultas parametrizadas.

## Estructura

- `tareas.py`: lógica de negocio, validaciones, excepciones propias (`ErrorValidacionTarea`, `TareaNoEncontradaError`) y operaciones CRUD sobre SQLite.
- `test_tareas.py`: pruebas unitarias con `unittest` usando bases de datos temporales (`tempfile`).
- `AGENTS.md`: reglas de trabajo del proyecto.
- `.github/workflows/tests.yml`: workflow de integración continua para ejecutar las pruebas en Python 3.13.

## Ejecutar pruebas

```bash
python -m unittest -v
```
