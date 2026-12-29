"""Lógica de negocio y persistencia SQLite para gestor-tareas.

Usa únicamente la librería estándar de Python y consultas parametrizadas (?).
"""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any, Iterator

PRIORIDADES_VALIDAS = ("baja", "media", "alta")
ESTADOS_VALIDOS = ("pendiente", "completada")

_COLUMNAS_TAREA = "id, titulo, descripcion, prioridad, estado, creada_en"


class ErrorValidacionTarea(ValueError):
    """Error lanzado cuando los datos de una tarea no son válidos."""


class TareaNoEncontradaError(LookupError):
    """Error lanzado cuando no existe una tarea con el identificador indicado."""


@contextmanager
def _conectar(ruta_db: str | Path) -> Iterator[sqlite3.Connection]:
    conexion = sqlite3.connect(str(ruta_db))
    conexion.row_factory = sqlite3.Row
    try:
        yield conexion
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def _validar_titulo(titulo: Any) -> str:
    if not isinstance(titulo, str):
        raise ErrorValidacionTarea("El título debe ser una cadena de texto.")
    titulo_limpio = titulo.strip()
    if not titulo_limpio:
        raise ErrorValidacionTarea("El título es obligatorio y no puede estar vacío.")
    return titulo_limpio


def _validar_descripcion(descripcion: Any) -> str:
    if not isinstance(descripcion, str):
        raise ErrorValidacionTarea("La descripción debe ser una cadena de texto.")
    return descripcion


def _validar_prioridad(prioridad: Any) -> str:
    if not isinstance(prioridad, str) or prioridad not in PRIORIDADES_VALIDAS:
        opciones = ", ".join(PRIORIDADES_VALIDAS)
        raise ErrorValidacionTarea(
            f"Prioridad inválida: {prioridad!r}. Debe ser una de: {opciones}."
        )
    return prioridad


def _validar_estado(estado: Any) -> str:
    if not isinstance(estado, str) or estado not in ESTADOS_VALIDOS:
        opciones = ", ".join(ESTADOS_VALIDOS)
        raise ErrorValidacionTarea(
            f"Estado inválido: {estado!r}. Debe ser uno de: {opciones}."
        )
    return estado


def _fila_a_dict(fila: sqlite3.Row) -> dict[str, Any]:
    return dict(fila)


def inicializar_db(ruta_db: str | Path) -> None:
    """Crea la base de datos y la tabla `tareas` si no existen."""
    if str(ruta_db) != ":memory:":
        Path(ruta_db).parent.mkdir(parents=True, exist_ok=True)

    with _conectar(ruta_db) as conexion:
        conexion.execute(
            """
            CREATE TABLE IF NOT EXISTS tareas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
                descripcion TEXT NOT NULL DEFAULT '',
                prioridad TEXT NOT NULL DEFAULT 'media'
                    CHECK (prioridad IN ('baja', 'media', 'alta')),
                estado TEXT NOT NULL DEFAULT 'pendiente'
                    CHECK (estado IN ('pendiente', 'completada')),
                creada_en TEXT NOT NULL
            )
            """
        )


