"""Tiendas que se consultan. Agregar una tienda WooCommerce es agregar un bloque aquí.

Para saber si una tienda sirve, abre en el navegador:
  https://LA-TIENDA/wp-json/wc/store/v1/products?per_page=3
Si devuelve JSON con productos, funciona con este mismo conector.
"""
TIENDAS = {
    "tiendahabana": {
        "nombre": "TiendaHabana",
        "base": "https://tiendahabana.com",
        "provincias": ["La Habana"],  # fija: solo entrega en La Habana
    },
    "lafamilyshop": {
        "nombre": "La Family Shop",
        "base": "https://lafamilyshop.com",
        "provincias": None,  # se lee de las categorías de cada producto
    },
}

PROVINCIAS = [
    "Pinar del Río", "Artemisa", "La Habana", "Mayabeque", "Matanzas", "Villa Clara",
    "Cienfuegos", "Sancti Spíritus", "Ciego de Ávila", "Camagüey", "Las Tunas", "Holguín",
    "Granma", "Santiago de Cuba", "Guantánamo", "Isla de la Juventud",
]
