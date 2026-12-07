import os
import tempfile
import unittest

try:
    from fastapi.testclient import TestClient
except (ImportError, RuntimeError):
    raise unittest.SkipTest("Instala requirements-dev.txt para probar el servidor")

_tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["CUBACOMIDA_DB"] = os.path.join(_tmp.name, "u.db")
os.environ["CUBACOMIDA_CUENTAS"] = "1"

from cubacomida import servidor, usuarios  # noqa: E402

A = {"correo": " Ana@Correo.com", "clave": "una-clave-larga"}


class Servidor(unittest.TestCase):
    def setUp(self):
        usuarios.iniciar()
        with usuarios.db() as c:
            c.execute("DELETE FROM usuarios")
            c.execute("DELETE FROM codigos")
        servidor._intentos.clear()
        self.c = self.cliente()

    def cliente(self):
        return TestClient(servidor.app, base_url="https://testserver", headers={"x-cubacomida": "1"})

    def test_cuenta(self):
        self.assertIsNone(self.c.get("/api/yo").json())
        r = self.c.post("/api/registro", json=A)
        self.assertEqual((r.status_code, r.json()["correo"], r.json()["pro"]), (200, "ana@correo.com", False))
        for atributo in ("HttpOnly", "Secure", "SameSite=lax"):
            self.assertIn(atributo, r.headers["set-cookie"])
        self.assertEqual(self.c.post("/api/registro", json=A).status_code, 409)
        self.c.post("/api/salir")
        self.assertIsNone(self.c.get("/api/yo").json())
        self.assertEqual(self.c.post("/api/entrar", json={**A, "clave": "equivocada"}).status_code, 401)
        self.assertEqual(self.c.post("/api/entrar", json=A).status_code, 200)
        self.assertEqual(self.c.delete("/api/yo").status_code, 204)
        self.assertEqual(self.c.post("/api/entrar", json=A).status_code, 401)

    def test_pro(self):
        self.c.post("/api/registro", json=A)
        al = {"tipo": "arroz", "provincia": 2, "eur": .8}
        self.assertEqual(self.c.post("/api/alertas", json=al).status_code, 200)
        self.assertEqual(self.c.post("/api/alertas", json={**al, "eur": .7}).json()[0]["eur"], .7)
        self.assertEqual(self.c.post("/api/alertas", json={**al, "tipo": "pollo"}).status_code, 402)
        self.assertEqual(self.c.put("/api/jaba", json={"jaba": {"arroz": 5}}).status_code, 402)
        cod = usuarios.crear_codigo(30)
        self.assertTrue(self.c.post("/api/codigo", json={"codigo": cod.lower()}).json()["pro"])
        self.assertEqual(self.c.post("/api/codigo", json={"codigo": cod}).status_code, 400)
        self.assertEqual(self.c.post("/api/alertas", json={**al, "tipo": "pollo"}).status_code, 200)
        self.assertEqual(self.c.put("/api/jaba", json={"jaba": {"arroz": 5}}).status_code, 204)
        self.assertEqual(self.c.get("/api/yo").json()["jaba"], {"arroz": 5})

    def test_historico_gratis_es_limitado(self):
        viejo = lambda: any(h[0] == "2026-03-30" for p in self.c.get("/datos-2.json").json()["productos"] for h in p.get("h", []))
        self.assertFalse(viejo())
        self.c.post("/api/registro", json=A)
        self.c.post("/api/codigo", json={"codigo": usuarios.crear_codigo(1)})
        self.assertTrue(viejo())

    def test_no_toca_lo_de_otro(self):
        self.c.post("/api/registro", json=A)
        id_ = self.c.post("/api/alertas", json={"tipo": "arroz", "provincia": 2, "eur": 1}).json()[0]["id"]
        otro = self.cliente()
        otro.post("/api/registro", json={**A, "correo": "b@b.co"})
        otro.delete(f"/api/alertas/{id_}")
        self.assertEqual(len(self.c.get("/api/yo").json()["alertas"]), 1)

    def test_cuentas_apagadas(self):
        servidor.CUENTAS = False
        servidor._cache.clear()
        try:
            self.assertEqual(self.c.post("/api/registro", json=A).status_code, 404)
            d = self.c.get("/datos-2.json").json()
            self.assertNotIn("plan", d)
            self.assertTrue(any(h[0] == "2026-03-30" for p in d["productos"] for h in p.get("h", [])))
        finally:
            servidor.CUENTAS = True
            servidor._cache.clear()

    def test_el_navegador_revisa_si_hay_version_nueva(self):
        for ruta in ("/", "/app.js", "/sw.js", "/datos-2.json"):
            self.assertIn("no-cache", self.c.get(ruta).headers["cache-control"])

    def test_protecciones(self):
        self.assertEqual(self.c.post("/api/entrar", json=A, headers={"x-cubacomida": ""}).status_code, 403)
        estados = [self.c.post("/api/entrar", json=A).status_code for _ in range(11)]
        self.assertEqual(estados, [401] * 10 + [429])
        for ruta in ("/../privado/usuarios.db", "/%2e%2e/privado/usuarios.db", "/data/catalogo.json"):
            self.assertEqual(self.c.get(ruta).status_code, 404)
