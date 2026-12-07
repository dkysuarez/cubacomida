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
