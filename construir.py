"""Prepara los datos para la página y genera la versión estática en sitio/.

Uso: python -m cubacomida.construir
     python -m cubacomida.construir --unico   (todo en un solo archivo, para una demo)
"""
import json
import re
import shutil
import sys
from datetime import date, datetime, timedelta, timezone

from .categorias import CATEGORIAS, categoria_de
from .normalizar import BASICOS, TIPOS
from .recolectar import DATA, clasificar, leer_csv
from .tiendas import PROVINCIAS, TIENDAS

RAIZ = DATA.parent
DIAS_VIGENTE = 7  # un precio más viejo que esto no se publica


def hoy_cuba():
    return datetime.now(timezone(timedelta(hours=-5))).date().isoformat()


def restar(hoy, dias):
    return (date.fromisoformat(hoy) - timedelta(days=dias)).isoformat()


def preparar(estado, historial, diario, tasas, hoy, dias_historial=None, cortes=()):
    """dias_historial limita cuánto pasado se entrega (None: todo)."""
    desde = restar(hoy, dias_historial) if dias_historial else ""
    corte = {(f["tienda"], f["id"]): f["fecha"] for f in cortes}
    cambios = {}
    for f in sorted(historial, key=lambda f: f["fecha"]):
        ficha = (f["tienda"], f["id"])
        if f["fecha"] >= corte.get(ficha, ""):
            cambios.setdefault(ficha, []).append([f["fecha"], float(f["eur"])])
    productos, tiendas, todos = [], {}, clasificar(estado)
    for clave, t in estado["tiendas"].items():
        if clave not in TIENDAS or t["fecha"] < restar(hoy, DIAS_VIGENTE):
            continue
        base = TIENDAS[clave]["base"]
        tiendas[clave] = {"n": TIENDAS[clave]["nombre"], "b": base, "f": t["fecha"], "c": TIENDAS[clave]["contacto"]}
        for p in (x for x in todos if x["tienda"] == clave):
            fila = {"i": p["id"], "t": clave, "n": p["nombre"], "u": p["url"][len(base):], "e": p["eur"],
                    "g": categoria_de(p["nombre"]), "p": [PROVINCIAS.index(x) for x in p["provincias"]]}
            h = [x for x in cambios.get((clave, p["id"]), []) if x[0] >= desde]
            if len(h) > 1:
                fila["h"] = h[-60:]
            if p["foto"]:
                fila["f"] = p["foto"]
            if p["tipo"]:
                fila.update(k=p["tipo"], c=p["cant"])
            productos.append(fila)
    serie = {}
    for f in diario:
        if f["fecha"] >= desde and f["tienda"] in tiendas:
            serie.setdefault(f["tipo"], []).append([f["fecha"], f["tienda"], float(f["min"])])
    return {"tipos": {k: {"n": v[0], "u": v[1], "q": v[2]} for k, v in TIPOS.items()},
            "basicos": BASICOS, "categorias": {k: v[0] for k, v in CATEGORIAS.items()}, "provincias": PROVINCIAS,
            "tiendas": tiendas, "tasas": tasas, "serie": serie, "productos": productos, "hoy": hoy}


def cargar(dias_historial=None):
    historial = leer_csv(DATA / "historial_inicial.csv") + leer_csv(DATA / "historial.csv")
    return preparar(json.loads((DATA / "catalogo.json").read_text("utf-8")), historial, leer_csv(DATA / "diario.csv"),
                    json.loads((DATA / "tasas.json").read_text("utf-8")), hoy_cuba(), dias_historial, leer_csv(DATA / "cortes.csv"))


def principal():
    datos = cargar()
    if not datos["productos"]:
        sys.exit("No hay precios vigentes: no se publica un sitio vacío.")
    web, sitio = RAIZ / "web", RAIZ / "sitio"
    shutil.rmtree(sitio, ignore_errors=True)
    shutil.copytree(web, sitio)
    # "<" escapado: un nombre de producto no puede cerrar la etiqueta <script>.
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (sitio / "datos.json").write_text(texto, "utf-8")
    if "--unico" in sys.argv:
        html = (web / "index.html").read_text("utf-8")
        html = re.sub(r"<link[^>]*estilo\.css[^>]*>", lambda _: "<style>" + (web / "estilo.css").read_text("utf-8") + "</style>", html)
        html = re.sub(r"<script[^>]*app\.js[^>]*></script>", "", html)
        html = html.replace("</body>", f'<script type="application/json" id="datos">{texto}</script>\n<script type="module">' + (web / "app.js").read_text("utf-8").replace("</script", "<\\/script") + "</script>\n</body>")
        (sitio / "demo.html").write_text(html, "utf-8")
    print(f"sitio/: {len(datos['productos'])} productos, datos de {len(texto.encode()) // 1024} KB")


if __name__ == "__main__":
    principal()
