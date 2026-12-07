"""Categoría de cada producto. Gana la palabra que aparece primero en el nombre:
"Atún en aceite" es pescado, no aceite."""
import re

from .normalizar import plano

CATEGORIAS = {
    "combos": ("Combos", r"combos?(?! jabon)|canasta"),
    "pollo": ("Pollo", r"pollo|pechugas?|muslos?|alitas|cuartos de"),
    "cerdo": ("Cerdo", r"cerdo|chuletas?|costillas?|panceta|solomillo|picadillo mixto|lomo(?= limpio)"),
    "res": ("Res", r"\bres\b|vacuno|abastero|palomilla|bistec(?!.*cerdo)|bistet(?!.*cerdo)|churrasco"),
    "pescado": ("Pescado y mariscos", r"atun|merluza|pescado|sardinas?|salmon|camaron|langosta|pulpo|calamar|mejillones|caballa|panga|abadejo|limanda|caella|fogonero|pota|pez espada"),
    "embutidos": ("Embutidos y preparados", r"salchichas?|jamon|mortadell?a|salami|chorizos?|morcilla|fiambre|croquetas?|hamburguesas?|albondigas|rollitos|lomo embuchado|noodles"),
    "lacteos": ("Lácteos y huevos", r"huevos?(?! sorpresa)|leche|yogurt?|quesos?|mantequilla(?! de mani)|natilla|helado|creamer"),
    "granos": ("Arroz, granos y pastas", r"arroz|frijol\w*|judias|garbanzos?|lentejas?|chicharos|guisantes(?= \()|pasta(?! de | dental| tomate| para| infantil)|espagueti\w*|macarrones|harina|maicena|avena(?= en)|fideos"),
    "viandas": ("Viandas, vegetales y frutas", r"tomate(?= fresco| cherry)|cebollas?|ajo\b|dientes de ajo|aji\b|malanga|yuca|boniato|platano(?= verde)|aguacate 1|limon natural|papas(?= enteras| prefritas| mydivel)|brocoli|coliflor|espinaca|calabacin|pimientos?|zanahoria|remolacha|menestras?|coles|maiz|guisantes|macedonia|ensalad\w+|frutas|champi\w+|melocoton\w*|pina en|peras en|manzanas en|fresas en|cerezas|cocktail 5|verduras|pisto"),
    "despensa": ("Aceite, azúcar y condimentos", r"aceite|azucar|\bsal\b|vinagre|salsas?|pasta (?:de )?tomate|tomate(?! fresco| cherry)|mayonesa|ketchup|mostaza|sazon\w*|adobo|pimienta|pimenton|cominos?|canela|oregano|perejil|hierbas|calditos|caldo|aceitunas?|pepinillos|cebollita\w*|banderillas|encurtidos|naranja agria|aderezo|colorante|sobfrito|molinillo|pasta para"),
    "dulces": ("Dulces, galletas y snacks", r"galletas?|compotas?|guayaba|dulce de|palmeras?|donas?|sorbetos?|chocolates?|caramelos|bombones|turron\w*|mermelada|confitura|gelatina|drops|trufas|chupa|snack|pringles|mister potato|palomitas|coctel(?= picoteo| host)|plancha(?= selva| tira)|biscocho|cake|huevo sorpresa|crema de cacao|picot"),
    "bebidas": ("Bebidas y café", r"cafe\b|\bte de|refrescos?|nectar|jugos?|malta|cervezas?|vinos?|ron\b|whis?k?y|vodka|tequila|ginebra|champagne|sidra|oporto|spirit|aguas?\b|mirinda|seven up|energetica"),
    "aseo": ("Aseo, limpieza y salud", r"detergente|jabon\w*|lejia|suavizante|f(?:ri)?egasuelos|limpiahogar|lavavajillas|quitagrasas|perlas|papel higienico|servilletas|toall\w+|panales|compresas?|ausonia|almohadillas|pasta dental|colgate|cepillos?|champu|shampoo|acondicionador|gel de|crema(?= corporal| hidratante)|desodorante|colonia|esponjas?|estropajos?|escob\w+|maquin\w+ (?:de|desech)|cuchillas de|mascarillas?|tinte|peine|parches|discos|insecticida|repelente|destupidor|frazada|dicora|paquete de maquinillas|pack infantil(?=.*gel)|aspirina|paracetamol|vaporub|hidrocortisone|triple antibiotic|vitamina c|pulsera"),
    "hogar": ("Hogar y otros", r"cafetera|licuadora|ollas?|sarten\w*|caserola|cuchillos?|cuchar\w+|cubiertos|juego|pozuelos?|azulejos|bicicleta|calentador|bomba|kiwan|bombillo|baterias|hachuela|espatula|espumadera|pinza|servidor|mochila|merendero|pullover|jarra"),
}
_RE = {k: re.compile(r"(?<![a-z])(?:" + v[1] + r")(?![a-z])") for k, v in CATEGORIAS.items()}


def categoria_de(nombre):
    t = plano(nombre)
    if re.match(r"(?!mermelada)[a-z ,]+ \+ [a-z]", t) and not _RE["aseo"].search(t):  # "Cerdo + Pollo + Aceite"
        return "combos"
    mejor = min(((m.start(), -(m.end() - m.start()), k) for k, r in _RE.items() if (m := r.search(t))), default=None)
    return mejor[2] if mejor else "hogar"
