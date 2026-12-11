"""Ofertas de Facebook, WhatsApp y Telegram: tú traes el texto, revisas y guardas.

WhatsApp: en el grupo, Más > Exportar chat > Sin archivos, y abres aquí ese .txt. Lee los últimos 7 días.
Facebook: en el grupo, Ctrl + A y Ctrl + C, y lo pegas aquí. Salen todas las ofertas que se veían.

Uso: python -m cubacomida.grupos     (abre http://localhost:8001, solo en tu PC)

No entra a Facebook ni a WhatsApp: sus normas no dejan que un programa los lea. Guarda en
data/grupos.json, que es público. Por eso el teléfono solo se guarda si el vendedor dio permiso,
y el texto que pegas no se guarda. Cada oferta vence a los 7 días.
"""
import json
import re
import unicodedata
import webbrowser
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .categorias import PUBLICAS, categoria_de
from .normalizar import TIPOS, cantidad_de, plano, tipo_de
from .recolectar import DATA
from .tiendas import PROVINCIAS, TIENDAS

RUTA, PUERTO, DIAS = DATA / "grupos.json", 8001, 7
DONDE = ("Facebook", "WhatsApp", "Telegram", "Otro")
# Dónde está el vendedor, para el filtro de La Habana. Vacío: no lo dice o lleva a toda La Habana.
MUNICIPIOS = ("Arroyo Naranjo", "Boyeros", "Centro Habana", "Cerro", "Cotorro", "Diez de Octubre", "Guanabacoa", "La Habana del Este",
              "La Habana Vieja", "La Lisa", "Marianao", "Playa", "Plaza de la Revolución", "Regla", "San Miguel del Padrón")


def hoy_cuba():
    return datetime.now(timezone(timedelta(hours=-5))).date().isoformat()


def leer():
    return json.loads(RUTA.read_text("utf-8")) if RUTA.exists() else {"fuentes": {}, "ofertas": []}


def guardar(d):
    temporal = RUTA.with_suffix(".tmp")
    temporal.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", "utf-8")
    temporal.replace(RUTA)


def vigentes(d, hoy):
    limite = (date.fromisoformat(hoy) - timedelta(days=DIAS)).isoformat()
    return [o for o in d["ofertas"] if o["fecha"] >= limite and o["fuente"] in d["fuentes"]]


# --- Entender el texto ---
_UNIDAD = r"(?:kgs?|kilos?|grs?|gramos?|g|lbs?|libras?|ml|cl|litros?|lts?|l|u|uds?|unid\w*|huevos?|onzas?|oz|x|%|horas?|am|pm)\b|%"
_PRECIO = re.compile(r"(?<![\w.,])(\$|usd|cup)?\s*(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d{1,2})?)(?![\d])\s*(mil\b)?\s*(\$|cup\b|mn\b|cuc\b|pesos?\b|usd\b|dolares?\b|mlc\b|euros?\b|eur\b|€)?", re.I)
_MONEDA = {"cup": "CUP", "mn": "CUP", "pesos": "CUP", "peso": "CUP", "usd": "USD", "dolares": "USD", "dolar": "USD", "mlc": "MLC", "euros": "EUR", "euro": "EUR", "eur": "EUR", "€": "EUR"}


def numero(t):
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):
        return float(re.sub(r"[.,]", "", t))
    return float(t.replace(",", "."))


