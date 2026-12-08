"""Convierte el nombre de un producto en algo comparable: qué es y cuánto trae."""
import re
import unicodedata

LB_POR_KG = 2.20462

# clave: (nombre visible, unidad, cantidad inicial en la jaba, incluye, excluye)
# Cister, Diamir y Vima (y el formato de 2,5 kg) venden los frijoles ya cocidos, en lata, aunque el nombre no lo diga.
TIPOS = {
    "arroz": ("Arroz", "lb", 10, r"^(saco de |bolsa de )?arroz\b", r"leche|harina|pollo|marisco|vinagre|precocin|^arroz con|inflado|instant"),
    "frijol": ("Frijoles", "lb", 4, r"^(saco de |bolsa de )?(frijol|judias? negra|alubia)", r"\blatas?\b|enlatad|cocid|condimentad|frasco|salmuera|chorizo|conserva|potaje|cister|diamir|vima|2[.,]5 kg|riojana|con cerdo|refrit|jardinera|molid|en polvo|\ba la "),
    "azucar": ("Azúcar", "lb", 4, r"^azucar\b", r"glas|vainilla|sobre|cacao|bebida|minidosis|mini dosis|coco"),
    "aceite": ("Aceite", "l", 1, r"^(botella de )?aceite\b", r"oliva|motor|coco|corporal|bebe|baby|multiusos|esencial|atun"),
    "huevo": ("Huevos", "ud", 30, r"^(carton de |caja de )?huevos?\b", r"chocolate|polvo|sorpresa|codorniz|pascua"),
    "pollo": ("Muslos y cuartos de pollo", "lb", 10, r"\b(muslos?|contramuslos?|cuartos?( traseros?)?) (de )?pollo", r"empanad|asad|fiambre|deshuesad|ahumad|carbon|condimentad|sazonad"),
    "pechuga": ("Pechuga de pollo", "lb", 4, r"^(filetes? de )?pechugas? (de )?pollo", r"empanad|ahumad|lonchead|fiambre|condimentad|sazonad|\blatas?\b|en agua"),
    "picadillo_mdm": ("Picadillo MDM", "lb", 2, r"^(bandeja de )?picadillo\b.*\bmdm\b", r"$^"),
    "picadillo_res": ("Picadillo de res", "lb", 2, r"^picadillo\b.*\bres\b|^carne (molida de res|de res (magra )?molida)", r"soya|vegetal|\blatas?\b|enlatad|cerdo|pollo"),
    "picadillo": ("Picadillo mixto, de cerdo o de pollo", "lb", 2, r"^(bandeja de )?picadillo\b|^carne de cerdo molida", r"soya|vegetal|\blatas?\b|enlatad|\bres 100|paleta de res"),
    "cerdo": ("Carne de cerdo", "lb", 5, r"\b(carne|filetes?|masas?|lomo|solomillo|boliche|pierna|paleta|chuletas?|bistec|bistet|fajitas|troceado)\b.*\bcerdo|\bcerdo (limpio|troceado)", r"ahumad|embutid|conserva|\blatas?\b|enlatad|picadillo|molida|su jugo|hamburgues|adobad|jamon|adobo|especias|mezcla|deshebrad|barbecue|bbq|spam|fiambre|condimentad|sazonad|en salsa|carbon|hueso de|grasa|^costilla"),
    "costilla": ("Costillas de cerdo", "lb", 3, r"^costillas?\b.*\bcerdo", r"ahumad|adobad|barbecue|bbq|salsa|condimentad|sazonad|\blatas?\b|cocid"),
    "res": ("Carne de res", "lb", 3, r"\b(carne|bistec|palomilla|boliche|falda|filetes?|paleta|canada|masas?|lomo|pierna|bola|rinonada|aguayon)\b.*\bres\b", r"fiambre|conserva|\blatas?\b|enlatad|picadillo|hamburgues|higado|molida|noodle|fideo|\bsabor\b|pampeano|beef|beff|caldo|spam|\bseca\b|especias|mezcla|adobo|sublime|barbecue|en salsa|condimentad|sazonad"),
    "leche": ("Leche en polvo", "lb", 2, r"^leche (entera )?en polvo", r"formula|\bsabor\b|chocolate|nino|infantil|fibra"),
    "queso": ("Queso gouda", "lb", 1, r"^queso gouda", r"lasquead.*mortad"),
    "mantequilla": ("Mantequilla", "lb", 1, r"^mantequilla\b", r"mani|minidosis|corporal"),
    "harina": ("Harina de trigo", "lb", 2, r"^harina de trigo", r"preparad|crepas|hot cake"),
    "sal": ("Sal", "lb", 2, r"^sal (yodada|\d|fina|comun)", r"ajo|himalaya"),
    "cafe": ("Café", "lb", 0.5, r"^cafe\b", r"capsula|soluble|instant|descafein|cafetera|con leche|capuch"),
    "espagueti": ("Espaguetis", "lb", 2, r"^(pasta )?(espagueti|spaghetti)", r"salsa|\blatas?\b|enlatad|instant|albondiga"),
    "tomate": ("Pasta de tomate", "lb", 1, r"^(pasta|pure|concentrado) (de )?tomate", r"frito|pollo|frasco de"),
    "malanga": ("Malanga", "lb", 5, r"^malanga\b", r"chicharrit|frita|congelad|pure"),
    "detergente": ("Detergente en polvo", "lb", 2, r"^detergente en polvo", r"lavavajilla"),
    # Desde aquí no salen en la tablilla de básicos, pero sí se comparan entre sí.
    "garbanzo": ("Garbanzos secos", "lb", 2, r"^garbanzos?\b", r"cocid|jardinera|madrilena|frasco|salmuera|diamir|cister|vima|coviran|verdura|chorizo|2[.,]5 kg|\bcon |\ba la "),
    "lenteja": ("Lentejas secas", "lb", 2, r"^lentejas?\b", r"cocid|diamir|cister|vima|chorizo|2[.,]5 kg|jardinera|\bcon |\ba la |frasco"),
    "pasta": ("Pastas cortas y otras", "lb", 2, r"^(pasta )?(elbow|penne|fusilli|rigatoni|fettuccine)|^pasta (macarrones|galo|lazana)", r"$^"),
    "pescado": ("Pescado congelado", "lb", 2, r"^(filetes?|rodajas?|tronquitos|lomos premium|sardina congelada)\b", r"pollo|cerdo|\bres\b|pavo|carnero|aceite|empaniz|apanad|salmon|espada|\blatas?\b|enlatad|pota|\bpina\b|limon|naranja|pepin|deshidrat|almibar|platano|papa|cebolla|manzana|fruta|jalapen|pimiento|remolacha|betabel"),
    "atun": ("Atún en lata", "lb", 1, r"^atun\b", r"lomo rojo|rodaja|ensalada|ahumad|aleta amarilla fresc"),
    "salchicha": ("Salchichas", "lb", 1, r"^salchichas?\b", r"con frijol"),
    "chorizo": ("Chorizo", "lb", 1, r"^chorizos?\b", r"$^"),
    "croqueta": ("Croquetas", "lb", 1, r"^croquetas?\b", r"$^"),
    "yogurt": ("Yogurt en vasitos", "lb", 1, r"^yogurt?\b.*vasitos", r"$^"),
    "yogurt_cubeta": ("Yogurt en cubeta", "l", 4, r"^yogurt?\b.*cubeta", r"$^"),
    "mayonesa": ("Mayonesa", "l", 0.5, r"^mayonesa\b", r"$^"),
    "ketchup": ("Ketchup", "lb", 1, r"^ketchup\b", r"$^"),
    "mostaza": ("Mostaza", "lb", 1, r"^mostaza\b", r"$^"),
    "vinagre": ("Vinagre", "l", 1, r"^vinagre\b", r"balsamic|limpieza"),
    "aceituna": ("Aceitunas", "lb", 1, r"^aceitunas?\b", r"$^"),
    "oliva": ("Aceite de oliva", "l", 1, r"^aceite de oliva", r"$^"),
    "galleta": ("Galletas", "lb", 1, r"^galletas?\b", r"$^"),
    "sorbeto": ("Sorbetos", "lb", 1, r"^sorbetos?\b", r"$^"),
    "mermelada": ("Mermelada y confitura", "lb", 1, r"^(mermelada|confitura)\b", r"$^"),
    "caramelo": ("Caramelos", "lb", 1, r"^(bolsa de )?caramelos\b", r"$^"),
    "nectar": ("Néctar y jugo", "l", 1, r"^(nectar|jugo)\b", r"caja|limon|naranja agria"),
    "refresco": ("Refresco", "l", 2, r"^(refresco|mirinda|seven up)\b", r"polvo|zuko|instantaneo|caja"),
    "malta": ("Malta", "l", 1, r"^malta\b", r"caja"),
    "cerveza": ("Cerveza", "l", 1, r"^cerveza\b", r"caja|pack"),
    "champu": ("Champú", "l", 0.5, r"^(champu|shampoo)\b", r"\+"),
    "gel": ("Gel de baño", "l", 0.5, r"^gel de (bano|ducha)", r"$^"),
    "liquido": ("Detergente líquido", "l", 2, r"^detergente liquido", r"$^"),
    "fregar": ("Lavavajillas", "l", 1, r"^(detergente )?lavavajillas\b", r"$^"),
    "piso": ("Limpiapisos", "l", 1.5, r"^fri?egasuelos?\b", r"$^"),
    "dental": ("Pasta dental", "l", 0.1, r"^(pasta dental|colgate)\b", r"infantil"),
    "papel": ("Papel higiénico", "rollo", 4, r"^papel higienico", r"$^"),
}
BASICOS = list(TIPOS)[:list(TIPOS).index("garbanzo")]
# Dos cosas en un paquete no tienen un precio por libra que signifique algo.
COMBO = re.compile(r"\+|\bcombo\b|\bcanasta\b|\bsurtid")


