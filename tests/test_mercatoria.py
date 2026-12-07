import json
import unittest

from cubacomida import mercatoria
from cubacomida.recolectar import armar


def producto(code, nombre, precio, estados, **k):
    return {"code": code, "name": nombre, "finalPrice": precio, "enable": True, "hasStock": True, "hasVariant": False, "slug": f"x-{code}",
            "media": [], "stores": [{"enable": True, "hidden": False, "locations": ["22", "23", "40", "9999"]}],
            "shipping": {"rules": {"via": "ALLOW", "place": [{"country": "53", "state": e} for e in estados]}}, **k}


class Mercatoria(unittest.TestCase):
    def test_leer(self):
        lista = [producto("1", "Arroz blanco (5 x 1 kg)", 8.200000001, ["23", "40", "34"]), producto("2", "Arroz sin destino (1 kg)", 2, []),
                 producto("3", "Arroz agotado (1 kg)", 2, ["23"], hasStock=False)]
        datos = {"props": {"pageProps": {"dehydratedState": {"queries": [{"state": {"data": None}}, {"state": {"data": {"data": lista}}}]}}}}
        html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(datos)}</script>'.encode()
        p, = mercatoria.leer(lambda url: (html, {}), armar, 0)
        self.assertEqual((p["id"], p["eur"], p["tipo"], round(p["cant"]), p["provincias"], p["url"]),
                         ("1", 8.2, "arroz", 11, ["La Habana", "Isla de la Juventud"], "https://www.mercatoria.store/catalog/x-1"))
