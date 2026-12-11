import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from cubacomida import grupos
from cubacomida.construir import preparar, sin_paquetes
from cubacomida.tiendas import TIENDAS

TASAS = {"usd_por_eur": 1.1, "cup_por_eur": 1100}
FUENTE = {"nombre": "Mercadito Ana", "donde": "Facebook", "enlace": "https://www.facebook.com/groups/1", "provincias": ["La Habana"], "telefono": "5 555 1234"}


class Grupos(unittest.TestCase):
    def test_entender(self):
        for linea, nombre, precio, moneda in [
            ("🍚 Arroz 1 kg ➡️ 650 cup", "Arroz 1 kg", 650, "CUP"), ("Aceite 1L 1,100$", "Aceite 1L", 1100, "CUP"),
            ("*Paquete de pollo 10 lb* - 4500", "Paquete de pollo 10 lb", 4500, "CUP"), ("Cartón de huevos: 3 mil", "Cartón de huevos (30 huevos)", 3000, "CUP"),
            ("Malanga 120 la libra", "Malanga (1 lb)", 120, "CUP"), ("Libra de frijol negro 450", "Frijol negro (1 lb)", 450, "CUP"),
            ("Leche en polvo 1kg 2.500 cup / 6 usd", "Leche en polvo 1kg", 2500, "CUP"), ("Queso gouda 3 kg a 25 usd", "Queso gouda 3 kg", 25, "USD"),
            ("Café 250g 1200 cup. Llamar al 5 2345678 o 52345678", "Café 250g", 1200, "CUP"), ("Picadillo de 400 g en $350", "Picadillo de 400 g", 350, "CUP"),
        ]:
            with self.subTest(linea):
                self.assertEqual(grupos.ofertas_en(linea), [{"nombre": nombre, "precio": precio, "moneda": moneda}])
        self.assertEqual(grupos.ofertas_en("Hola vecinos\nEscribir al 52345678\nAbierto de 9 am a 6 pm\nAceite 5 L"), [])

    def test_dos_ofertas_en_un_renglon(self):
        r = grupos.ofertas_en("Vendo cartón de huevos a 4200, leche en polvo 1kg 5500\nPollo 10 lb, 7200")
        self.assertEqual([o["precio"] for o in r], [4200, 5500, 7200])

    def test_cada_oferta_guarda_su_moneda(self):
        d = {"fuentes": {}, "ofertas": []}
        grupos.anadir(d, {"nombre": "Ana", "donde": "Facebook", "enlace": "https://facebook.com/x", "provincias": ["La Habana"]},
                      [{"nombre": "Pollo paquete 10 lb", "precio": 9000, "moneda": "CUP"}, {"nombre": "Pollo paquete 10 lb", "precio": 10, "moneda": "USD"}], "", "2026-12-08")
        estado = {"tiendas": {}}
        grupos.sumar(estado, TASAS, "2026-12-08", d)
        cup, usd = preparar(estado, [], [], TASAS, "2026-12-08")["productos"]
        self.assertEqual((cup.get("m"), round(cup["e"] * 1100)), (None, 9000))
        self.assertEqual((usd["m"], round(usd["e"] * 1.1, 2)), ("USD", 10))

    def test_chat_de_whatsapp(self):
        chat = ("1/11/26, 9:00 a. m. - Ana: Arroz 1 kg 500\n6/12/26, 9:15 a.\u202fm. - +53 5 2345678: Hola\nArroz 1 kg 700\nAceite 1 L 2000 cup\n"
                "8/12/26, 10:15 p. m. - Luis Pérez: Arroz 1 kg 650\nChampú 900\n[8/12/26, 22:20:01] Eva: Café 250 g 1200")
        r = grupos.revisar(chat, "CUP", "2026-12-08")
        self.assertEqual({o["nombre"]: (o["precio"], o["fecha"]) for o in r if "No parece" not in o["nota"]},
                         {"Arroz 1 kg": (650, "2026-12-08"), "Aceite 1 L": (2000, "2026-12-06"), "Café 250 g": (1200, "2026-12-08")})
        self.assertNotIn("Luis", json.dumps(r, ensure_ascii=False))

    def test_telefono_solo_con_permiso(self):
        self.assertEqual(grupos.limpiar_fuente(FUENTE)["telefono"], "")
        self.assertEqual(grupos.limpiar_fuente({**FUENTE, "permiso": True, "telefono": "5555 1234"})["telefono"], "5355551234")
        for mal in ({"enlace": ""}, {"enlace": "javascript:alert(1)"}, {"provincias": ["Miami"]}):
            with self.assertRaises(ValueError):
                grupos.limpiar_fuente({**FUENTE, **mal})

    def test_publicar_y_vencer(self):
        d = {"fuentes": {}, "ofertas": []}
        o = [{"nombre": "Arroz 1 kg", "precio": 651, "moneda": "CUP"}]
        grupos.anadir(d, FUENTE, o, "", "2026-12-01")
        grupos.anadir(d, FUENTE, [{**o[0], "precio": 653}], "https://fb.com/p/1", "2026-12-02")
        ver = lambda hoy: (lambda e: (grupos.sumar(e, TASAS, hoy, d), preparar(e, [], [], TASAS, hoy))[1])({"tiendas": {}})
        self.addCleanup(lambda: [TIENDAS.pop(k) for k in list(TIENDAS) if k.startswith("g-")])
        p, = ver("2026-12-03")["productos"]
        self.assertEqual((round(p["e"] * 1100), p["k"], p["u"], p["p"]), (653, "arroz", "https://fb.com/p/1", [2]))
        caros = [{"tienda": "tiendahabana", "id": str(i), "nombre": "Arroz 1 kg", "url": "https://tiendahabana.com/", "eur": 5 + i, "provincias": ["La Habana"]} for i in range(5)]
        e = {"tiendas": {"tiendahabana": {"fecha": "2026-12-03", "productos": caros}}}
        grupos.sumar(e, TASAS, "2026-12-03", d)
        self.assertEqual([p.get("k") for p in preparar(e, [], [], TASAS, "2026-12-03")["productos"]], ["arroz"] * 2)  # barato de calle, pero real
        self.assertEqual(ver("2026-12-20")["productos"], [])

    def test_paquetes_repetidos(self):
        f = lambda n, e: {"t": "x", "n": n, "e": e, "p": [2]}
        self.assertEqual([p["n"] for p in sin_paquetes([f("Arroz (12 x 1 kg)", 11.9), f("Arroz (1 kg)", 1), f("Café (250 g)", 5), f("Café (4 x 250 g)", 15), f("Café (2 x 250 g)", 9)])],
                         ["Arroz (1 kg)", "Café (250 g)", "Café (4 x 250 g)"])

    def test_otra_web_no_puede_usar_la_pagina(self):
        s = ThreadingHTTPServer(("127.0.0.1", 0), grupos.Pagina)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (s.shutdown(), s.server_close()))
        def pedir(**h):
            r = urllib.request.Request(f"http://127.0.0.1:{s.server_port}/revisar", json.dumps({"texto": "Arroz 1 kg 650", "moneda": "CUP"}).encode(), h)
            try:
                return urllib.request.urlopen(r).status
            except urllib.error.HTTPError as e:
                e.close()
                return e.code
        self.assertEqual([pedir(), pedir(**{"x-cubacomida": "1", "Host": "malo.com"}), pedir(**{"x-cubacomida": "1"})], [403, 403, 200])


class Municipio(unittest.TestCase):
    def test_solo_municipios_de_la_habana(self):
        from cubacomida.grupos import limpiar_fuente
        base = {"nombre": "Pollo", "donde": "Facebook", "enlace": "https://x.com/p", "provincias": ["La Habana"]}
        self.assertEqual(limpiar_fuente({**base, "municipio": "Boyeros"})["municipio"], "Boyeros")
        self.assertEqual(limpiar_fuente({**base, "municipio": "Boyero"})["municipio"], "")
        self.assertEqual(limpiar_fuente({**base, "provincias": ["Matanzas"], "municipio": "Boyeros"})["municipio"], "")
