import unittest

from cubacomida.supermarket23 import extraer, leer_tarjeta, numero


def tarjeta(textos, titulo="Muslos de pollo 10 lb", **k):
    return {"id": "1", "textos": textos, "entero": " ".join(t for t, _ in textos), "alt": "", "titulo": titulo, **k}


class Supermarket23(unittest.TestCase):
    def test_precio(self):
        for textos, precio in [
            ([("31", False), ("$12.50", False)], 12.5),                      # el 31 suelto era el error de la v1
            ([("US$ 20,00", True), ("US$ 15,90", False)], 15.9),             # rebaja: el tachado no cuenta
            ([("$", False), ("8", False), (".75", False)], None),
            ([("$1.25 / lb", False), ("$12.50", False)], 12.5),
            ([("18.40 USD", False)], 18.4),
            ([("Entrega en 31 días", False)], None),
        ]:
            with self.subTest(textos):
                x = leer_tarjeta(tarjeta(textos))
                self.assertEqual(x and x[1], precio)
        self.assertEqual([numero("1,234.50"), numero("7"), numero("7,5")], [1234.5, 7, 7.5])

    def test_producto(self):
        p = extraer([tarjeta([("$12.50", False)])])["1"]
        self.assertEqual((p["tipo"], p["cant"], p["url"]), ("pollo", 10, "https://www.supermarket23.com/es/producto/1"))

    def test_marca_repetida_y_agotado(self):
        t = [("$5.88", False)]
        self.assertEqual(leer_tarjeta(tarjeta(t, "Picadillo de res Tobías (1 kg / 2.2 lb) TOBÍAS"))[0], "Picadillo de res Tobías (1 kg / 2.2 lb)")
        self.assertEqual(leer_tarjeta(tarjeta(t, "Masas Y&D Ricos (1 kg) Y&D RICOS"))[0], "Masas Y&D Ricos (1 kg)")
        self.assertIsNone(leer_tarjeta(tarjeta(t + [("Agotado", False)])))

    def test_carnes(self):
        t = [("$9.90", False)]
        for nombre, tipo, cant in [
            ("Filetes de pechuga de pollo Diversso (1 kg / 2.2 lb)", "pechuga", 2.2),
            ("Filete de cerdo crudo Avituaia (460 g / 1 lb)", "cerdo", 1),
            ("Filetes de res La Finca (1.3 kg / 2.87 lb)", "res", 2.9),
            ("Carne de Res de primera Pida (1. 36 kg / 3 lb)", "res", 3),
            ("Bistec de pulpa de bola de res La Mulata (1 kg / 2.2 lb)", "res", 2.2),
            ("Cuartos traseros pollo Country Pride (2 x 4.54 kg / 10 lb)", "pollo", 20),
        ]:
            with self.subTest(nombre):
                p = extraer([tarjeta(t, nombre)])["1"]
                self.assertEqual((p["tipo"], round(p["cant"] or 0, 1)), (tipo, cant))
        self.assertEqual(extraer([tarjeta(t, "Alimento para perros Jimm (1 kg / 2.2 lb)")]), {})
        self.assertEqual(extraer([tarjeta(t, "Huevo blanco importado PDL LMC (4 x 12 U)")])["1"]["cant"], 48)
        for nombre in ("Rodajas de limón deshidratadas (45 g)", "Adobo para carne de cerdo (30 g)", "Carne de res tipo spam Texana (400 g)"):
            self.assertIsNone(extraer([tarjeta(t, nombre)])["1"]["tipo"], nombre)
