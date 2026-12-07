"""Prueba qué proveedores de data/proveedores.csv publican su catálogo en JSON.

Uso: python -m cubacomida.sondear
     python -m cubacomida.sondear URL...   (guarda esas páginas en muestra/, para preparar un lector)
Respeta robots.txt y hace pocas peticiones por sitio. No intenta saltarse bloqueos.
"""
import csv
import json
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser

from .recolectar import AGENTE, DATA

RUTAS = {"WooCommerce": "/wp-json/wc/store/v1/products?per_page=3", "Shopify": "/products.json?limit=3"}


def pedir(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=25) as r:
        return r.read(3_000_000)


def reglas(base):
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(pedir(base + "/robots.txt").decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        if e.code not in (404, 410):
            raise
        rp.allow_all = True
    return rp


def probar(base):
    try:
        rp = reglas(base)
    except Exception as e:
        return f"no responde o bloquea ({e})"
    for nombre, ruta in RUTAS.items():
        if not rp.can_fetch(AGENTE, base + ruta):
            continue
        time.sleep(1)
        try:
            j = json.loads(pedir(base + ruta))
        except Exception:
            continue
        p = j if isinstance(j, list) else j.get("products") if isinstance(j, dict) else None
        if p and nombre == "WooCommerce" and "prices" in p[0]:
            return f"SIRVE: WooCommerce en {p[0]['prices'].get('currency_code')}, ejemplo: {p[0].get('name')}"
        if p and nombre == "Shopify" and "variants" in p[0]:
            return f"SIRVE: Shopify, ejemplo: {p[0].get('title')}"
    return "no da catálogo en JSON"


def muestras(urls):
    """Guarda páginas públicas para ver cómo están hechas. Lo que robots.txt no permite, no se pide."""
    carpeta = DATA.parent / "muestra"
    carpeta.mkdir(exist_ok=True)
    for i, url in enumerate(urls):
        base = "/".join(url.split("/")[:3])
        try:
            permitido = url.endswith("/robots.txt") or reglas(base).can_fetch(AGENTE, url)
            cuerpo = pedir(url) if permitido else b""
            print(f"{i} {url}: {len(cuerpo)} bytes" if permitido else f"{i} {url}: robots.txt no lo permite")
            (carpeta / f"{i}.txt").write_bytes(cuerpo)
        except Exception as e:
            print(f"{i} {url}: {e}")
        time.sleep(2)


def principal():
    if sys.argv[1:]:
        return muestras(sys.argv[1:])
    with open(DATA / "proveedores.csv", encoding="utf-8", newline="") as f:
        filas = [x for x in csv.DictReader(f) if x["estado"] == "por sondear"]
    for x in filas:
        print(f"{x['nombre']} ({x['web']}): {probar('https://' + x['web'])}")
        sys.stdout.flush()


if __name__ == "__main__":
    principal()
