import tempfile
import unittest
from pathlib import Path

from cubacomida.categorias import categoria_de
from cubacomida.construir import preparar
from cubacomida.normalizar import LB_POR_KG, cantidad_de, tipo_de
from cubacomida.recolectar import DatosSospechosos, anotar_cortes, anotar_historial, clasificar, convertir, leer_csv, validar

K = LB_POR_KG


class Normalizar(unittest.TestCase):
    # Nombres reales de las tiendas.
    def test_tipo_y_cantidad(self):
        for nombre, tipo, unidad, cant in [
            ("Arroz Grano Largo Del Valle 5 Lb", "arroz", "lb", 5),
            ("FRIJOLES NEGROS SAN DIEGO 1 Kg", "frijol", "lb", K),
            ("AZUCAR 4 KG / 8,8 LB", "azucar", "lb", 4 * K),
            ("Azúcar Blanca Refinada (2 Lb)", "azucar", "lb", 2),
            ("ACEITE de Girasol 700 ml VIMA", "aceite", "l", .7),
            ("ACEITE SUMAVI 1L", "aceite", "l", 1),
            ("Cartón de Huevos (30 huevos) ⭐ FRESCOS", "huevo", "ud", 30),
            ("HUEVOS 2 paquetes 12 unids (24 HUEVOS)", "huevo", "ud", 24),
            ("CAJA DE CUARTOS DE POLLO 40 lb (18kg) (4 paq. x 10 lb) (OFERTA)", "pollo", "lb", 40),
            ("CAJA DE MUSLOS DE POLLO 12 KG (6 paq. 2 kg dentro)", "pollo", "lb", 12 * K),
            ("CUARTOS DE POLLO 10 LB (OFERTA)", "pollo", "lb", 10),
            ("Chuletas de Cerdo (2,5-3lb)", "cerdo", "lb", 2.5),
            ("CERDO TROCEADO VIMA 1,3 kg -1,4 kg", "cerdo", "lb", 1.3 * K),
            ("750 kg CHULETAS DE CERDO sin hueso", "cerdo", "lb", None),
            ("Palomilla de RES SWIFT. Sellado USA 6.6 kg – 7 kg (14,5 lb minimo)", "res", "lb", 6.6 * K),
            ("Picadillo 500 gr de RES 100 % , Carne Importada", "picadillo_res", "lb", .5 * K),
            ("Papel Higiénico BISSÚ 12 ROLLOS", "papel", "rollo", 12),
            ("Café 100 % molido VIMA 250 g.", "cafe", "lb", .25 * K),
            ("Pasta Tomate Vima 400 gr", "tomate", "lb", .4 * K),
        ]:
            with self.subTest(nombre):
                self.assertEqual(tipo_de(nombre), tipo)
                got = cantidad_de(nombre, unidad)
                self.assertIsNone(got) if cant is None else self.assertAlmostEqual(got, cant, 3)

    def test_multiplica_paquetes(self):
        self.assertAlmostEqual(cantidad_de("Yogurt 4 vasitos x 120 gr", "lb"), .48 * K, 3)

    def test_no_compara_lo_que_no_es(self):
        for n in ["50 lbs de frijoles (saco)+ 40 libras de arroz", "Filetes de Caballa en Aceite 950 gr",
                  "Judías con Chorizos 415 gr", "Carne de Res Fiambre (Corner Beff Loaf) 320 gr",
                  "FRIJOLES COLORADOS 2,5 kg CISTER",
                  "NOODLES MARUCHA sabor CARNE DE RES 85 GR", "BISTET DE HIGADO DE RES 1 KG", "Carne de RES PAMPEANO en conserva 340 gr"]:
            with self.subTest(n):
                self.assertIsNone(tipo_de(n))


def crudo(**k):
    return {"id": 1, "name": "Arroz 5lb", "permalink": "https://lafamilyshop.com/producto/a/", "is_in_stock": True,
            "prices": {"price": "799", "currency_code": "EUR", "currency_minor_unit": 2},
            "categories": [{"name": "Mercadito de Alimentos para La Habana"}, {"name": "Artemisa"}], **k}