def ofertas_en(texto, moneda="CUP"):
    """Una oferta por renglón que tenga nombre y precio. `moneda` es la que vale cuando solo dice "$" o nada."""
    salida = []
    for linea in texto.splitlines():
        linea = "".join(" " if unicodedata.category(c) in ("So", "Sk", "Cf", "Mn", "Co") else c for c in unicodedata.normalize("NFC", linea))
        linea = re.sub(r"(?:\+?\s*53[\s-]?)?\b[5-7]\d{3}[\s-]?\d{4}\b|https?://\S+|[*_~]", " ", linea)  # ni teléfonos ni enlaces
        linea = re.sub(r"\s+", " ", linea).strip(" -•·.>→:")
        trozos = re.split(r"[,;]\s+(?=[^\W\d])", linea)  # "huevos a 4200, leche 1 kg 5500" son dos ofertas
        if len(trozos) > 1:
            varias = [ofertas_en(t, moneda) for t in trozos]
            if all(varias):
                salida += [o for v in varias for o in v]
                continue
        hallados = []
        for m in _PRECIO.finditer(linea):
            signo = plano(m[4] or m[1] or "")
            if not signo.strip("$") and re.match(r"\s*(?:" + _UNIDAD + ")", linea[m.end(2):], re.I):
                continue  # es un tamaño
            valor, mon = numero(m[2]) * (1000 if m[3] else 1), _MONEDA.get(signo, moneda)
            if mon != "MLC" and (signo or m[3] or valor >= 50):
                hallados.append((mon != "CUP", not signo, -m.start() if not signo else m.start(), m, valor, mon))
        if not hallados:
            continue
        *_, m, valor, mon = min(hallados, key=lambda x: x[:3])
        primero = min(x[3].start() for x in hallados if x[3].start() > 0) if any(x[3].start() > 0 for x in hallados) else m.end()
        nombre = linea[:primero] if primero <= m.start() else linea[m.end():]
        nombre = re.sub(r"\s+(?:a|en|por|solo|precio)$", "", nombre.strip(" -•·.,>→:=/(+"), flags=re.I).strip(" -•·.,>→:=/")
        if not re.search(r"[^\W\d]{3}", nombre):
            continue
        despues = plano(linea[m.end():])
        suelta = re.match(r"(?:una )?libras? de (.+)", nombre, re.I)
        if suelta or (re.match(r"(?:la |x |por |/ ?|c/)?(?:lb|libra)\b", despues) and not re.search(r"\d\s*(?:lb|libra|kg|g\b)", plano(nombre))):
            nombre = f"{(suelta[1] if suelta else nombre)} (1 lb)"
        if re.search(r"\bcarton(?:es)?\b.*\bhuevos?", plano(nombre)) and not re.search(r"\d", nombre):
            nombre += " (30 huevos)"
        salida.append({"nombre": nombre[:1].upper() + nombre[1:], "precio": valor, "moneda": mon})
    return salida


_MENSAJE = re.compile(r"^\u200e?\[?(\d{1,2})/(\d{1,2})/(\d{2,4}),? (\d{1,2}:\d{2}(?::\d{2})?(?:\s?[ap]\.?\s?m\.?)?)\]?(?: -)? (?:[^:\n]{1,60}: )?(.*)$", re.I)


def del_chat(texto, hoy):
    """Un chat exportado de WhatsApp: {fecha: texto} de los últimos días, sin el nombre de quien escribió.
    Si no es un chat, todo el texto es de hoy."""
    texto = texto.replace("\u202f", " ").replace("\xa0", " ")
    limite, fecha, dias = (date.fromisoformat(hoy) - timedelta(days=DIAS)).isoformat(), None, {}
    if not any(_MENSAJE.match(x) for x in texto.splitlines()):
        return {hoy: texto}
    for linea in texto.splitlines():
        m = _MENSAJE.match(linea)
        if m:
            try:
                fecha = date(int(m[3]) + (2000 if len(m[3]) == 2 else 0), int(m[2]), int(m[1])).isoformat()
            except ValueError:  # teléfono en inglés: mes/día
                fecha = None
            linea = m[5]
        if fecha and limite <= fecha <= hoy:
            dias[fecha] = dias.get(fecha, "") + linea + "\n"
    return dias


def revisar(texto, moneda, hoy):
    """Las ofertas del texto. Si una se repite, queda la más reciente; el mismo día, la más barata."""
    mejor = {}
    for fecha, t in sorted(del_chat(texto, hoy).items()):
        for o in ofertas_en(t, moneda):
            k = plano(o["nombre"])
            antes = mejor.get(k)
            if not antes or antes["fecha"] < fecha or (antes["moneda"] == o["moneda"] and o["precio"] < antes["precio"]):
                mejor[k] = {**o, "fecha": fecha, "nota": explicar(o["nombre"], o["precio"])}
    return sorted(mejor.values(), key=lambda o: ("No parece" in o["nota"], "Sin comparar" in o["nota"], plano(o["nombre"])))


def explicar(nombre, precio):
    """Cómo lo va a entender la app, para revisarlo antes de guardar."""
    g, k = categoria_de(nombre), tipo_de(nombre)
    if g not in PUBLICAS:
        return "No parece comida: no saldrá"
    c = k and cantidad_de(nombre, TIPOS[k][1])
    return f"{TIPOS[k][0]}: {precio / c:,.0f} por {({'lb': 'libra', 'l': 'litro', 'ud': 'huevo'}).get(TIPOS[k][1], TIPOS[k][1])}" if c else f"{PUBLICAS[g]}. Sin comparar: falta el tamaño o no hay con qué"


