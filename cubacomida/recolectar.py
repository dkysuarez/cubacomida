"""Lee los catálogos públicos, guarda el estado actual y el histórico de precios.

Uso: python -m cubacomida.recolectar
Sin dependencias: solo la biblioteca estándar.
"""
import csv
import gzip
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import median

from . import mercatoria
from .normalizar import TIPOS, cantidad_de, plano, tamano_en, tipo_de
from .tiendas import ALIAS, FUERA, PROVINCIAS, TIENDAS

DATA = Path(__file__).resolve().parent.parent / "data"
MAX_PAGINAS = 60
AGENTE = "CubaComida/2.0 (+https://github.com/dkysuarez/cubacomida)"


HOSTS_FOTO = ("i0.wp.com", "i1.wp.com", "i2.wp.com")  # servicio de imágenes de WordPress


def hosts(tienda):
    h = urllib.parse.urlsplit(tienda["base"]).hostname.removeprefix("www.")
    api = urllib.parse.urlsplit(tienda.get("api", tienda["base"])).hostname
    return tuple(dict.fromkeys((h, "www." + h, api)))


class DatosSospechosos(Exception):
    pass


def descargar(url, cabeceras=None, intentos=3):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept-Encoding": "gzip", **(cabeceras or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                cuerpo = r.read()
                return gzip.decompress(cuerpo) if r.headers.get("Content-Encoding") == "gzip" else cuerpo, r.headers
        except OSError:
            if i == intentos - 1:
                raise
            time.sleep(5 * (i + 1))


def madres(categorias, arbol):
    """Nombres de las categorías de arriba: en algunas tiendas la provincia solo está ahí."""
    for c in categorias:
        id_, vistos = arbol.get(c.get("id"), ("", 0))[1], set()
        while id_ in arbol and id_ not in vistos:
            vistos.add(id_)
            yield arbol[id_][0]
            id_ = arbol[id_][1]


def leer_arbol(base):
    arbol, pagina, total = {}, 1, 1
    while pagina <= min(total, 10):
        cuerpo, cab = descargar(f"{base}/wp-json/wc/store/v1/products/categories?per_page=100&page={pagina}")
        total = int(cab.get("X-WP-TotalPages") or 1)
        arbol |= {c["id"]: (plano(html.unescape(c["name"])), c.get("parent", 0)) for c in json.loads(cuerpo)}
        pagina += 1
    return arbol


def convertir(crudo, clave, arbol=None):
    """Producto de la API de WooCommerce a nuestro formato. None si no se puede usar.

    El campo "eur" guarda el precio en la moneda de la tienda; construir.py lo pasa a euros
    con la tasa del día. Así un cambio del dólar no parece un cambio de precio.
    """
    t = TIENDAS[clave]
    precios = crudo.get("prices") or {}
    if precios.get("currency_code") != t["moneda"] or not crudo.get("is_in_stock"):
        return None
    eur = int(precios.get("price") or 0) / 10 ** int(precios.get("currency_minor_unit", 2))
    url = crudo.get("permalink", "").replace(t.get("api", t["base"]) + "/", t["base"] + "/", 1)
    if eur <= 0 or not url.startswith(t["base"] + "/"):
        return None
    nombre = " ".join(html.unescape(crudo["name"]).split())
    if t.get("resumen") and not tamano_en(nombre):
        tam = tamano_en(html.unescape(re.sub(r"<[^>]+>", " ", crudo.get("short_description") or ""))[:80])
        nombre += f" ({tam})" if tam else ""
    cats = " | ".join(plano(html.unescape(c["name"])) for c in crudo.get("categories", []))
    if re.search(FUERA, f"{cats} | {plano(nombre)}") or not re.search(t.get("solo", ""), cats):
        return None
    if t["provincias"] is None:
        cats += " | " + " | ".join(madres(crudo.get("categories", []), arbol or {}))
        provincias = [p for p in PROVINCIAS if re.search(rf"\b{ALIAS.get(p, plano(p))}\b", cats)]
    else:
        provincias = t["provincias"]
    foto = ((crudo.get("images") or [{}])[0].get("thumbnail") or "").replace("&amp;", "&")
    if urllib.parse.urlsplit(foto).scheme != "https" or urllib.parse.urlsplit(foto).hostname not in (*hosts(t), *HOSTS_FOTO):
        foto = ""
    return armar(clave, str(crudo["id"]), nombre, url, eur, provincias,
                 variable=bool(precios.get("price_range")), foto=foto)


def armar(tienda, id_, nombre, url, eur, provincias, variable=False, foto=""):
    # Un producto con variantes muestra el precio de la más barata, no el del tamaño del nombre.
    tipo = None if variable else tipo_de(nombre)
    cant = cantidad_de(nombre, TIPOS[tipo][1]) if tipo else None
    return {"tienda": tienda, "id": id_, "nombre": nombre, "url": url, "eur": round(eur, 2),
            "provincias": provincias, "tipo": tipo if cant else None, "cant": cant,
            "variable": variable, "foto": foto}