def plano(texto):
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) not in ("Mn", "Cf"))
    return re.sub(r"\s+", " ", t.replace("×", "x").replace("–", "-").replace("—", "-")).strip()


def tipo_de(nombre):
    t = plano(nombre)
    if COMBO.search(t):
        return None
    for clave, (_, _, _, si, no) in TIPOS.items():
        if re.search(si, t) and not re.search(no, t):
            return clave
    return None


_N = r"(\d+(?:[.,]\d+)?)"
_U = r"(kgs?|kilos?|grs?|gramos?|g|lbs?|libras?|ml|cl|litros?|lts?|l)\b"
_MEDIDA = re.compile(
    rf"(?:(?<![\d.,])(\d+)\s*[a-z.]*\s*(?:x|\bde)\s*)?"   # 4 vasitos x, 3 bolsas de, 24x
    rf"(?<![\d.,]){_N}\s*(?:{_U})?"                   # 120 gr
    rf"(?:\s*-\s*{_N}\s*{_U})?"                       # - 130 gr (rango)
)


def _base(valor, u):
    """A libras o litros."""
    if u.startswith("k"):
        return valor * LB_POR_KG, "lb"
    if u.startswith("g"):
        return valor / 1000 * LB_POR_KG, "lb"
    if u.startswith("lb") or u.startswith("libra"):
        return valor, "lb"
    if u == "ml":
        return valor / 1000, "l"
    if u == "cl":
        return valor / 100, "l"
    return valor, "l"