# --- Validar y guardar ---
def limpiar_fuente(f):
    nombre, donde = " ".join(str(f.get("nombre", "")).split())[:60], f.get("donde")
    enlace, envio = str(f.get("enlace", "")).strip(), " ".join(str(f.get("envio", "")).split())[:160]
    provincias = [p for p in PROVINCIAS if p in f.get("provincias", [])]
    telefono = re.sub(r"\D", "", str(f.get("telefono", ""))) if f.get("permiso") else ""
    if len(telefono) == 8:
        telefono = "53" + telefono
    if not nombre or donde not in DONDE or not provincias:
        raise ValueError("Faltan el nombre, dónde publica o la provincia.")
    if enlace and not re.match(r"https://[^\s\"'<>]+$", enlace):
        raise ValueError("El enlace tiene que empezar por https://")
    if telefono and not 10 <= len(telefono) <= 15:
        raise ValueError("Ese teléfono no parece completo.")
    if not enlace and not telefono:
        raise ValueError("Hace falta un enlace, o un teléfono con permiso del vendedor. Si no, la gente no tiene cómo contactarlo.")
    municipio = f.get("municipio") if f.get("municipio") in MUNICIPIOS and "La Habana" in provincias else ""
    return {"nombre": nombre, "donde": donde, "enlace": enlace, "provincias": provincias, "envio": envio, "telefono": telefono, "municipio": municipio}


def anadir(d, fuente, ofertas, enlace, hoy):
    """Guarda las ofertas revisadas. La misma oferta de la misma fuente se actualiza, no se repite."""
    if enlace and not re.match(r"https://[^\s\"'<>]+$", enlace):
        raise ValueError("El enlace tiene que empezar por https://")
    f = limpiar_fuente(fuente)
    clave = "g-" + re.sub(r"[^a-z0-9]+", "-", plano(f["nombre"])).strip("-")
    nuevas = {}
    for o in ofertas:
        nombre, precio = " ".join(str(o["nombre"]).split())[:120], float(o["precio"])
        if nombre and precio > 0 and o["moneda"] in ("CUP", "USD", "EUR"):
            nuevas[plano(nombre), o["moneda"]] = {"fuente": clave, "nombre": nombre, "precio": precio, "moneda": o["moneda"], "enlace": enlace,
                                   "fecha": o["fecha"] if re.fullmatch(r"\d{4}-\d\d-\d\d", str(o.get("fecha"))) and o["fecha"] <= hoy else hoy}
    if not nuevas:
        raise ValueError("No hay ninguna oferta marcada.")
    d["fuentes"][clave] = f
    d["ofertas"] = [o for o in vigentes(d, hoy) if not (o["fuente"] == clave and (plano(o["nombre"]), o["moneda"]) in nuevas)] + list(nuevas.values())
    return len(nuevas)


def sumar(estado, tasas, hoy, d=None):
    """Mete las ofertas vigentes en el catálogo, cada fuente como una tienda. "monedas" dice qué ofertas no se cobran en CUP."""
    for clave in [k for k in TIENDAS if k.startswith("g-")]:
        del TIENDAS[clave]
    d = d or leer()
    a_cup = {"CUP": 1, "EUR": tasas["cup_por_eur"], "USD": tasas["cup_por_eur"] / tasas["usd_por_eur"]}
    for o in vigentes(d, hoy):
        f, clave = d["fuentes"][o["fuente"]], o["fuente"]
        TIENDAS.setdefault(clave, {"nombre": f"{f['nombre']} ({f['donde']})" if f["donde"] != "Otro" else f["nombre"], "base": "", "web": f["enlace"], "moneda": "CUP", "monedas": {}, "a_eur": 1 / tasas["cup_por_eur"],
                                   "envio": f["envio"], "municipio": f.get("municipio", ""), "contacto": {"whatsapp": [f["telefono"]] if f["telefono"] else [], "telefono": f["telefono"]}})
        t = estado["tiendas"].setdefault(clave, {"fecha": "", "productos": []})
        t["fecha"] = max(t["fecha"], o["fecha"])
        id_ = re.sub(r"[^a-z0-9]+", "-", plano(o["nombre"])).strip("-")
        if o["moneda"] != "CUP":
            id_ += "-" + o["moneda"].lower()
            TIENDAS[clave]["monedas"][id_] = o["moneda"]
        t["productos"].append({"tienda": clave, "id": id_, "nombre": o["nombre"],
                               "url": o["enlace"] or f["enlace"], "eur": o["precio"] * a_cup[o["moneda"]], "provincias": f["provincias"]})


