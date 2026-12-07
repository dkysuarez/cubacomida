"""Lee Supermarket23 y Mercazón desde tu PC, abriendo sus páginas públicas en un navegador.

Uso: python -m cubacomida.supermarket23            (Supermarket23)
     python -m cubacomida.supermarket23 mercazon   (Mercazón)
Guarda data/<tienda>.json. Al subirlo con git, entra en la app y en el histórico.

Su web se arma con JavaScript, por eso no va con las demás tiendas. Solo abre páginas que su
robots.txt permite, despacio y sin esconder que es un navegador automático. Si la web pide una
verificación, se detiene. Si se va la conexión, espera; y si se cierra, al volver a ejecutarlo sigue por donde iba.
"""
import json
import re
import socket
import sys
import time

from .construir import hoy_cuba
from .normalizar import plano
from .recolectar import DATA, armar, validar
from .tiendas import FUERA, TIENDAS

BASE = "https://www.supermarket23.com"
CLAVE = "supermarket23"
PRIVADO = DATA.parent / "privado"
AVANCE = PRIVADO / "supermarket23-avance.json"
RUTA = "producto"  # así son los enlaces a un producto: /es/producto/123
LUGAR = "La Habana"
# Carnes, embutidos, pescado; aceites, condimentos, conservas, dulces y panes, lácteos y huevos, granos y pastas,
# instantáneos, viandas y frutas; bebidas; aseo (dental, femenina, bebés, general, jabón, cabello, desodorante), limpieza; combos.
CATEGORIAS = [1072, 1158, 1159, 1163, 1164, 1162, 1165, 1168, 1161, 1389, 1167, 1078,
              1176, 1639, 1520, 1177, 1179, 1173, 1178, 1196, 1287, 1203, 1204]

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


def usar_mercazon():
    """Cambia de tienda. Mercazón tiene un solo precio para toda Cuba, y no usa categorías numeradas."""
    global BASE, CLAVE, AVANCE, RUTA, LUGAR, CATEGORIAS, JS, JS_SIGUIENTE
    BASE, CLAVE, RUTA, LUGAR, CATEGORIAS = "https://mercazon.com", "mercazon", "product", None, ["product"]
    AVANCE = PRIVADO / "mercazon-avance.json"
    JS, JS_SIGUIENTE = (x.replace("/producto", "/product") for x in (JS, JS_SIGUIENTE))


def direccion(c):
    return f"{BASE}/es/categoria/{c}" if isinstance(c, int) else f"{BASE}/es/{c}"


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
        if x and not re.search(FUERA, plano(x[0])):
            salida[c["id"]] = armar(CLAVE, c["id"], x[0], f"{BASE}/es/{RUTA}/{c['id']}", x[1], TIENDAS[CLAVE]["provincias"])
    return salida


def abrir(p):
    """Abre tu Edge o tu Chrome con un perfil aparte, que recuerda la provincia. Sin fotos, para gastar menos datos."""
    for canal in ("msedge", "chrome", None):
        try:
            return p.chromium.launch_persistent_context(str(PRIVADO / f"navegador-{canal or 'chromium'}"), headless=False, channel=canal,
                                                        locale="es-ES", args=["--blink-settings=imagesEnabled=false"])
        except Exception:
            continue
    sys.exit("No encontré Edge ni Chrome. Ejecuta: python -m playwright install chromium")


class Corte(Exception):
    """Se fue la conexión a mitad de una categoría."""


def hay_conexion():
    try:
        socket.create_connection((BASE.split("/")[2], 443), timeout=10).close()
        return True
    except OSError:
        return False


def esperar_conexion():
    if not hay_conexion():
        print("Se fue la conexión. Espero a que vuelva; no cierres nada...", flush=True)
        while not hay_conexion():
            time.sleep(10)
        print("Volvió. Sigo.", flush=True)


def cargar_avance():
    """Lo leído en las últimas 20 horas, para no empezar de cero."""
    vacio = {"inicio": time.time(), "hechas": [], "productos": {}, "vistos": []}
    if AVANCE.exists():
        a = json.loads(AVANCE.read_text("utf-8"))
        return a if time.time() - a["inicio"] < 20 * 3600 else vacio
    return vacio


def guardar_avance(avance, tarjetas):
    avance["productos"] |= extraer(tarjetas.values())
    avance["vistos"] = sorted(set(avance["vistos"]) | set(tarjetas))
    PRIVADO.mkdir(exist_ok=True)
    nuevo = AVANCE.with_suffix(".tmp")
    nuevo.write_text(json.dumps(avance, ensure_ascii=False), "utf-8")
    nuevo.replace(AVANCE)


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
        pagina.wait_for_selector(f'a[href*="/{RUTA}/"]', timeout=40_000)
        return True
    except Exception:
        return False


def bajar(pagina, tarjetas, avance, quietas_max=3, pausa=1.5):
    """Baja por la página guardando tarjetas hasta que dejan de salir nuevas."""
    quietas = 0
    for _ in range(1500):
        antes = len(tarjetas)
        tarjetas |= {c["id"]: c for c in pagina.evaluate(JS)}
        quietas = quietas + 1 if len(tarjetas) == antes else 0
        if not quietas:
            guardar_avance(avance, tarjetas)
        if quietas == quietas_max:
            return
        pagina.evaluate("""r => [...document.querySelectorAll(`a[href*="/${r}/"]`)].pop()?.scrollIntoView({block: 'end'})""", RUTA)
        pagina.mouse.move(500, 400)
        pagina.mouse.wheel(0, 1400)
        time.sleep(pausa)


