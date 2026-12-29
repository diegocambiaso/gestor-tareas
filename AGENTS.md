# AGENTS.md

Reglas del proyecto `gestor-tareas`:

- `tareas.py` debe usar únicamente la librería estándar de Python y consultas SQLite parametrizadas (`?`). Nunca interpolar ni concatenar valores de usuario en sentencias SQL.
- La futura `api.py` usará FastAPI y deberá reutilizar la lógica de `tareas.py`.
- Todo cambio de lógica debe ir acompañado de pruebas en `unittest` dentro de `test_tareas.py`, usando archivos temporales (`tempfile`) para no dejar archivos `.db` en el repositorio.
- Nunca subir archivos `.env` ni bases de datos `*.db` al repositorio.
- No ejecutar `git commit` ni `git push`.
- Antes de terminar cualquier tarea, ejecutar `python -m unittest -v` y verificar que todas las pruebas pasen.
