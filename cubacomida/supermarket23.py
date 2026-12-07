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

# Busca cómo pasar de página: "ver más", "siguiente" o el número que sigue. Marca el botón para pulsarlo.
JS_SIGUIENTE = r"""n => {
  document.querySelectorAll('[data-cc]').forEach(e => e.removeAttribute('data-cc'));
  const texto = e => (e.innerText || '').trim().toLowerCase();
  const sirve = e => e.getClientRects().length && !e.disabled && e.getAttribute('aria-disabled') !== 'true' &&
    !e.closest('[disabled],.disabled,[class*="carousel"],[class*="swiper"],[class*="slick"],[class*="owl-"],[class*="slider"]') &&
    !/\/producto\//.test(e.closest('a')?.getAttribute('href') || '');
  const botones = [...document.querySelectorAll('a,button,li,[role="button"],span')].filter(sirve);
  const numero = e => texto(e) === String(n) && [e, e.parentElement, e.parentElement?.parentElement].some(
    p => p && new RegExp('(^|\\s)' + (n - 1) + '\\s+' + n + '(\\s|$)').test(texto(p)) && texto(p).length < 80);
  const elegido = botones.find(e => /^(ver|cargar|mostrar) m[aá]s( productos| resultados)?$/.test(texto(e)))
    || botones.find(e => e.rel === 'next' || /^(siguiente|next|p[aá]gina siguiente|next page|go to next page)$/.test((e.getAttribute('aria-label') || '').trim().toLowerCase()))
    || botones.find(e => /^(siguiente|next|›|»|>|chevron_right|navigate_next|keyboard_arrow_right)$/.test(texto(e)))
    || botones.filter(numero).pop();
  if (!elegido) return false;
  elegido.setAttribute('data-cc', '1');
  return true;
}"""

# Para corregir la lectura: los botones y las categorías que enseña la página.
JS_PISTAS = r"""() => ({
  url: location.href,
  categorias: [...new Set([...document.querySelectorAll('a[href*="/categoria/"]')].map(a => a.getAttribute('href') + ' ' + (a.innerText || '').trim()))],
  botones: [...document.querySelectorAll('button,[role="button"],[class*="pag"],select')].map(e => e.outerHTML.slice(0, 300)).slice(-60),
})"""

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
    nombre = re.sub(r"\)\s+[^a-záéíóúñü()]+$", ")", nombre)  # la marca repetida al final, en mayúsculas
    if re.search(r"\bagotado|no disponible|sin existencia", c["entero"], re.I):
        return None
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


def abrir_categoria(pagina, url):
    """Abre la categoría; si la web corta la carga, lo intenta dos veces más."""
    for intento in range(3):
        try:
            pagina.goto(url, wait_until="domcontentloaded", timeout=90_000)
            break
        except Exception:
            if intento == 2:
                raise
            time.sleep(5)
    try:
        pagina.wait_for_selector('a[href*="/producto/"]', timeout=40_000)
        return True
    except Exception:
        return False


def bajar(pagina, tarjetas, quietas_max=3, pausa=1.5):
    """Baja por la página guardando tarjetas hasta que dejan de salir nuevas."""
    quietas = 0
    for _ in range(150):
        antes = len(tarjetas)
        tarjetas |= {c["id"]: c for c in pagina.evaluate(JS)}
        quietas = quietas + 1 if len(tarjetas) == antes else 0
        if quietas == quietas_max:
            return
        pagina.evaluate("""() => [...document.querySelectorAll('a[href*="/producto/"]')].pop()?.scrollIntoView({block: 'end'})""")
        pagina.mouse.move(500, 400)
        pagina.mouse.wheel(0, 1400)
        time.sleep(pausa)


def recorrer(pagina, pausa=1.5, maximo=60):
    """Todas las páginas de la categoría abierta: (tarjetas, páginas)."""
    tarjetas, n = {}, 1
    bajar(pagina, tarjetas, pausa=pausa)
    while n < maximo and pagina.evaluate(JS_SIGUIENTE, n + 1):
        antes = len(tarjetas)
        try:
            pagina.locator('[data-cc="1"]').first.click(timeout=10_000)
        except Exception:
            break
        time.sleep(pausa * 2)
        bajar(pagina, tarjetas, 4, pausa)
        if len(tarjetas) == antes:
            break
        n += 1
    return tarjetas, n


def principal():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Falta Playwright. Ejecuta: python -m pip install playwright")
    tarjetas, preguntado = {}, False
    with sync_playwright() as p:
        navegador = abrir(p)
        pagina = navegador.new_page(locale="es-ES")
        for c in CATEGORIAS:
            try:
                hay = abrir_categoria(pagina, f"{BASE}/es/categoria/{c}")
                if hay and not preguntado:
                    preguntado = True
                    input("En la ventana que se abrió, elige La Habana como lugar de entrega. Después pulsa Enter aquí... ")
                    hay = abrir_categoria(pagina, f"{BASE}/es/categoria/{c}")
                nuevas, paginas = recorrer(pagina) if hay else ({}, 0)
            except Exception as e:
                print(f"Categoría {c}: {str(e).splitlines()[0]}")
                continue
            print(f"Categoría {c}: {len(nuevas)} productos en {paginas} páginas", flush=True)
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
    (d / "supermarket23-pistas.json").write_text(json.dumps(pagina.evaluate(JS_PISTAS), ensure_ascii=False, indent=1), "utf-8")
    pagina.screenshot(path=d / "supermarket23.png", full_page=True)


if __name__ == "__main__":
    principal()
