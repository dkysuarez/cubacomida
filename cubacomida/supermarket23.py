"""Lee Supermarket23 desde tu PC, abriendo sus páginas públicas de categorías en un navegador.

Uso: python -m cubacomida.supermarket23
Guarda data/supermarket23.json. Al subirlo con git, entra en la app y en el histórico.

Su web se arma con JavaScript, por eso no va con las demás tiendas. Solo abre páginas que su
robots.txt permite, despacio y sin esconder que es un navegador automático. Si la web pide una
verificación, se detiene.
"""
import json
import re
import sys
import time

from .construir import hoy_cuba
from .recolectar import DATA, armar, validar

BASE = "https://www.supermarket23.com"
CLAVE = "supermarket23"
CATEGORIAS = [1072, 1157, 1155, 1263, 1158, 1159, 1077, 1164, 1162, 1271]

# Por cada enlace a un producto sube hasta la tarjeta: lo más grande que contiene ese producto y ningún otro.
JS = r"""() => {
  const id = a => (a.getAttribute('href') || '').match(/\/producto\/(\d+)/)?.[1];
  const todos = [...document.querySelectorAll('a[href*="/producto/"]')].filter(id), salida = {};
  for (const a of todos) {
    let t = a;
    while (t.parentElement && t.parentElement !== document.body &&
           [...t.parentElement.querySelectorAll('a[href*="/producto/"]')].every(x => !id(x) || id(x) === id(a))) t = t.parentElement;
    const textos = [];
    const w = document.createTreeWalker(t, NodeFilter.SHOW_ELEMENT);
    for (let e = t; e; e = w.nextNode()) {
      if (e.children.length && ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
      const s = (e.innerText || '').trim().replace(/\s+/g, ' ');
      if (!s || s.length > 200) continue;
      let tachado = false;
      for (let p = e; p && t.contains(p); p = p.parentElement) tachado ||= getComputedStyle(p).textDecorationLine.includes('line-through');
      textos.push([s, tachado]);
    }
    salida[id(a)] = { id: id(a), textos, entero: (t.innerText || '').replace(/\s+/g, ' ').trim(), alt: t.querySelector('img[alt]')?.alt || '', titulo: t.querySelector('h1,h2,h3,h4,h5,[class*="name"],[class*="title"]')?.innerText || '' };
  }
  return Object.values(salida);
}"""

# Un número solo no es un precio ("31" era otra cosa): tiene que llevar $ o USD, dos decimales, y no ser "por libra".
PRECIO = re.compile(r"(?:US\s?\$|USD|\$)\s*(\d{1,4}(?:[.,]\d{3})*[.,]\d{2})(?!\d)(?!\s*(?:/|x\s|por\s)\s*(?:lb|kg|libra|u))"
                    r"|(\d{1,4}[.,]\d{2})\s*(?:USD|US\$|\$)(?!\s*(?:/|x\s|por\s)\s*(?:lb|kg|libra|u))", re.I)


def numero(t):
    entero, _, dec = re.sub(r"[.,](?=\d{3})", "", t).replace(",", ".").partition(".")
    return float(f"{entero}.{dec or 0}")


def leer_tarjeta(c):
    """(nombre, precio) de una tarjeta, o None si no está claro."""
    buscar = lambda textos: [numero(a or b) for s in textos for a, b in PRECIO.findall(s)]
    tachados = {x for x in buscar(s for s, t in c["textos"] if t)}
    precios = [x for x in (buscar(s for s, t in c["textos"] if not t) or buscar([c["entero"]])) if x > 0]
    precios = [x for x in precios if x not in tachados] or ([] if tachados else precios)
    nombre = " ".join((c["titulo"] or c["alt"]).split())
    if PRECIO.search(nombre) or len(nombre) < 4:
        nombre = " ".join(c["alt"].split())
    if len(nombre) < 4 or not precios:
        return None
    return nombre, min(precios)


def extraer(tarjetas):
    salida = {}
    for c in tarjetas:
        x = leer_tarjeta(c)
        if x:
            salida[c["id"]] = armar(CLAVE, c["id"], x[0], f"{BASE}/es/producto/{c['id']}", x[1], ["La Habana"])
    return salida


def abrir(p):
    for canal in ("msedge", "chrome", None):  # usa el Edge o el Chrome que ya tienes
        try:
            return p.chromium.launch(headless=False, channel=canal)
        except Exception:
            continue
    sys.exit("No encontré Edge ni Chrome. Ejecuta: python -m playwright install chromium")


def recorrer(pagina, url):
    pagina.goto(url, wait_until="domcontentloaded", timeout=90_000)
    try:
        pagina.wait_for_selector('a[href*="/producto/"]', timeout=40_000)
    except Exception:
        return {}
    tarjetas, quietas = {}, 0
    for _ in range(40):
        antes = len(tarjetas)
        tarjetas |= {c["id"]: c for c in pagina.evaluate(JS)}
        quietas = quietas + 1 if len(tarjetas) == antes else 0
        if quietas == 3:
            break
        pagina.mouse.wheel(0, 1400)
        time.sleep(1.5)
    return tarjetas


def principal():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Falta Playwright. Ejecuta: python -m pip install playwright")
    tarjetas = {}
    with sync_playwright() as p:
        navegador = abrir(p)
        pagina = navegador.new_page(locale="es-ES")
        for c in CATEGORIAS:
            try:
                nuevas = recorrer(pagina, f"{BASE}/es/categoria/{c}")
            except Exception as e:
                print(f"Categoría {c}: {str(e).splitlines()[0]}")
                continue
            print(f"Categoría {c}: {len(nuevas)} tarjetas")
            if not nuevas and not tarjetas:
                guardar_muestra(pagina, [])
                sys.exit("No vi productos. Si en la ventana salió una verificación, la web no acepta robots y ahí paramos.")
            tarjetas |= nuevas
            time.sleep(4)
        productos = list(extraer(tarjetas.values()).values())
        guardar_muestra(pagina, list(tarjetas.values())[:30])
        navegador.close()
    validar(productos, [])
    (DATA / f"{CLAVE}.json").write_text(json.dumps({"fecha": hoy_cuba(), "productos": productos}, ensure_ascii=False, indent=0) + "\n", "utf-8")
    print(f"Guardados {len(productos)} productos de {len(tarjetas)} tarjetas. Compara estos con la web:")
    for x in productos[:8]:
        print(f"  ${x['eur']:.2f}  {x['nombre']}")


def guardar_muestra(pagina, tarjetas):
    """Para poder corregir la lectura si la web cambia. Va a privado/, que no se sube."""
    d = DATA.parent / "privado"
    d.mkdir(exist_ok=True)
    (d / "supermarket23-muestra.json").write_text(json.dumps(tarjetas, ensure_ascii=False, indent=1), "utf-8")
    pagina.screenshot(path=d / "supermarket23.png")


if __name__ == "__main__":
    principal()