def crear_tarea(
    ruta_db: str | Path,
    titulo: str,
    descripcion: str = "",
    prioridad: str = "media",
    estado: str = "pendiente",
) -> dict[str, Any]:
    """Valida e inserta una nueva tarea, devolviendo el registro creado."""
    titulo_valido = _validar_titulo(titulo)
    descripcion_valida = _validar_descripcion(descripcion)
    prioridad_valida = _validar_prioridad(prioridad)
    estado_valido = _validar_estado(estado)
    creada_en = datetime.now(timezone.utc).isoformat()

    with _conectar(ruta_db) as conexion:
        cursor = conexion.execute(
            """
            INSERT INTO tareas (titulo, descripcion, prioridad, estado, creada_en)
            VALUES (?, ?, ?, ?, ?)
            """,
            (titulo_valido, descripcion_valida, prioridad_valida, estado_valido, creada_en),
        )
        fila = conexion.execute(
            f"SELECT {_COLUMNAS_TAREA} FROM tareas WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()

    return _fila_a_dict(fila)


def listar_tareas(
    ruta_db: str | Path,
    estado: str | None = None,
    prioridad: str | None = None,
) -> list[dict[str, Any]]:
    """Lista tareas ordenadas por `id`, permitiendo filtrar por estado y/o prioridad."""
    clausulas: list[str] = []
    parametros: list[Any] = []

    if estado is not None:
        clausulas.append("estado = ?")
        parametros.append(_validar_estado(estado))

    if prioridad is not None:
        clausulas.append("prioridad = ?")
        parametros.append(_validar_prioridad(prioridad))

    consulta = f"SELECT {_COLUMNAS_TAREA} FROM tareas"
    if clausulas:
        consulta += " WHERE " + " AND ".join(clausulas)
    consulta += " ORDER BY id ASC"

    with _conectar(ruta_db) as conexion:
        filas = conexion.execute(consulta, parametros).fetchall()

    return [_fila_a_dict(fila) for fila in filas]


def obtener_tarea(ruta_db: str | Path, tarea_id: int) -> dict[str, Any]:
    """Obtiene una tarea por su `id` o lanza `TareaNoEncontradaError`."""
    with _conectar(ruta_db) as conexion:
        fila = conexion.execute(
            f"SELECT {_COLUMNAS_TAREA} FROM tareas WHERE id = ?",
            (tarea_id,),
        ).fetchone()

    if fila is None:
        raise TareaNoEncontradaError(f"No se encontró la tarea con id {tarea_id}.")

    return _fila_a_dict(fila)


def actualizar_tarea(
    ruta_db: str | Path,
    tarea_id: int,
    titulo: str | None = None,
    descripcion: str | None = None,
    prioridad: str | None = None,
    estado: str | None = None,
) -> dict[str, Any]:
    """Actualiza los campos indicados de una tarea existente y devuelve el resultado."""
    asignaciones: list[str] = []
    parametros: list[Any] = []

    if titulo is not None:
        asignaciones.append("titulo = ?")
        parametros.append(_validar_titulo(titulo))

    if descripcion is not None:
        asignaciones.append("descripcion = ?")
        parametros.append(_validar_descripcion(descripcion))

    if prioridad is not None:
        asignaciones.append("prioridad = ?")
        parametros.append(_validar_prioridad(prioridad))

    if estado is not None:
        asignaciones.append("estado = ?")
        parametros.append(_validar_estado(estado))

    with _conectar(ruta_db) as conexion:
        existente = conexion.execute(
            f"SELECT {_COLUMNAS_TAREA} FROM tareas WHERE id = ?",
            (tarea_id,),
        ).fetchone()
        if existente is None:
            raise TareaNoEncontradaError(f"No se encontró la tarea con id {tarea_id}.")

        if asignaciones:
            parametros.append(tarea_id)
            conexion.execute(
                f"UPDATE tareas SET {', '.join(asignaciones)} WHERE id = ?",
                parametros,
            )
            fila = conexion.execute(
                f"SELECT {_COLUMNAS_TAREA} FROM tareas WHERE id = ?",
                (tarea_id,),
            ).fetchone()
            return _fila_a_dict(fila)

        return _fila_a_dict(existente)


def eliminar_tarea(ruta_db: str | Path, tarea_id: int) -> None:
    """Elimina una tarea por su `id` o lanza `TareaNoEncontradaError`."""
    with _conectar(ruta_db) as conexion:
        cursor = conexion.execute(
            "DELETE FROM tareas WHERE id = ?",
            (tarea_id,),
        )
        if cursor.rowcount == 0:
            raise TareaNoEncontradaError(f"No se encontró la tarea con id {tarea_id}.")


def obtener_resumen(ruta_db: str | Path) -> dict[str, Any]:
    """Devuelve el total de tareas y su distribución por estado y prioridad."""
    por_estado = {estado: 0 for estado in ESTADOS_VALIDOS}
    por_prioridad = {prioridad: 0 for prioridad in PRIORIDADES_VALIDAS}

    with _conectar(ruta_db) as conexion:
        filas_estado = conexion.execute(
            "SELECT estado, COUNT(*) AS cantidad FROM tareas GROUP BY estado"
        ).fetchall()
        filas_prioridad = conexion.execute(
            "SELECT prioridad, COUNT(*) AS cantidad FROM tareas GROUP BY prioridad"
        ).fetchall()

    for fila in filas_estado:
        por_estado[fila["estado"]] = fila["cantidad"]

    for fila in filas_prioridad:
        por_prioridad[fila["prioridad"]] = fila["cantidad"]

    total = sum(por_estado.values())
    return {
        "total": total,
        "por_estado": por_estado,
        "por_prioridad": por_prioridad,
    }
