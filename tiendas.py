"""Tiendas que se consultan. Agregar una tienda WooCommerce es agregar un bloque aquí.

Para saber si una tienda sirve, abre en el navegador:
  https://LA-TIENDA/wp-json/wc/store/v1/products?per_page=3
Si devuelve JSON con productos, funciona con este mismo conector.

"contacto" lleva solo lo que el propio negocio publica en su web. Los números van con el
código del país y sin "+" ni espacios (34 España, 53 Cuba).
"""
TIENDAS = {
    "tiendahabana": {
        "nombre": "TiendaHabana",
        "base": "https://tiendahabana.com",
        "provincias": ["La Habana"],  # fija: solo entrega en La Habana
        "contacto": {"whatsapp": ["34677718454", "34699591820"], "telefono": "34677718454",
                     "correo": "ventas@tiendahabana.com"},
    },
    "lafamilyshop": {
        "nombre": "La Family Shop",
        "base": "https://lafamilyshop.com",
        "provincias": None,  # se lee de las categorías de cada producto
        "contacto": {"whatsapp": ["34691076611"], "telefono": "34691076611",
                     "horario": "Todos los días, de 10:00 a 20:00"},
    },
}

PROVINCIAS = [
    "Pinar del Río", "Artemisa", "La Habana", "Mayabeque", "Matanzas", "Villa Clara",
    "Cienfuegos", "Sancti Spíritus", "Ciego de Ávila", "Camagüey", "Las Tunas", "Holguín",
    "Granma", "Santiago de Cuba", "Guantánamo", "Isla de la Juventud",
]
