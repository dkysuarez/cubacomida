"""Genera el sitio estático en sitio/.

Uso: python -m cubacomida.construir            (datos reales)
     python -m cubacomida.construir --muestra  (data/muestra.psv, para ver el diseño)
"""
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .normalizar import TIPOS
from .recolectar import DATA, armar, leer_csv
from .tiendas import PROVINCIAS, TIENDAS

RAIZ = DATA.parent
DIAS_VIGENTE = 7  # un precio más viejo que esto no se publica


def muestra():
    tiendas = {}
    for linea in (DATA / "muestra.psv").read_text("utf-8").splitlines():
        if not linea or linea.startswith("#"):
            continue
        clave, id_, nombre, slug, eur = linea.split("|")
        provincias = TIENDAS[clave]["provincias"] or ["Artemisa", "La Habana", "Mayabeque", "Ciego de Ávila"]
        url = f"{TIENDAS[clave]['base']}/producto/{slug}/" if slug else TIENDAS[clave]["base"] + "/"
        tiendas.setdefault(clave, {"fecha": "2026-12-07", "productos": []})["productos"].append(
            armar(clave, id_, nombre, url, float(eur), provincias))
    return {"tiendas": tiendas}


def preparar(estado, historial, tasas, hoy, es_muestra=False):
    cambios = {}
    for f in historial:
        cambios.setdefault((f["tienda"], f["id"]), []).append([f["fecha"], float(f["eur"])])
    limite = (datetime.fromisoformat(hoy) - timedelta(days=DIAS_VIGENTE)).date().isoformat()
    comparables, resto, tiendas = [], [], {}
    for clave, t in estado["tiendas"].items():
        if clave not in TIENDAS or (t["fecha"] < limite and not es_muestra):
            continue
        tiendas[clave] = {"n": TIENDAS[clave]["nombre"], "b": TIENDAS[clave]["base"], "f": t["fecha"]}
        for p in t["productos"]:
            fila = {"t": clave, "n": p["nombre"], "u": p["url"][len(TIENDAS[clave]["base"]):], "e": p["eur"],
                    "p": [PROVINCIAS.index(x) for x in p["provincias"]]}
            h = cambios.get((clave, p["id"]), [])
            if len(h) > 1:
                fila["h"] = h[-12:]
            if p["tipo"]:
                comparables.append({**fila, "k": p["tipo"], "c": p["cant"]})
            else:
                resto.append(fila)
    return {"tipos": {k: {"n": v[0], "u": v[1], "q": v[2]} for k, v in TIPOS.items()},
            "provincias": PROVINCIAS, "tiendas": tiendas, "tasas": tasas, "muestra": es_muestra,
            "productos": comparables}, resto


def a_json(x):
    # "<" escapado: un nombre de producto no puede cerrar la etiqueta <script>.
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def principal():
    es_muestra = "--muestra" in sys.argv
    ahora = datetime.now(timezone(timedelta(hours=-5)))
    estado = muestra() if es_muestra else json.loads((DATA / "catalogo.json").read_text("utf-8"))
    historial = [] if es_muestra else leer_csv(DATA / "historial.csv")
    tasas = json.loads((DATA / "tasas.json").read_text("utf-8"))
    datos, resto = preparar(estado, historial, tasas, ahora.date().isoformat(), es_muestra)
    if not datos["productos"]:
        sys.exit("No hay precios vigentes: no se publica un sitio vacío.")
    web, sitio = RAIZ / "web", RAIZ / "sitio"
    shutil.rmtree(sitio, ignore_errors=True)
    sitio.mkdir()
    html = (web / "index.html").read_text("utf-8")
    css, js = (web / "estilo.css").read_text("utf-8"), (web / "app.js").read_text("utf-8")
    if es_muestra:  # un solo archivo, se abre con doble clic
        datos["resto"] = resto
    for marca, valor in (("/*CSS*/", css), ("/*DATOS*/", a_json(datos)), ("/*JS*/", js)):
        html = html.replace(marca, valor)
    (sitio / "index.html").write_text(html, "utf-8")
    (sitio / "catalogo.json").write_text(json.dumps(resto, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (sitio / "sw.js").write_text((web / "sw.js").read_text("utf-8"), "utf-8")
    for f in ("manifest.webmanifest", "icono.svg"):
        shutil.copy(web / f, sitio / f)
    print(f"sitio/: {len(datos['productos'])} comparables y {len(resto)} más; portada de {len(html.encode()) // 1024} KB")


if __name__ == "__main__":
    principal()
