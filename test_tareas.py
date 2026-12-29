"""Pruebas unitarias para el módulo tareas."""

from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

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


class TestTareas(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.ruta_db = Path(self._temp_dir.name) / "tareas_test.db"
        inicializar_db(self.ruta_db)

    def test_inicializar_db_es_idempotente_y_crea_archivo(self) -> None:
        self.assertTrue(self.ruta_db.exists())
        crear_tarea(self.ruta_db, "Conservar tarea")
        inicializar_db(self.ruta_db)
        tareas = listar_tareas(self.ruta_db)
        self.assertEqual(len(tareas), 1)
        self.assertEqual(tareas[0]["titulo"], "Conservar tarea")

    def test_crear_tarea_con_valores_por_defecto(self) -> None:
        tarea = crear_tarea(self.ruta_db, "Escribir pruebas")

        self.assertEqual(tarea["id"], 1)
        self.assertEqual(tarea["titulo"], "Escribir pruebas")
        self.assertEqual(tarea["descripcion"], "")
        self.assertEqual(tarea["prioridad"], "media")
        self.assertEqual(tarea["estado"], "pendiente")

        creada_en = datetime.fromisoformat(tarea["creada_en"])
        self.assertEqual(creada_en.tzinfo, timezone.utc)

    def test_crear_tarea_con_valores_explicitos_y_recorte_de_titulo(self) -> None:
        primera = crear_tarea(
            self.ruta_db,
            "  Preparar demo  ",
            descripcion="Incluir casos borde",
            prioridad="alta",
            estado="completada",
        )
        segunda = crear_tarea(self.ruta_db, "Revisar PR", prioridad="baja")

        self.assertEqual(primera["id"], 1)
        self.assertEqual(segunda["id"], 2)
        self.assertEqual(primera["titulo"], "Preparar demo")
        self.assertEqual(primera["descripcion"], "Incluir casos borde")
        self.assertEqual(primera["prioridad"], "alta")
        self.assertEqual(primera["estado"], "completada")
        self.assertEqual(segunda["prioridad"], "baja")

    def test_crear_tarea_valida_titulo(self) -> None:
        for titulo_invalido in ("", "   ", "\t\n", None, 123):
            with self.subTest(titulo=titulo_invalido):
                with self.assertRaises(ErrorValidacionTarea):
                    crear_tarea(self.ruta_db, titulo_invalido)  # type: ignore[arg-type]

    def test_crear_tarea_valida_descripcion(self) -> None:
        with self.assertRaises(ErrorValidacionTarea):
            crear_tarea(self.ruta_db, "Título válido", descripcion=42)  # type: ignore[arg-type]

    def test_crear_tarea_valida_prioridad(self) -> None:
        for prioridad_invalida in ("urgente", "ALTA", "", None):
            with self.subTest(prioridad=prioridad_invalida):
                with self.assertRaises(ErrorValidacionTarea):
                    crear_tarea(
                        self.ruta_db,
                        "Título válido",
                        prioridad=prioridad_invalida,  # type: ignore[arg-type]
                    )

    def test_crear_tarea_valida_estado(self) -> None:
        for estado_invalido in ("en_progreso", "PENDIENTE", "", None):
            with self.subTest(estado=estado_invalido):
                with self.assertRaises(ErrorValidacionTarea):
                    crear_tarea(
                        self.ruta_db,
                        "Título válido",
                        estado=estado_invalido,  # type: ignore[arg-type]
                    )

    def test_listar_tareas_vacia_y_ordenada_por_id(self) -> None:
        self.assertEqual(listar_tareas(self.ruta_db), [])

        t1 = crear_tarea(self.ruta_db, "Primera", prioridad="baja", estado="pendiente")
        t2 = crear_tarea(self.ruta_db, "Segunda", prioridad="alta", estado="pendiente")
        t3 = crear_tarea(self.ruta_db, "Tercera", prioridad="alta", estado="completada")

        todas = listar_tareas(self.ruta_db)
        self.assertEqual([t["id"] for t in todas], [t1["id"], t2["id"], t3["id"]])

        pendientes = listar_tareas(self.ruta_db, estado="pendiente")
        self.assertEqual([t["id"] for t in pendientes], [t1["id"], t2["id"]])

        altas = listar_tareas(self.ruta_db, prioridad="alta")
        self.assertEqual([t["id"] for t in altas], [t2["id"], t3["id"]])

        altas_pendientes = listar_tareas(
            self.ruta_db, estado="pendiente", prioridad="alta"
        )
        self.assertEqual([t["id"] for t in altas_pendientes], [t2["id"]])

        sin_coincidencias = listar_tareas(
            self.ruta_db, estado="completada", prioridad="baja"
        )
        self.assertEqual(sin_coincidencias, [])

    def test_listar_tareas_valida_filtros(self) -> None:
        with self.assertRaises(ErrorValidacionTarea):
            listar_tareas(self.ruta_db, estado="desconocido")

        with self.assertRaises(ErrorValidacionTarea):
            listar_tareas(self.ruta_db, prioridad="critica")

        with self.assertRaises(ErrorValidacionTarea):
            listar_tareas(self.ruta_db, estado="desconocido", prioridad="alta")

        with self.assertRaises(ErrorValidacionTarea):
            listar_tareas(self.ruta_db, estado="pendiente", prioridad="critica")

    def test_obtener_tarea_existente_y_no_encontrada(self) -> None:
        creada = crear_tarea(self.ruta_db, "Leer documentación", descripcion="SQLite")
        obtenida = obtener_tarea(self.ruta_db, creada["id"])
        self.assertEqual(obtenida, creada)

        with self.assertRaises(TareaNoEncontradaError):
            obtener_tarea(self.ruta_db, 999)

    def test_actualizar_tarea_parcial_multiple_y_sin_cambios(self) -> None:
        tarea = crear_tarea(
            self.ruta_db,
            "Inicial",
            descripcion="Desc inicial",
            prioridad="baja",
            estado="pendiente",
        )

        sin_cambios = actualizar_tarea(self.ruta_db, tarea["id"])
        self.assertEqual(sin_cambios, tarea)

        por_titulo = actualizar_tarea(self.ruta_db, tarea["id"], titulo="  Renombrada  ")
        self.assertEqual(por_titulo["titulo"], "Renombrada")
        self.assertEqual(por_titulo["descripcion"], "Desc inicial")

        por_desc = actualizar_tarea(
            self.ruta_db, tarea["id"], descripcion="Nueva descripción"
        )
        self.assertEqual(por_desc["descripcion"], "Nueva descripción")

        multiple = actualizar_tarea(
            self.ruta_db,
            tarea["id"],
            prioridad="alta",
            estado="completada",
        )
        self.assertEqual(multiple["titulo"], "Renombrada")
        self.assertEqual(multiple["descripcion"], "Nueva descripción")
        self.assertEqual(multiple["prioridad"], "alta")
        self.assertEqual(multiple["estado"], "completada")
        self.assertEqual(multiple["creada_en"], tarea["creada_en"])

    def test_actualizar_tarea_no_encontrada(self) -> None:
        with self.assertRaises(TareaNoEncontradaError):
            actualizar_tarea(self.ruta_db, 999, titulo="No existe")

    def test_actualizar_tarea_validaciones_no_modifican_registro(self) -> None:
        original = crear_tarea(
            self.ruta_db,
            "Intacta",
            descripcion="Original",
            prioridad="media",
            estado="pendiente",
        )

        with self.assertRaises(ErrorValidacionTarea):
            actualizar_tarea(self.ruta_db, original["id"], titulo="   ")
        with self.assertRaises(ErrorValidacionTarea):
            actualizar_tarea(self.ruta_db, original["id"], descripcion=100)  # type: ignore[arg-type]
        with self.assertRaises(ErrorValidacionTarea):
            actualizar_tarea(self.ruta_db, original["id"], prioridad="extrema")
        with self.assertRaises(ErrorValidacionTarea):
            actualizar_tarea(self.ruta_db, original["id"], estado="archivada")

        self.assertEqual(obtener_tarea(self.ruta_db, original["id"]), original)

    def test_eliminar_tarea_existente_y_no_encontrada(self) -> None:
        tarea = crear_tarea(self.ruta_db, "Temporal")
        eliminar_tarea(self.ruta_db, tarea["id"])

        with self.assertRaises(TareaNoEncontradaError):
            obtener_tarea(self.ruta_db, tarea["id"])
        self.assertEqual(listar_tareas(self.ruta_db), [])

        with self.assertRaises(TareaNoEncontradaError):
            eliminar_tarea(self.ruta_db, tarea["id"])

    def test_obtener_resumen_db_vacia(self) -> None:
        resumen = obtener_resumen(self.ruta_db)
        self.assertEqual(
            resumen,
            {
                "total": 0,
                "por_estado": {"pendiente": 0, "completada": 0},
                "por_prioridad": {"baja": 0, "media": 0, "alta": 0},
            },
        )

    def test_obtener_resumen_con_tareas_actualizaciones_y_eliminacion(self) -> None:
        t1 = crear_tarea(self.ruta_db, "T1", prioridad="baja", estado="pendiente")
        t2 = crear_tarea(self.ruta_db, "T2", prioridad="media", estado="pendiente")
        crear_tarea(self.ruta_db, "T3", prioridad="alta", estado="pendiente")
        crear_tarea(self.ruta_db, "T4", prioridad="alta", estado="completada")

        self.assertEqual(
            obtener_resumen(self.ruta_db),
            {
                "total": 4,
                "por_estado": {"pendiente": 3, "completada": 1},
                "por_prioridad": {"baja": 1, "media": 1, "alta": 2},
            },
        )

        actualizar_tarea(self.ruta_db, t1["id"], estado="completada", prioridad="alta")
        eliminar_tarea(self.ruta_db, t2["id"])

        self.assertEqual(
            obtener_resumen(self.ruta_db),
            {
                "total": 3,
                "por_estado": {"pendiente": 1, "completada": 2},
                "por_prioridad": {"baja": 0, "media": 0, "alta": 3},
            },
        )


if __name__ == "__main__":
    unittest.main()