def tamano_en(texto):
    """El primer tamaño escrito en un texto, tal cual ("5lb"), o ""."""
    m = re.search(rf"{_N}\s*(?:{_U}|(?:u|uds?|unidades|rollos|huevos)\b)", plano(texto))
    return m.group(0) if m else ""


def cantidad_de(nombre, unidad):
    """Cuánto trae en la unidad pedida (lb, l, ud), o None si el nombre no lo dice claro.

    Con un rango (2,5-3 lb) usa el mínimo: es lo único que la tienda garantiza.
    """
    t = re.sub(r"(\d)\. (?=\d)", r"\1.", re.sub(r"rinde[^)]*", "", plano(nombre)))  # "1. 36 kg"
    if unidad == "ud":
        t = re.sub(r"(\d+) ?x ?(\d+)(?= ?(?:u|huevo))", lambda m: str(int(m[1]) * int(m[2])), t)  # 4 x 12 U
        nums = [int(n) for n in re.findall(r"(\d+)\s*(?:huevos?|unid\w*|uds?\b|u\b)", t)]
        total = max(nums, default=None)
        return total if total and total <= 400 else None
    if unidad == "rollo":
        m = re.search(r"(\d+) rollos", t)
        return int(m.group(1)) if m else None
    if unidad == "lb" and re.search(r"\((por |x )?(lbs?|libras?)\)", t):  # se vende suelto: "Arroz criollo (lbs)"
        return 1
    for m in _MEDIDA.finditer(t):
        mult, n1, u1, _n2, u2 = m.groups()
        u = u1 or u2
        if not u:
            continue
        valor, b = _base(float(n1.replace(",", ".")), u)
        if b != unidad:
            continue
        valor *= int(mult or 1)
        # Fuera de esto casi siempre es una errata de la tienda ("750 kg de chuletas").
        return round(valor, 4) if 0.05 <= valor <= 125 else None
    return None