# --- La página ---
HTML = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Ofertas de grupos</title>
<style>body{font:16px/1.5 system-ui;max-width:980px;margin:24px auto;padding:0 16px;color:#10261f}h1,h2{line-height:1.1}label{display:block;margin:12px 0 4px;font-weight:600}
input:not([type=checkbox]),select,textarea{font:inherit;padding:8px;border:1px solid #7d948b;border-radius:8px;width:100%;box-sizing:border-box}textarea{height:200px}.dos{display:grid;grid-template-columns:1fr 1fr;gap:0 18px}
button{font:inherit;font-weight:600;padding:10px 18px;border:0;border-radius:22px;background:#0c5a43;color:#fff;margin:14px 0;cursor:pointer}td{padding:4px}td:nth-child(2){width:38%}td:last-child{font-size:14px;color:#50655d}table{width:100%}
#aviso{position:sticky;top:0;background:#ffc933;padding:10px 14px;border-radius:8px}#aviso:empty{display:none}.linea{display:flex;gap:8px;align-items:center;font-weight:400}small{color:#50655d}.borrar{background:none;color:#a82318;margin:0;padding:4px}</style>
<h1>Ofertas de Facebook, WhatsApp y Telegram</h1><p id="aviso" role="status"></p>
<h2>1. ¿De quién es?</h2><label>Vendedor o grupo guardado<select id="ya"></select></label>
<div class="dos"><label>Nombre<input id="nombre"></label><label>Dónde publica<select id="donde"></select></label>
<label>Enlace del grupo o la página<input id="enlace" placeholder="https://www.facebook.com/groups/..."></label><label>Provincia<select id="prov"></select></label>
<label>Entrega o recogida<input id="envio" placeholder="Recogida en Centro Habana"></label><label>Municipio (La Habana)<select id="muni"></select></label><label>Teléfono para publicar<input id="telefono" inputmode="tel"></label></div>
<label class="linea"><input type="checkbox" id="permiso"> El vendedor me dio permiso para publicar su teléfono (sin esto no se guarda)</label>
<h2>2. Trae las ofertas</h2><p>WhatsApp: en el grupo, Más, Exportar chat, Sin archivos. Abre aquí ese archivo: <input type="file" id="chat" accept=".txt"></p><p>Facebook: en el grupo baja un poco, pulsa Ctrl + A, Ctrl + C, y pégalo aquí.</p><textarea id="texto" placeholder="Arroz 1 kg 650 cup&#10;Aceite 1 L 1100&#10;Paquete de pollo 10 lb 4500"></textarea>
<div class="dos"><label>Enlace de esta publicación (opcional)<input id="pub"></label><label>Si solo dice $ o nada, es<select id="moneda"><option>CUP<option>USD<option>EUR</select></label></div>
<button id="revisar">Revisar</button><div id="tabla"></div><h2>Publicadas ahora</h2><div id="lista"></div>
<script>
const $=i=>document.getElementById(i),e=(t,p={},...h)=>{const x=Object.assign(document.createElement(t),p);x.append(...h);return x};let F={};
const pedir=async(r,d)=>{const x=await fetch(r,{method:d?'POST':'GET',headers:{'x-cubacomida':'1'},body:d&&JSON.stringify(d)}),j=await x.json();if(!x.ok)throw Error(j.error);return j};
const hacer=f=>async()=>{$('aviso').textContent='';try{await f()}catch(x){$('aviso').textContent=x.message;scrollTo(0,0)}};
const ver=async()=>{const d=await pedir('/datos');F=d.fuentes;const v=$('ya').value;$('ya').replaceChildren(e('option',{value:''},'Nuevo'),...Object.entries(F).map(([k,f])=>e('option',{value:k},f.nombre)));$('ya').value=F[v]?v:'';
if(!$('prov').options.length){$('prov').append(...d.provincias.map(p=>e('option',{selected:p==='La Habana'},p)));$('donde').append(...d.donde.map(p=>e('option',{},p)));$('muni').append(e('option',{value:''},'No lo dice o lleva a toda La Habana'),...d.municipios.map(p=>e('option',{},p)))}
$('lista').replaceChildren(...(d.ofertas.length?d.ofertas.map(o=>e('div',{className:'linea'},`${F[o.fuente].nombre}: ${o.nombre}, ${o.precio} ${o.moneda} (${o.fecha})`,e('button',{className:'borrar',onclick:hacer(async()=>{await pedir('/borrar',o);await ver()})},'Quitar'))):['Todavía no hay ninguna.']))};
$('ya').onchange=()=>{const f=F[$('ya').value]||{nombre:'',donde:'Facebook',enlace:'',provincias:['La Habana'],envio:'',telefono:''};for(const k of['nombre','donde','enlace','envio','telefono'])$(k).value=f[k];$('muni').value=f.municipio||'';$('prov').value=f.provincias[0];$('permiso').checked=!!f.telefono};
$('revisar').onclick=hacer(async()=>{const o=await pedir('/revisar',{texto:$('chat').files[0]?await $('chat').files[0].text():$('texto').value,moneda:$('moneda').value});if(!o.length)throw Error('No encontré precios en ese texto.');
const filas=o.map(x=>{const a=e('input',{type:'checkbox',checked:!/^No parece|Sin comparar/.test(x.nota)}),n=e('input',{value:x.nombre}),p=e('input',{type:'number',step:'any',value:x.precio}),m=e('select',{},...['CUP','USD','EUR'].map(y=>e('option',{selected:y===x.moneda},y))),t=e('td',{},x.nota);
n.onchange=p.onchange=async()=>{t.textContent=(await pedir('/explicar',{nombre:n.value,precio:+p.value})).nota};return{fecha:x.fecha,a,n,p,m,tr:e('tr',{},...[a,n,p,m].map(y=>e('td',{},y)),t)}});
$('tabla').replaceChildren(e('h2',{},`3. Revisa y guarda (${o.length})`),e('table',{},...filas.map(f=>f.tr)),e('button',{onclick:hacer(async()=>{const r=await pedir('/guardar',{fuente:{nombre:$('nombre').value,donde:$('donde').value,enlace:$('enlace').value,provincias:[$('prov').value],envio:$('envio').value,municipio:$('muni').value,telefono:$('telefono').value,permiso:$('permiso').checked},enlace:$('pub').value.trim(),
ofertas:filas.filter(f=>f.a.checked).map(f=>({fecha:f.fecha,nombre:f.n.value,precio:+f.p.value,moneda:f.m.value}))});$('tabla').replaceChildren();$('texto').value=$('chat').value='';await ver();$('aviso').textContent=`Guardadas ${r.n} ofertas.`;scrollTo(0,0)})},'Guardar las marcadas'))});
hacer(ver)();
</script></html>"""


class Pagina(BaseHTTPRequestHandler):
    def responder(self, datos, estado=200, tipo="application/json"):
        cuerpo = (datos if isinstance(datos, str) else json.dumps(datos, ensure_ascii=False)).encode()
        self.send_response(estado)
        self.send_header("Content-Type", tipo + "; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def propia(self):
        """Otra web abierta en tu navegador no puede usar esta página."""
        return self.headers.get("Host") in (f"localhost:{self.server.server_port}", f"127.0.0.1:{self.server.server_port}")

    def do_GET(self):
        if not self.propia():
            return self.responder({"error": "no"}, 403)
        if self.path == "/datos":
            d = leer()
            return self.responder({"fuentes": d["fuentes"], "ofertas": vigentes(d, hoy_cuba()), "provincias": PROVINCIAS, "donde": DONDE, "municipios": MUNICIPIOS})
        self.responder(HTML, tipo="text/html") if self.path == "/" else self.responder({"error": "no existe"}, 404)

    def do_POST(self):
        if not self.propia() or self.headers.get("x-cubacomida") != "1":
            return self.responder({"error": "no"}, 403)
        try:
            x = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 30_000_000)))
            d = leer()
            if self.path == "/revisar":
                return self.responder(revisar(x["texto"], x["moneda"], hoy_cuba()))
            if self.path == "/explicar":
                return self.responder({"nota": explicar(x["nombre"], x["precio"])})
            if self.path == "/guardar":
                n = anadir(d, x["fuente"], x["ofertas"], x["enlace"], hoy_cuba())
            elif self.path == "/borrar":
                d["ofertas"], n = [o for o in d["ofertas"] if o != x], 1
            else:
                return self.responder({"error": "no existe"}, 404)
            guardar(d)
            self.responder({"n": n})
        except (ValueError, KeyError, TypeError) as e:
            self.responder({"error": str(e) or "Datos incompletos."}, 400)

    def log_message(self, *a):
        pass


def principal():
    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Pagina)
    print(f"Abre http://localhost:{PUERTO}  (Ctrl + C para cerrar)")
    webbrowser.open(f"http://localhost:{PUERTO}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    principal()