def leer_tienda(clave):
    if clave == "mercatoria":
        return mercatoria.leer(descargar, armar)
    base, pagina, total, salida = TIENDAS[clave].get("api", TIENDAS[clave]["base"]), 1, 1, {}
    arbol = leer_arbol(base) if TIENDAS[clave]["provincias"] is None else {}
    while pagina <= min(total, MAX_PAGINAS):
        cuerpo, cab = descargar(f"{base}/wp-json/wc/store/v1/products?per_page=100&page={pagina}&orderby=id")
        total = int(cab.get("X-WP-TotalPages") or 1)
        for crudo in json.loads(cuerpo):
            p = convertir(crudo, clave, arbol)
            if p:
                salida[p["id"]] = p
        pagina += 1
        time.sleep(1.5)  # sin apuro: es el servidor de otro
    return list(salida.values())


def validar(nuevos, anteriores):
    """Frena datos rotos antes de publicarlos (en la v1 una tienda entera salió a $31)."""
    if not nuevos:
        raise DatosSospechosos("no llegó ningún producto")
    if len(nuevos) < len(anteriores) * 0.5:
        raise DatosSospechosos(f"de {len(anteriores)} productos se pasó a {len(nuevos)}")
    if len(nuevos) >= 20:
        precio, veces = Counter(p["eur"] for p in nuevos).most_common(1)[0]
        if veces > len(nuevos) * 0.4:
            raise DatosSospechosos(f"{veces} de {len(nuevos)} productos cuestan {precio}")


def actualizar_tasas(tasas, hoy):
    try:
        xml, _ = descargar("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml")
        for nodo in ET.fromstring(xml).iter():
            if nodo.get("currency") == "USD":
                tasas["usd_por_eur"] = float(nodo.get("rate"))
    except Exception as e:
        print(f"Tasa USD sin actualizar: {e}", file=sys.stderr)
    token = os.environ.get("ELTOQUE_TOKEN")
    if token:
        try:
            q = urllib.parse.urlencode({"date_from": f"{hoy} 00:00:01", "date_to": f"{hoy} 23:59:01"})
            cuerpo, _ = descargar(f"https://tasas.eltoque.com/v1/trmi?{q}", {"Authorization": f"Bearer {token}"})
            tasas["cup_por_eur"] = float(json.loads(cuerpo)["tasas"]["ECU"])
            tasas["fecha_cup"] = hoy
        except Exception as e:
            print(f"Tasa CUP sin actualizar: {e}", file=sys.stderr)
    return tasas


def leer_csv(ruta):
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def anotar_historial(productos, hoy, ruta):
    """Una línea solo cuando el precio cambia, para que el archivo crezca despacio."""
    ultimo = {(f["tienda"], f["id"]): float(f["eur"]) for f in leer_csv(ruta)}
    nuevo = not ruta.exists()
    n = 0
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if nuevo:
            w.writerow(["fecha", "tienda", "id", "eur"])
        for p in productos:
            if ultimo.get((p["tienda"], p["id"])) != p["eur"]:
                w.writerow([hoy, p["tienda"], p["id"], p["eur"]])
                n += 1
    return n


def anotar_cortes(nuevos, previos, hoy, ruta):
    """La tienda a veces reutiliza una ficha con otro peso. Ahí el histórico empieza de nuevo."""
    antes = {p["id"]: p["nombre"] for p in previos}
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if nuevo:
            w.writerow(["fecha", "tienda", "id"])
        for p in nuevos:
            a = antes.get(p["id"])
            if a and any(cantidad_de(a, u) != cantidad_de(p["nombre"], u) for u in ("lb", "l", "ud")):
                w.writerow([hoy, p["tienda"], p["id"]])


def a_eur(clave, usd):
    """Por cuánto se multiplica el precio de una tienda para tenerlo en euros."""
    if "a_eur" in TIENDAS[clave]:  # las ofertas de grupos, en CUP
        return TIENDAS[clave]["a_eur"]
    return 1 / usd if TIENDAS[clave]["moneda"] == "USD" else 1


def clasificar(estado, usd):
    """Todos los productos con las reglas actuales. Si el precio por unidad es absurdo frente a los
    parecidos, casi siempre la tienda escribió mal el tamaño ("300 cl" por 300 ml): no se compara."""
    productos = [reclasificar(p) for c, t in estado["tiendas"].items() if c in TIENDAS for p in t["productos"]]
    unidad = lambda p: p["eur"] / p["cant"] * a_eur(p["tienda"], usd)
    de_grupo = lambda p: p["tienda"].startswith("g-")  # los revisa una persona, y en la calle es normal que salga mucho más barato
    grupos = {}
    for p in productos:
        if p["tipo"] and not de_grupo(p):
            grupos.setdefault(p["tipo"], {}).setdefault(p["tienda"], []).append(unidad(p))
    # Absurdo es estar lejos de los dos: del producto del medio y de la tienda del medio. Así una tienda enorme no decide sola.
    normal = {k: (median(x for v in g.values() for x in v), median(median(v) for v in g.values()))
              for k, g in grupos.items() if sum(map(len, g.values())) >= 4}
    for p in productos:
        if p["tipo"] in normal and not de_grupo(p) and not any(0.35 <= unidad(p) / n <= 3 for n in normal[p["tipo"]]):
            p["tipo"] = p["cant"] = None
    return productos


