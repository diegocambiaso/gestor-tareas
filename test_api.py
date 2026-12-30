"""Pruebas de integración para la API FastAPI en api.py."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app


class TestAPI(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)

        self.ruta_db = Path(self._temp_dir.name) / "api_test.db"
        env_patcher = patch.dict(os.environ, {"TAREAS_DB": str(self.ruta_db)})
        env_patcher.start()
        self.addCleanup(env_patcher.stop)

        client = TestClient(app)
        self.client = client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)

    def test_raiz_devuelve_estado_ok(self) -> None:
        respuesta = self.client.get("/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json(), {"estado": "ok", "servicio": "gestor-tareas"})

    def test_ciclo_completo_crud(self) -> None:
        inicial = self.client.get("/tareas")
        self.assertEqual(inicial.status_code, 200)
        self.assertEqual(inicial.json(), [])

        creacion_1 = self.client.post("/tareas", json={"titulo": "Crear API"})
        self.assertEqual(creacion_1.status_code, 201)
        tarea_1 = creacion_1.json()
        self.assertEqual(tarea_1["id"], 1)
        self.assertEqual(tarea_1["titulo"], "Crear API")
        self.assertEqual(tarea_1["descripcion"], "")
        self.assertEqual(tarea_1["prioridad"], "media")
        self.assertEqual(tarea_1["estado"], "pendiente")
        self.assertIn("creada_en", tarea_1)

        creacion_2 = self.client.post(
            "/tareas",
            json={
                "titulo": "Desplegar servicio",
                "descripcion": "Configurar entorno",
                "prioridad": "alta",
            },
        )
        self.assertEqual(creacion_2.status_code, 201)
        tarea_2 = creacion_2.json()

        listado = self.client.get("/tareas")
        self.assertEqual(listado.status_code, 200)
        self.assertEqual([t["id"] for t in listado.json()], [tarea_1["id"], tarea_2["id"]])

        filtradas = self.client.get("/tareas", params={"prioridad": "alta"})
        self.assertEqual(filtradas.status_code, 200)
        self.assertEqual([t["id"] for t in filtradas.json()], [tarea_2["id"]])

        obtener = self.client.get(f"/tareas/{tarea_1['id']}")
        self.assertEqual(obtener.status_code, 200)
        self.assertEqual(obtener.json(), tarea_1)

        patch_1 = self.client.patch(
            f"/tareas/{tarea_1['id']}",
            json={"estado": "completada", "descripcion": "Hecha"},
        )
        self.assertEqual(patch_1.status_code, 200)
        actualizada_1 = patch_1.json()
        self.assertEqual(actualizada_1["titulo"], "Crear API")
        self.assertEqual(actualizada_1["prioridad"], "media")
        self.assertEqual(actualizada_1["estado"], "completada")
        self.assertEqual(actualizada_1["descripcion"], "Hecha")

        patch_2 = self.client.patch(
            f"/tareas/{tarea_1['id']}",
            json={"titulo": "  API lista  ", "prioridad": "baja"},
        )
        self.assertEqual(patch_2.status_code, 200)
        actualizada_2 = patch_2.json()
        self.assertEqual(actualizada_2["titulo"], "API lista")
        self.assertEqual(actualizada_2["prioridad"], "baja")
        self.assertEqual(actualizada_2["estado"], "completada")

        eliminacion = self.client.delete(f"/tareas/{tarea_1['id']}")
        self.assertEqual(eliminacion.status_code, 200)
        self.assertEqual(eliminacion.json(), {"eliminada": True, "id": tarea_1["id"]})

        obtener_eliminada = self.client.get(f"/tareas/{tarea_1['id']}")
        self.assertEqual(obtener_eliminada.status_code, 404)

    def test_errores_404_cuando_no_existe(self) -> None:
        self.assertEqual(self.client.get("/tareas/999").status_code, 404)
        self.assertEqual(
            self.client.patch("/tareas/999", json={"titulo": "Actualizada"}).status_code,
            404,
        )
        self.assertEqual(self.client.delete("/tareas/999").status_code, 404)

    def test_errores_422_en_creacion(self) -> None:
        casos_invalidos = [
            {},
            {"titulo": ""},
            {"titulo": "   "},
            {"titulo": "Ok", "prioridad": "urgente"},
        ]
        for payload in casos_invalidos:
            with self.subTest(payload=payload):
                respuesta = self.client.post("/tareas", json=payload)
                self.assertEqual(respuesta.status_code, 422)

    def test_errores_422_en_actualizacion_no_modifica_tarea(self) -> None:
        creacion = self.client.post(
            "/tareas",
            json={"titulo": "Intacta", "descripcion": "Original", "prioridad": "media"},
        )
        self.assertEqual(creacion.status_code, 201)
        original = creacion.json()

        casos_invalidos = [
            {"titulo": "   "},
            {"prioridad": "extrema"},
            {"estado": "archivada"},
            {"titulo": None},
        ]
        for payload in casos_invalidos:
            with self.subTest(payload=payload):
                respuesta = self.client.patch(f"/tareas/{original['id']}", json=payload)
                self.assertEqual(respuesta.status_code, 422)

        obtener = self.client.get(f"/tareas/{original['id']}")
        self.assertEqual(obtener.status_code, 200)
        self.assertEqual(obtener.json(), original)

    def test_filtros_combinados_en_listar_tareas(self) -> None:
        t1 = self.client.post("/tareas", json={"titulo": "Baja pendiente", "prioridad": "baja"}).json()
        t2 = self.client.post("/tareas", json={"titulo": "Alta pendiente", "prioridad": "alta"}).json()
        t3 = self.client.post("/tareas", json={"titulo": "Alta completada", "prioridad": "alta"}).json()
        patch_resp = self.client.patch(f"/tareas/{t3['id']}", json={"estado": "completada"})
        self.assertEqual(patch_resp.status_code, 200)

        pendientes = self.client.get("/tareas", params={"estado": "pendiente"})
        self.assertEqual(pendientes.status_code, 200)
        self.assertEqual([t["id"] for t in pendientes.json()], [t1["id"], t2["id"]])

        altas = self.client.get("/tareas", params={"prioridad": "alta"})
        self.assertEqual(altas.status_code, 200)
        self.assertEqual([t["id"] for t in altas.json()], [t2["id"], t3["id"]])

        altas_pendientes = self.client.get(
            "/tareas", params={"estado": "pendiente", "prioridad": "alta"}
        )
        self.assertEqual(altas_pendientes.status_code, 200)
        self.assertEqual([t["id"] for t in altas_pendientes.json()], [t2["id"]])

        sin_coincidencias = self.client.get(
            "/tareas", params={"estado": "completada", "prioridad": "baja"}
        )
        self.assertEqual(sin_coincidencias.status_code, 200)
        self.assertEqual(sin_coincidencias.json(), [])

    def test_filtros_invalidos_en_listar_tareas_devuelven_422(self) -> None:
        casos_invalidos = [
            {"estado": "en_progreso"},
            {"prioridad": "critica"},
            {"estado": "invalido", "prioridad": "alta"},
            {"estado": "pendiente", "prioridad": "invalida"},
        ]
        for params in casos_invalidos:
            with self.subTest(params=params):
                respuesta = self.client.get("/tareas", params=params)
                self.assertEqual(respuesta.status_code, 422)

    def test_obtener_resumen(self) -> None:
        vacio = self.client.get("/resumen")
        self.assertEqual(vacio.status_code, 200)
        self.assertEqual(
            vacio.json(),
            {
                "total": 0,
                "por_estado": {"pendiente": 0, "completada": 0},
                "por_prioridad": {"baja": 0, "media": 0, "alta": 0},
            },
        )

        t1 = self.client.post("/tareas", json={"titulo": "T1", "prioridad": "baja"}).json()
        t2 = self.client.post("/tareas", json={"titulo": "T2", "prioridad": "media"}).json()
        self.client.post("/tareas", json={"titulo": "T3", "prioridad": "alta"})
        self.client.patch(f"/tareas/{t1['id']}", json={"estado": "completada"})
        self.client.delete(f"/tareas/{t2['id']}")

        resumen = self.client.get("/resumen")
        self.assertEqual(resumen.status_code, 200)
        self.assertEqual(
            resumen.json(),
            {
                "total": 2,
                "por_estado": {"pendiente": 1, "completada": 1},
                "por_prioridad": {"baja": 1, "media": 0, "alta": 1},
            },
        )

    def test_interfaz_web_en_app_devuelve_html(self) -> None:
        html = self.client.get("/app/")
        self.assertEqual(html.status_code, 200)
        self.assertIn("text/html", html.headers.get("content-type", ""))
        self.assertIn("<html", html.text.lower())
        self.assertIn("Gestor de Tareas", html.text)

        css = self.client.get("/app/styles.css")
        self.assertEqual(css.status_code, 200)
        self.assertIn("text/css", css.headers.get("content-type", ""))

        js = self.client.get("/app/app.js")
        self.assertEqual(js.status_code, 200)
        self.assertIn("javascript", js.headers.get("content-type", ""))

    def test_cabeceras_cors_activas(self) -> None:
        respuesta = self.client.get(
            "/tareas", headers={"Origin": "http://localhost:5500"}
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            respuesta.headers.get("access-control-allow-origin"),
            "http://localhost:5500",
        )

        preflight = self.client.options(
            "/tareas",
            headers={
                "Origin": "http://127.0.0.1:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        self.assertEqual(preflight.status_code, 200)
        self.assertEqual(
            preflight.headers.get("access-control-allow-origin"),
            "http://127.0.0.1:3000",
        )
        self.assertIn("POST", preflight.headers.get("access-control-allow-methods", ""))

        externa = self.client.get(
            "/tareas", headers={"Origin": "https://externo.example"}
        )
        self.assertNotIn("access-control-allow-origin", externa.headers)


if __name__ == "__main__":
    unittest.main()
