"""Prepara los datos para la página y genera la versión estática en sitio/.

Uso: python -m cubacomida.construir
     python -m cubacomida.construir --unico   (todo en un solo archivo, para una demo)
"""
import json
import re
import shutil
import sys
from datetime import date, datetime, timedelta, timezone

from . import grupos
from .categorias import PUBLICAS, categoria_de
from .normalizar import BASICOS, TIPOS, plano
from .recolectar import DATA, a_eur, clasificar, leer_csv, sumar_manuales
from .tiendas import PROVINCIAS, TIENDAS

RAIZ = DATA.parent
GEMELAS = ("supermarket23", "mercatoria")
DIAS_VIGENTE = 7  # un precio más viejo que esto no se publica


def hoy_cuba():
    return datetime.now(timezone(timedelta(hours=-5))).date().isoformat()


def restar(hoy, dias):
    return (date.fromisoformat(hoy) - timedelta(days=dias)).isoformat()


def enlace(T, p):
    """La dirección de un producto según la regla de su tienda. {s} es el nombre en minúsculas y con guiones."""
    s = re.sub(r"[\s-]+", "-", re.sub(r"[^a-z0-9\s-]", "", plano(p["nombre"]))).strip("-")
    return T.get("enlace", "").replace("{s}", s).replace("{i}", p["id"])


def sin_paquetes(productos):
    """"Arroz (12 x 1 kg)" repite "Arroz (1 kg)". Y hay lomos iguales en diez pesos distintos.
    De cada producto quedan el más chico y, si ahorra un 5% o más, el que sale mejor."""
    familias = {}
    for p in productos:
        m = re.search(r"\( ?(\d+) ?[xX×] ?", p["n"])
        if p.get("k") and "(" in p["n"]:
            familia, trae = plano(p["n"].split("(")[0]), p["c"]
        else:
            familia, trae = plano(p["n"][:m.start()] + "(" + p["n"][m.end():] if m else p["n"]), int(m[1]) if m else 1
        familias.setdefault((p["t"], p.get("k"), familia, *p["p"]), []).append((trae, p))
    quedan = set()
    for f in familias.values():
        chico, mejor = min(f, key=lambda x: (x[0], x[1]["e"])), min(f, key=lambda x: x[1]["e"] / x[0])
        quedan |= {id(chico[1])} | ({id(mejor[1])} if mejor[1]["e"] / mejor[0] <= .95 * chico[1]["e"] / chico[0] else set())
    return [p for p in productos if id(p) in quedan]