def anotar_diario(estado, ruta, usd):
    """Resumen por día, tienda y tipo: de aquí salen las gráficas del histórico."""
    hechos = {(f["fecha"], f["tienda"]) for f in leer_csv(ruta)}
    nuevo, productos = not ruta.exists(), clasificar(estado, usd)
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if nuevo:
            w.writerow(["fecha", "tienda", "tipo", "min", "mediana", "n"])
        for clave, t in estado["tiendas"].items():
            if (t["fecha"], clave) in hechos:
                continue
            grupos = {}
            for p in productos:
                if p["tienda"] == clave and p["tipo"]:
                    grupos.setdefault(p["tipo"], []).append(p["eur"] / p["cant"])
            for tipo, v in sorted(grupos.items()):
                w.writerow([t["fecha"], clave, tipo, round(min(v), 4), round(median(v), 4), len(v)])


def reclasificar(p):
    """Aplica las reglas actuales a lo ya guardado, sin volver a descargar."""
    return armar(p["tienda"], p["id"], p["nombre"], p["url"], p["eur"], p["provincias"],
                 p.get("variable", False), p.get("foto", ""))


def sumar_manuales(estado):
    """Agrega las tiendas que se leen desde la PC. Devuelve las que traen datos más nuevos."""
    nuevas = []
    for clave, t in TIENDAS.items():
        ruta = DATA / f"{clave}.json"
        if t.get("manual") and ruta.exists():
            d = json.loads(ruta.read_text("utf-8"))
            previo = estado["tiendas"].get(clave, {"fecha": "", "productos": []})
            if d["fecha"] >= previo["fecha"]:
                estado["tiendas"][clave] = d
                if d["fecha"] > previo["fecha"]:
                    nuevas.append((clave, d, previo["productos"]))
    return nuevas


def principal():
    hoy = datetime.now(timezone(timedelta(hours=-5))).date().isoformat()
    DATA.mkdir(exist_ok=True)
    ruta = DATA / "catalogo.json"
    estado = json.loads(ruta.read_text("utf-8")) if ruta.exists() else {"tiendas": {}}
    tasas = json.loads((DATA / "tasas.json").read_text("utf-8"))
    anotar_diario(estado, DATA / "diario.csv", tasas["usd_por_eur"])  # por si faltaba el día anterior
    bien = 0
    for clave, d, previos in sumar_manuales(estado):
        anotar_cortes(d["productos"], previos, d["fecha"], DATA / "cortes.csv")
        anotar_historial(d["productos"], d["fecha"], DATA / "historial.csv")
        print(f"{clave}: {len(d['productos'])} productos leídos en tu PC el {d['fecha']}")
    for clave in (k for k, t in TIENDAS.items() if not t.get("manual")):
        previos = estado["tiendas"].get(clave, {}).get("productos", [])
        dias = (date.fromisoformat(hoy) - date.fromisoformat(estado["tiendas"][clave]["fecha"])).days if previos else 99
        if dias < TIENDAS[clave].get("cada", 0):
            print(f"{clave}: se leyó hace {dias} días, todavía no toca")
            continue
        try:
            nuevos = leer_tienda(clave)
            validar(nuevos, previos)
        except Exception as e:  # una tienda caída no tumba a las demás
            print(f"{clave}: se conservan los datos anteriores ({e})", file=sys.stderr)
            continue
        estado["tiendas"][clave] = {"fecha": hoy, "productos": nuevos}
        anotar_cortes(nuevos, previos, hoy, DATA / "cortes.csv")
        n = anotar_historial(nuevos, hoy, DATA / "historial.csv")
        bien += 1
        print(f"{clave}: {len(nuevos)} productos, {sum(bool(p['tipo']) for p in nuevos)} comparables, {n} precios nuevos o cambiados")
    if not bien:
        sys.exit("Ninguna tienda respondió; no se cambió nada.")
    tasas = actualizar_tasas(tasas, hoy)
    (DATA / "tasas.json").write_text(json.dumps(tasas, indent=1) + "\n", "utf-8")
    anotar_diario(estado, DATA / "diario.csv", tasas["usd_por_eur"])
    temporal = ruta.with_suffix(".tmp")  # el servidor nunca lee un archivo a medias
    temporal.write_text(json.dumps(estado, ensure_ascii=False, indent=0) + "\n", "utf-8")
    temporal.replace(ruta)


if __name__ == "__main__":
    principal()