class Recolectar(unittest.TestCase):
    def test_convertir(self):
        p = convertir(crudo(), "lafamilyshop")
        self.assertEqual((p["eur"], p["tipo"], p["cant"], p["provincias"]), (7.99, "arroz", 5, ["Artemisa", "La Habana"]))

    def test_foto_solo_de_la_tienda(self):
        f = lambda u: convertir(crudo(images=[{"thumbnail": u}]), "lafamilyshop")["foto"]
        self.assertEqual(f("https://lafamilyshop.com/a-231x231.png"), "https://lafamilyshop.com/a-231x231.png")
        self.assertEqual([f("https://otra.com/a.png"), f("javascript:1")], ["", ""])

    def test_tienda_en_dolares(self):
        c = crudo(permalink="https://superexitus.com/producto/a/")
        self.assertIsNone(convertir(c, "superexitus"))  # llegó en EUR y esa tienda cobra en USD
        c["prices"]["currency_code"] = "USD"
        p = convertir(c, "superexitus")
        estado = {"tiendas": {"superexitus": {"fecha": "2026-12-07", "productos": [p]}}}
        hist = [{"fecha": f, "tienda": "superexitus", "id": "1", "eur": e} for f, e in (("2026-12-01", "8.88"), ("2026-12-07", "7.99"))]
        d = preparar(estado, hist, [], {"usd_por_eur": 1.11}, "2026-12-07")["productos"][0]
        self.assertEqual((p["eur"], d["e"], d["h"][0][1]), (7.99, 7.1982, 8.0))

    def test_provincias_abreviadas(self):
        c = crudo(permalink="https://esencialpack.com/producto/a/", categories=[{"name": n} for n in ("Mercado Pinar", "Mercado Santiago", "Mercado Sancti Spíritus")])
        self.assertEqual(convertir(c, "esencialpack")["provincias"], ["Pinar del Río", "Sancti Spíritus", "Santiago de Cuba"])

    def test_solo_comida_y_aseo(self):
        for cat, nombre, clave in [("Electrodomésticos", "Licuadora", "lafamilyshop"), ("Hogar", "Crema 50ml – Dikson", "lafamilyshop")]:
            self.assertIsNone(convertir(crudo(name=nombre, categories=[{"name": cat}]), clave))
        usd = {"price": "799", "currency_code": "USD", "currency_minor_unit": 2}
        a = lambda cat: convertir(crudo(permalink="https://alawao.com/producto/a/", prices=usd, categories=[{"name": cat}]), "alawao")
        self.assertIsNone(a("Óptica"))
        self.assertEqual(len(a("Despensa")["provincias"]), 15)

    def test_descarta(self):
        self.assertIsNone(convertir(crudo(is_in_stock=False), "lafamilyshop"))
        self.assertIsNone(convertir(crudo(permalink="javascript:alert(1)"), "lafamilyshop"))

    def test_frena_el_error_de_los_31_dolares(self):
        with self.assertRaises(DatosSospechosos):
            validar([{"eur": 31.0}] * 158, [])
        with self.assertRaises(DatosSospechosos):
            validar([{"eur": i} for i in range(1, 11)], [{}] * 100)
        validar([{"eur": i} for i in range(1, 101)], [{}] * 100)

    def test_tamano_absurdo_no_se_compara(self):
        f = lambda i, n, e: {"tienda": "tiendahabana", "id": str(i), "nombre": n, "url": "", "eur": e, "provincias": []}
        ps = [f(i, "Refresco 2 L", 2.4) for i in range(4)] + [f(9, "Refresco 300 cl", .87)]
        self.assertEqual([p["tipo"] for p in clasificar({"tiendas": {"tiendahabana": {"productos": ps}}}, 1.1)], ["refresco"] * 4 + [None])

    def test_otro_peso_corta_el_historico(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "c.csv"
            anotar_cortes([{"tienda": "x", "id": "1", "nombre": "Cerdo 1,5 kg"}, {"tienda": "x", "id": "2", "nombre": "Arroz BLANCO 1 kg"}],
                          [{"id": "1", "nombre": "Cerdo 0,7 kg"}, {"id": "2", "nombre": "Arroz 1 kg"}], "d", r)
            self.assertEqual([f["id"] for f in leer_csv(r)], ["1"])

    def test_categorias(self):
        for n, c in [("Atún en Aceite Vegetal", "pescado"), ("Pasta Dental COLGATE", "aseo"), ("Cerdo + Pollo + Aceite", "combos"),
                     ("Combo Desayuno", "combos"), ("Shampoo + Acondicionador Almendra", "aseo"), ("Leche en Polvo 1 KG (500 gr + 500 gr)", "lacteos"), ("PASTA PENNE 500 gr", "granos"),
                     ("Pasta Tomate Vima", "despensa"), ("Bistec de Lomo de Cerdo", "cerdo"), ("Tomate Fresco (1lb)", "viandas")]:
            with self.subTest(n):
                self.assertEqual(categoria_de(n), c)

    def test_historial_solo_guarda_cambios(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "h.csv"
            p = {"tienda": "x", "id": "1", "eur": 2.0}
            self.assertEqual([anotar_historial([p], "d1", r), anotar_historial([p], "d2", r),
                              anotar_historial([{**p, "eur": 1.8}], "d3", r)], [1, 0, 1])
            self.assertEqual(len(leer_csv(r)), 2)


if __name__ == "__main__":
    unittest.main()