def preparar(estado, historial, diario, tasas, hoy, dias_historial=None, cortes=()):
    """dias_historial limita cuánto pasado se entrega (None: todo)."""
    desde = restar(hoy, dias_historial) if dias_historial else ""
    corte = {(f["tienda"], f["id"]): f["fecha"] for f in cortes}
    cambios = {}
    for f in sorted(historial, key=lambda f: f["fecha"]):
        ficha = (f["tienda"], f["id"])
        if f["fecha"] >= corte.get(ficha, ""):
            cambios.setdefault(ficha, []).append([f["fecha"], float(f["eur"])])
    productos, tiendas, todos = [], {}, clasificar(estado, tasas["usd_por_eur"])
    # Mercatoria revende lo de Supermarket23. El mismo producto sale una vez por provincia, donde cueste menos.
    mejor = {}
    for p in todos:
        if p["tienda"] in GEMELAS and estado["tiendas"][p["tienda"]]["fecha"] >= restar(hoy, DIAS_VIGENTE):
            for x in p["provincias"]:
                mejor[p["nombre"].lower(), x] = min(mejor.get((p["nombre"].lower(), x), (9e9, 0)), (p["eur"], GEMELAS.index(p["tienda"])))
    for clave, t in estado["tiendas"].items():
        if clave not in TIENDAS or t["fecha"] < restar(hoy, DIAS_VIGENTE):
            continue
        repetidos = {}
        T, f = TIENDAS[clave], a_eur(clave, tasas["usd_por_eur"])
        base = T["base"]
        tiendas[clave] = {"n": T["nombre"], "b": T.get("web", base), "f": t["fecha"], "c": T["contacto"], "m": T["moneda"], "v": T.get("envio", ""), "a": T.get("enlace", "")}
        # "barato": en la tienda venden varios y repiten el mismo producto. En cada provincia queda el más barato.
        for p in sorted((x for x in todos if x["tienda"] == clave), key=lambda x: x["eur"] if T.get("barato") else 0):
            g = categoria_de(p["nombre"])
            if clave in GEMELAS:
                p["provincias"] = [x for x in p["provincias"] if mejor[p["nombre"].lower(), x][1] == GEMELAS.index(clave)]
                if not p["provincias"]:
                    continue
            if g not in PUBLICAS:
                continue
            fila = {"i": p["id"], "t": clave, "n": p["nombre"], "u": p["url"][len(base):], "e": round(p["eur"] * f, 6 if T["moneda"] == "CUP" else 4),
                    "g": g, "p": [PROVINCIAS.index(x) for x in p["provincias"]]}
            # La misma ficha repetida por provincia, al mismo precio, es un solo producto.
            if fila["u"] == enlace(T, p):  # la página lo arma igual (tienda.js): son miles de direcciones menos que bajar
                del fila["u"]
            if T.get("barato"):
                cubiertas = repetidos.setdefault(p["nombre"].lower(), set())
                fila["p"] = [x for x in fila["p"] if x not in cubiertas]
                if not fila["p"]:
                    continue
                cubiertas.update(fila["p"])
            igual = repetidos.setdefault((p["nombre"], p["eur"]), fila)
            if igual is not fila:
                igual["p"] = sorted({*igual["p"], *fila["p"]})
                continue
            h = [[x[0], round(x[1] * f, 4)] for x in cambios.get((clave, p["id"]), []) if x[0] >= desde]
            if len(h) > 1:
                fila["h"] = h[-60:]
            if p["foto"] and clave != "mercatoria":
                fila["f"] = p["foto"].removeprefix(base)
            if p["tipo"]:
                fila.update(k=p["tipo"], c=p["cant"])
            productos.append(fila)
    productos = sin_paquetes(productos)
    for clave, t in tiendas.items():
        suyos = [p for p in productos if p["t"] == clave]
        t.update(q=len(suyos), l=sorted({x for p in suyos for x in p["p"]}))
    serie = {}
    for f in diario:
        if f["fecha"] >= desde and f["tienda"] in tiendas and f["tipo"] in TIPOS:
            serie.setdefault(f["tipo"], []).append([f["fecha"], f["tienda"], round(float(f["min"]) * a_eur(f["tienda"], tasas["usd_por_eur"]), 4)])
    return {"tipos": {k: {"n": v[0], "u": v[1], "q": v[2]} for k, v in TIPOS.items()},
            "basicos": BASICOS, "categorias": PUBLICAS, "provincias": PROVINCIAS,
            "tiendas": tiendas, "tasas": tasas, "serie": serie, "productos": productos, "hoy": hoy}


def cargar(dias_historial=None):
    historial = leer_csv(DATA / "historial_inicial.csv") + leer_csv(DATA / "historial.csv")
    estado = json.loads((DATA / "catalogo.json").read_text("utf-8"))
    sumar_manuales(estado)
    grupos.sumar(estado, json.loads((DATA / "tasas.json").read_text("utf-8")), hoy_cuba())
    return preparar(estado, historial, leer_csv(DATA / "diario.csv"),
                    json.loads((DATA / "tasas.json").read_text("utf-8")), hoy_cuba(), dias_historial, leer_csv(DATA / "cortes.csv"))


def de_provincia(datos, i):
    """Cada teléfono baja solo lo de su provincia: con datos móviles se nota."""
    return {**datos, "productos": [p for p in datos["productos"] if i in p["p"]]}


def principal():
    datos = cargar()
    if not datos["productos"]:
        sys.exit("No hay precios vigentes: no se publica un sitio vacío.")
    web, sitio = RAIZ / "web", RAIZ / "sitio"
    shutil.rmtree(sitio, ignore_errors=True)
    shutil.copytree(web, sitio)
    # "<" escapado: un nombre de producto no puede cerrar la etiqueta <script>.
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    for i in range(len(PROVINCIAS)):
        (sitio / f"datos-{i}.json").write_text(json.dumps(de_provincia(datos, i), ensure_ascii=False, separators=(",", ":")), "utf-8")
    if "--unico" in sys.argv:
        html = (web / "index.html").read_text("utf-8")
        html = re.sub(r"<link[^>]*estilo\.css[^>]*>", lambda _: "<style>" + (web / "estilo.css").read_text("utf-8") + "</style>", html)
        html = re.sub(r"<script[^>]*app\.js[^>]*></script>", "", html)
        html = html.replace("</body>", f'<script type="application/json" id="datos">{texto}</script>\n<script type="module">' + (web / "app.js").read_text("utf-8").replace("</script", "<\\/script") + "</script>\n</body>")
        (sitio / "demo.html").write_text(html, "utf-8")
    print(f"sitio/: {len(datos['productos'])} productos, datos de {len(texto.encode()) // 1024} KB")


if __name__ == "__main__":
    principal()
