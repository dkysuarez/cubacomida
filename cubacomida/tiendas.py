"""Tiendas que se consultan. Agregar una tienda WooCommerce es agregar un bloque aquí.

La lista completa de proveedores está en data/proveedores.csv. Para saber cuáles dan su
catálogo:  python -m cubacomida.sondear

moneda      la que cobra la tienda (EUR o USD)
provincias  lista fija, o None si se lee de las categorías de cada producto
api         opcional: dirección del catálogo, si no es la misma de la web
resumen     opcional: True si el tamaño ("5lb") viene en la descripción corta y no en el nombre
manual      opcional: no la lee GitHub; sale de data/<clave>.json, que se genera en tu PC
barato      opcional: True si repite el mismo producto a varios precios; en cada provincia queda el más barato
cada        opcional: se lee cada tantos días, para no cargar su web
enlace      opcional: cómo se forma la dirección de un producto, con {i} (código) y {s} (nombre con guiones)
solo        opcional: solo entran productos con alguna categoría que coincida
envio       lo que la propia tienda dice sobre la entrega
contacto    solo lo que el negocio publica en su web. Números con código de país, sin "+"
            ni espacios (34 España, 53 Cuba, 1 EE. UU.). "whatsapp" puede ir vacío.
"""
PROVINCIAS = [
    "Pinar del Río", "Artemisa", "La Habana", "Mayabeque", "Matanzas", "Villa Clara",
    "Cienfuegos", "Sancti Spíritus", "Ciego de Ávila", "Camagüey", "Las Tunas", "Holguín",
    "Granma", "Santiago de Cuba", "Guantánamo", "Isla de la Juventud",
]

