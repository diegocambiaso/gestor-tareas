"""API REST con FastAPI para gestor-tareas.

Reutiliza la lógica y validaciones de `tareas.py` sin duplicar consultas SQL.
"""

from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import AsyncIterator, Literal

from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator, model_validator

from tareas import (
    ErrorValidacionTarea,
    TareaNoEncontradaError,
    actualizar_tarea,
    crear_tarea,
    eliminar_tarea,
    inicializar_db,
    listar_tareas,
    obtener_resumen,
    obtener_tarea,
)

Prioridad = Literal["baja", "media", "alta"]
Estado = Literal["pendiente", "completada"]


def obtener_ruta_db() -> str:
    """Devuelve la ruta de la base SQLite configurada en `TAREAS_DB`."""
    return os.environ.get("TAREAS_DB", "tareas.db")


def _obtener_db() -> str:
    ruta = obtener_ruta_db()
    inicializar_db(ruta)
    return ruta


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    inicializar_db(obtener_ruta_db())
    yield


class TareaCrear(BaseModel):
    titulo: str
    descripcion: str = ""
    prioridad: Prioridad = "media"

    @field_validator("titulo")
    @classmethod
    def validar_titulo_no_vacio(cls, valor: str) -> str:
        titulo_limpio = valor.strip()
        if not titulo_limpio:
            raise ValueError("El título es obligatorio y no puede estar vacío.")
        return titulo_limpio


class TareaActualizar(BaseModel):
    titulo: str | None = None
    descripcion: str | None = None
    prioridad: Prioridad | None = None
    estado: Estado | None = None

    @field_validator("titulo")
    @classmethod
    def validar_titulo_no_vacio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        titulo_limpio = valor.strip()
        if not titulo_limpio:
            raise ValueError("El título es obligatorio y no puede estar vacío.")
        return titulo_limpio

    @model_validator(mode="after")
    def rechazar_nulos_explicitos(self) -> "TareaActualizar":
        for campo in self.model_fields_set:
            if getattr(self, campo) is None:
                raise ValueError(f"El campo '{campo}' no puede ser nulo.")
        return self


class TareaRespuesta(BaseModel):
    id: int
    titulo: str
    descripcion: str
    prioridad: Prioridad
    estado: Estado
    creada_en: str


class ResumenPorEstado(BaseModel):
    pendiente: int
    completada: int


class ResumenPorPrioridad(BaseModel):
    baja: int
    media: int
    alta: int


class ResumenRespuesta(BaseModel):
    total: int
    por_estado: ResumenPorEstado
    por_prioridad: ResumenPorPrioridad


DIRECTORIO_FRONTEND = Path(__file__).resolve().parent / "frontend"

app = FastAPI(title="gestor-tareas", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(TareaNoEncontradaError)
async def manejar_tarea_no_encontrada(_request: object, exc: TareaNoEncontradaError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )


@app.exception_handler(ErrorValidacionTarea)
async def manejar_error_validacion(_request: object, exc: ErrorValidacionTarea) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": str(exc)},
    )


@app.get("/")
def raiz() -> dict[str, str]:
    return {"estado": "ok", "servicio": "gestor-tareas"}


@app.post("/tareas", status_code=status.HTTP_201_CREATED, response_model=TareaRespuesta)
def crear_tarea_endpoint(
    datos: TareaCrear,
    ruta_db: str = Depends(_obtener_db),
) -> dict[str, object]:
    return crear_tarea(
        ruta_db,
        titulo=datos.titulo,
        descripcion=datos.descripcion,
        prioridad=datos.prioridad,
    )


@app.get("/tareas", response_model=list[TareaRespuesta])
def listar_tareas_endpoint(
    estado: Estado | None = None,
    prioridad: Prioridad | None = None,
    ruta_db: str = Depends(_obtener_db),
) -> list[dict[str, object]]:
    return listar_tareas(ruta_db, estado=estado, prioridad=prioridad)


@app.get("/tareas/{tarea_id}", response_model=TareaRespuesta)
def obtener_tarea_endpoint(
    tarea_id: int,
    ruta_db: str = Depends(_obtener_db),
) -> dict[str, object]:
    return obtener_tarea(ruta_db, tarea_id)


@app.patch("/tareas/{tarea_id}", response_model=TareaRespuesta)
def actualizar_tarea_endpoint(
    tarea_id: int,
    datos: TareaActualizar,
    ruta_db: str = Depends(_obtener_db),
) -> dict[str, object]:
    return actualizar_tarea(
        ruta_db,
        tarea_id,
        titulo=datos.titulo,
        descripcion=datos.descripcion,
        prioridad=datos.prioridad,
        estado=datos.estado,
    )


@app.delete("/tareas/{tarea_id}")
def eliminar_tarea_endpoint(
    tarea_id: int,
    ruta_db: str = Depends(_obtener_db),
) -> dict[str, object]:
    eliminar_tarea(ruta_db, tarea_id)
    return {"eliminada": True, "id": tarea_id}


@app.get("/resumen", response_model=ResumenRespuesta)
def obtener_resumen_endpoint(
    ruta_db: str = Depends(_obtener_db),
) -> dict[str, object]:
    return obtener_resumen(ruta_db)


app.mount(
    "/app",
    StaticFiles(directory=str(DIRECTORIO_FRONTEND), html=True),
    name="frontend",
)