def recorrer(pagina, avance, pausa=1.5, maximo=400, espera=30):
    """Todas las páginas de la categoría abierta: (tarjetas, páginas). Guarda el avance en cada una."""
    tarjetas, n = {}, 1
    bajar(pagina, tarjetas, avance, pausa=pausa)
    while n < maximo:
        if not pagina.evaluate(JS_SIGUIENTE, n + 1):
            antes = len(tarjetas)
            bajar(pagina, tarjetas, avance, 12, pausa)  # con internet lento, lo que falta puede tardar en salir
            if len(tarjetas) == antes:
                break
            continue
        try:
            pagina.locator('[data-cc="1"]').first.click(timeout=10_000)
        except Exception:
            if not hay_conexion():
                raise Corte
            break
        nuevas, limite = {}, time.time() + espera
        while not nuevas and time.time() < limite:
            time.sleep(pausa)
            nuevas = {c["id"]: c for c in pagina.evaluate(JS) if c["id"] not in tarjetas}
        if not nuevas:
            break
        n += 1
        if set(nuevas) <= set(avance["vistos"]):  # ya leída antes del corte: sigue de largo
            tarjetas |= nuevas
            continue
        bajar(pagina, tarjetas, avance, pausa=pausa)
        print(f"  página {n}: {len(tarjetas)} productos", flush=True)
    if not hay_conexion():
        raise Corte
    return tarjetas, n


def leer_categoria(pagina, c, avance):
    """Lee una categoría; si se corta la conexión, espera y la retoma."""
    cortes = []
    pagina.on("requestfailed", lambda r: cortes.append(1) if re.search("INTERNET_DISCONNECTED|NETWORK_CHANGED", r.failure or "") else None)
    for _ in range(5):
        esperar_conexion()
        cortes.clear()
        try:
            if not abrir_categoria(pagina, direccion(c)):
                if hay_conexion():
                    return {}, 0
                continue
            leidas = recorrer(pagina, avance)
            if not cortes:
                return leidas
        except Corte:
            pass
        except Exception as e:
            if pagina.is_closed():
                sys.exit("Se cerró la ventana. Lo leído está guardado: ejecuta el mismo comando y sigue por donde iba.")
            print(f"Categoría {c}: {str(e).splitlines()[0]}", flush=True)
            time.sleep(5)
    return {}, 0


def principal():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Falta Playwright. Ejecuta: python -m pip install playwright")
    if "mercazon" in sys.argv:
        usar_mercazon()
    avance, fallidas = cargar_avance(), []
    if avance["productos"]:
        print(f"Sigo por donde iba: {len(avance['productos'])} productos ya leídos.")
    with sync_playwright() as p:
        contexto = abrir(p)
        pagina = contexto.pages[0] if contexto.pages else contexto.new_page()
        esperar_conexion()
        try:
            abrir_categoria(pagina, direccion(CATEGORIAS[0]))
        except Exception:
            print("La página tarda en abrir. Recárgala en la ventana.")
        input((f"En la ventana que se abrió, pon {LUGAR} como lugar de entrega (si ya sale, déjala)." if LUGAR else "Espera a que la ventana enseñe productos.")
              + " Después pulsa Enter aquí... ")
        for c in CATEGORIAS:
            if c in avance["hechas"]:
                continue
            print(f"Categoría {c}...", flush=True)
            leidas, paginas = leer_categoria(pagina, c, avance)
            print(f"Categoría {c}: {len(leidas)} productos en {paginas} páginas", flush=True)
            if leidas:
                avance["hechas"].append(c)
                guardar_avance(avance, leidas)
            else:
                fallidas.append(c)
                if not avance["productos"]:
                    guardar_muestra(pagina, [])
                    sys.exit("No vi productos. Si en la ventana salió una verificación, la web no acepta robots y ahí paramos.")
            time.sleep(4)
        guardar_muestra(pagina, list(leidas.values())[:30] if "leidas" in locals() else [])
        contexto.close()
    productos = list(avance["productos"].values())
    validar(productos, [])
    (DATA / f"{CLAVE}.json").write_text(json.dumps({"fecha": hoy_cuba(), "productos": productos}, ensure_ascii=False, indent=0) + "\n", "utf-8")
    print(f"Terminado: {len(productos)} productos guardados en data/{CLAVE}.json.")
    if not fallidas:
        AVANCE.unlink(missing_ok=True)  # la próxima vez empieza de cero, con precios nuevos
    else:
        print(f"Faltaron las categorías {fallidas}. Ejecuta el mismo comando y lee solo esas.")


def guardar_muestra(pagina, tarjetas):
    """Para poder corregir la lectura si la web cambia. Va a privado/, que no se sube."""
    d = PRIVADO
    d.mkdir(exist_ok=True)
    (d / f"{CLAVE}-muestra.json").write_text(json.dumps(tarjetas, ensure_ascii=False, indent=1), "utf-8")
    (d / f"{CLAVE}-pistas.json").write_text(json.dumps(pagina.evaluate(JS_PISTAS), ensure_ascii=False, indent=1), "utf-8")
    pagina.screenshot(path=d / f"{CLAVE}.png", full_page=True)


if __name__ == "__main__":
    principal()