TIENDAS = {
    "tiendahabana": {
        "nombre": "TiendaHabana", "base": "https://tiendahabana.com", "moneda": "EUR",
        "provincias": ["La Habana"],
        "contacto": {"whatsapp": ["34677718454", "34699591820"], "telefono": "34677718454",
                     "correo": "ventas@tiendahabana.com"},
    },
    "lafamilyshop": {
        "nombre": "La Family Shop", "base": "https://lafamilyshop.com", "moneda": "EUR",
        "provincias": None,
        "envio": "La tienda dice que el precio incluye la entrega.",
        "contacto": {"whatsapp": ["34691076611"], "telefono": "34691076611",
                     "horario": "Todos los días, de 10:00 a 20:00"},
    },
    "esencialpack": {
        "nombre": "Esencial Pack", "base": "https://esencialpack.com", "moneda": "EUR",
        "provincias": None,
        "envio": "La entrega se paga aparte: entre 10 y 40 € según el lugar.",
        "contacto": {"whatsapp": ["34722819063"], "telefono": "34722819063", "correo": "info@esencialpack.com",
                     "horario": "Lunes a sábado, de 8:00 a 20:00, hora de Cuba"},
    },
    "mercavana": {
        "nombre": "Mercavana", "base": "https://www.mercavana.com", "moneda": "EUR",
        "provincias": ["La Habana"],
        "envio": "La tienda anuncia entrega gratis en La Habana.",
        "contacto": {"whatsapp": [], "telefono": "5363434656"},
    },
    "superexitus": {
        "nombre": "Superexitus", "base": "https://superexitus.com", "moneda": "USD",
        "provincias": ["La Habana"],
        "envio": "La tienda anuncia entrega gratis en La Habana.",
        "contacto": {"whatsapp": ["5359863840"], "telefono": "5359863840", "correo": "hola@superexitus.com"},
    },
    "propersa": {
        "nombre": "Propersa", "base": "https://propersa.com", "moneda": "USD",
        "provincias": ["La Habana"],
        "envio": "Entrega a domicilio según el municipio: el costo sale antes de confirmar. También puedes recoger en Calle H #555, entre 23 y 25, Plaza.",
        "contacto": {"whatsapp": [], "telefono": "", "correo": "contact@propersa.com"},
    },
    "alawao": {
        "nombre": "Alawao", "base": "https://alawao.com", "moneda": "USD",
        "provincias": PROVINCIAS[:-1],  # todas menos la Isla de la Juventud
        "solo": r"mercado|carnes|despensa|dulceria|bebidas|frutas|viandas|vegetales",
        "envio": "Muchos productos llevan envío gratis. Confírmalo para tu provincia.",
        "contacto": {"whatsapp": ["13056840984"], "telefono": "13056840984", "correo": "info@alawao.com"},
    },
    "lajabalina": {
        "nombre": "La Jabalina", "base": "https://lajabalina.com", "api": "https://wp.lajabalina.com", "moneda": "USD",
        "provincias": None,
        "envio": "Lo que llega depende de tu zona. Confirma el envío en la tienda.",
        "contacto": {"whatsapp": ["17868878125"], "telefono": "442035826273"},
    },
    "dimelocubano": {
        "nombre": "Dímelo Cubano", "base": "https://dimelocubano.com", "moneda": "USD", "resumen": True,
        "provincias": ["Pinar del Río", "Artemisa", "La Habana", "Mayabeque", "Matanzas", "Villa Clara", "Cienfuegos",
                       "Las Tunas", "Holguín"],
        "envio": "La entrega se paga aparte: 5 USD en La Habana y entre 5 y 20 USD en otras provincias.",
        "contacto": {"whatsapp": ["34611886788"], "telefono": "34611886788", "correo": "dimelocubano@gmail.com"},
    },
    "mercatoria": {  # lector propio: cubacomida/mercatoria.py
        "nombre": "Mercatoria", "base": "https://www.mercatoria.store", "moneda": "USD", "provincias": PROVINCIAS,
        "barato": True, "cada": 3, "enlace": "/catalog/{s}-{i}",
        "envio": "La entrega se paga aparte y depende de la provincia: unas 48 horas en La Habana y hasta 15 días hábiles en las demás.",
        "contacto": {"whatsapp": ["5350943752"], "telefono": "5350943752"},
    },
    "mercazon": {
        "nombre": "Mercazón", "enlace": "/es/product/{i}", "base": "https://mercazon.com", "moneda": "USD", "manual": True, "barato": True,
        "provincias": PROVINCIAS[:15],
        "envio": "La entrega se paga aparte: $5 en La Habana, $7 en Artemisa y Mayabeque, $10 en las otras capitales de provincia y $20 en los municipios.",
        "contacto": {"whatsapp": [], "telefono": ""},
    },
    "supermarket23": {
        "nombre": "Supermarket23", "enlace": "/es/producto/{i}", "base": "https://www.supermarket23.com", "moneda": "USD", "manual": True, "barato": True,
        "provincias": ["La Habana"],
        "envio": "La entrega se paga aparte y depende de la zona. Confírmala en la tienda.",
        "contacto": {"whatsapp": [], "telefono": "34911829973"},
    },
}

# CubaComida es de comida y aseo. Esto se queda fuera, por la categoría o por el nombre.
FUERA = (r"electronic|electrodom|\bconstruccion|ferreter|\bmotor|\bmotos?\b|deporte|\btintes?\b|maquillaje|\bperfumes?\b|perfumeria|joyer|\bparfums?\b|toilette|\btenis\b|colchon|canape"
         r"|para (?:perr|gat)[oa]s?|calzado|azulejo|bicicleta|mascotas|regalos|juguete|dikson|skullcandy|postal de|bolsa alawao|envio de paquetes"
         r"|\bapagones|energia solar|estaciones de energia|tarjetas? de regalo")
# Las tiendas abrevian las provincias en sus categorías.
ALIAS = {"Pinar del Río": r"pinar", "La Habana": r"habana", "Santiago de Cuba": r"santiago", "Isla de la Juventud": r"isla de la juventud"}
