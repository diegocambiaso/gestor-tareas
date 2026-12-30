# gestor-tareas

Gestor de tareas en Python con persistencia en SQLite utilizando únicamente la librería estándar en la capa de datos y una API REST construida con FastAPI.

## Estructura

- `tareas.py`: lógica de negocio, validaciones, excepciones propias (`ErrorValidacionTarea`, `TareaNoEncontradaError`) y operaciones CRUD sobre SQLite con consultas parametrizadas.
- `api.py`: API REST con FastAPI y Pydantic que reutiliza las funciones de `tareas.py`, habilita CORS local y sirve el frontend en `/app`.
- `frontend/`: interfaz web en HTML, CSS y JavaScript puro (`index.html`, `styles.css`, `app.js`).
- `test_tareas.py`: pruebas unitarias con `unittest` usando bases de datos temporales (`tempfile`).
- `test_api.py`: pruebas de integración de la API con `unittest` y `TestClient`.
- `requirements.txt`: dependencias de la API y pruebas (`fastapi`, `uvicorn`, `httpx`).
- `AGENTS.md`: reglas de trabajo del proyecto.
- `.github/workflows/tests.yml`: workflow de integración continua para ejecutar las pruebas en Python 3.13.

## Instalación

Crear y activar un entorno virtual e instalar las dependencias:

```bash
python -m venv .venv
```

En Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

En Linux/macOS:

```bash
source .venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Ejecutar la API

```bash
uvicorn api:app --reload
```

La ruta de la base de datos SQLite puede configurarse mediante la variable de entorno `TAREAS_DB` (por defecto `tareas.db`).

La interfaz web estará disponible en `http://127.0.0.1:8000/app/` y la documentación interactiva en `http://127.0.0.1:8000/docs`.

## Ejemplos de uso

Filtrar tareas por estado y prioridad:

```bash
curl "http://127.0.0.1:8000/tareas?estado=pendiente&prioridad=alta"
```

Obtener el resumen de tareas:

```bash
curl "http://127.0.0.1:8000/resumen"
```

Ejemplo de respuesta de `GET /resumen`:

```json
{
  "total": 2,
  "por_estado": {
    "pendiente": 1,
    "completada": 1
  },
  "por_prioridad": {
    "baja": 1,
    "media": 0,
    "alta": 1
  }
}
```

## Ejecutar pruebas

```bash
python -m unittest -v
```
