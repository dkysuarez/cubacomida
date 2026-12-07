"""Lee el catálogo público de Mercatoria (mercatoria.store).

No hay lista de categorías: se busca por palabra, como haría una persona. Cada página trae sus
productos en JSON, con el precio y las provincias a las que llega. Su robots.txt permite /catalog.
"""
import json
import re
import time
import urllib.parse

from .normalizar import plano
from .tiendas import FUERA, PROVINCIAS

BUSCAR = ("arroz", "frijol", "azúcar", "aceite", "huevo", "pollo", "picadillo", "cerdo", "carne de res", "leche", "queso",
          "mantequilla", "harina", "sal", "café", "espagueti", "pasta", "tomate", "malanga", "detergente", "jabón", "papel higiénico",
          "garbanzo", "lenteja", "pescado", "atún", "salchicha", "jamón", "chorizo", "yogur", "mayonesa", "vinagre", "galleta",
          "refresco", "jugo", "malta", "champú", "pasta dental", "lavavajillas", "cebolla", "ajo", "chícharo")
PAGINAS = 8
# Códigos oficiales de las provincias cubanas.
CODIGOS = dict(zip([str(x) for x in range(21, 36)] + ["40"], PROVINCIAS))


def productos_en(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    consultas = json.loads(m[1])["props"]["pageProps"]["dehydratedState"]["queries"] if m else []
    for q in consultas:
        d = (q.get("state") or {}).get("data")
        lista = d.get("data") if isinstance(d, dict) else None
        if isinstance(lista, list) and lista and isinstance(lista[0], dict) and "finalPrice" in lista[0]:
            return lista
    return []


def provincias_de(p):
    """Adonde la tienda dice que lo lleva. Si no lo dice claro, lista vacía."""
    reglas = (p.get("shipping") or {}).get("rules") or {}
    if reglas.get("via") != "ALLOW":
        return []
    codigos = {x.get("state") for x in reglas.get("place") or [] if x.get("country") == "53"}
    tiendas = [set(t.get("locations") or []) for t in p.get("stores") or [] if t.get("enable") and not t.get("hidden")]
    if tiendas and any(tiendas):
        codigos &= set().union(*tiendas)
    return [n for c, n in CODIGOS.items() if c in codigos]


def convertir(p, armar):
    nombre, precio, provincias = " ".join((p.get("name") or "").split()), p.get("finalPrice"), provincias_de(p)
    if not (nombre and precio and provincias and p.get("enable") and p.get("hasStock", True)) or p.get("likeNew") or re.search(FUERA, plano(nombre)):
        return None
    foto = next((m.get("thumb") for m in p.get("media") or [] if m.get("main")), "") or ""
    return armar("mercatoria", str(p["code"]), nombre, f"https://www.mercatoria.store/catalog/{p['slug']}", precio, provincias,
                 bool(p.get("hasVariant")), foto if foto.startswith("https://") else "")


def leer(descargar, armar, pausa=2):
    salida, vistos = {}, set()
    for palabra in BUSCAR:
        for pagina in range(1, PAGINAS + 1):
            q = urllib.parse.urlencode({"query": palabra, "page": pagina, "sort": "order"})
            lista = productos_en(descargar(f"https://www.mercatoria.store/catalog?{q}")[0].decode("utf-8", "replace"))
            time.sleep(pausa)  # sin apuro: es el servidor de otro
            nuevos = [p for p in lista if p.get("code") not in vistos]
            vistos |= {p.get("code") for p in lista}
            for crudo in nuevos:
                p = convertir(crudo, armar)
                if p:
                    salida[p["id"]] = p
            if len(lista) < 24:
                break
    return list(salida.values())
