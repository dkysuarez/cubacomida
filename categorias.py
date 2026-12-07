"""Categoría de cada producto. Gana la palabra que aparece primero en el nombre:
"Atún en aceite" es pescado, no aceite.
"hogar" reúne lo que no es comida ni aseo, y lo que no se reconoce. No se publica."""
import re

from .normalizar import plano

CATEGORIAS = {
    "combos": ("Combos", r"combos?(?! jabon)|canasta|oferta|mandado|factura|combitos?|combinacion|todo listo|el mas top"),
    "pollo": ("Pollo", r"pollo(?! sazonador)|pechugas?|muslos?|alitas|cuartos de"),
    "cerdo": ("Cerdo", r"cerdo|chuletas?|costillas?(?!.*\bres\b)|panceta|solomillo|picadillo mixto|lomo(?= limpio)"),
    "res": ("Res", r"\bres\b|vacuno|abastero|palomilla|bistec(?!.*cerdo)|bistet(?!.*cerdo)|churrasco"),
    "pescado": ("Pescado y mariscos", r"atun|merluza|pescado|sardinas?|salmon|camaron|langosta|pulpo|calamar|mejillones|caballa|panga|abadejo|limanda|caella|fogonero|pota|pez espada|bacalao"),
    "embutidos": ("Embutidos y preparados", r"salchichas?|jamon|mortadell?a|salami|chorizos?|morcilla|fiambre|croquetas?|hamburguesas?(?!.*\bpan\b)|albondigas|rollitos|lomo embuchado|noodles|hot dog|jamonada|jamonilla|bacon|tocino|spam|lasana|estofado|salchichon|chopped|mini pasta de|pizzas?|almuerzo|cenas?|bocadillos?|picadera|buffet|suchi|luncheon|brookdale|carne en conserva|carne enlatada|palitos|lomo especial|medallones|base de"),
    "lacteos": ("Lácteos y huevos", r"huevos?(?! sorpresa)|leche(?! corporal)|yogurt?|quesos?|mantequilla(?! de mani)|natilla|helado|creamer"),
    "granos": ("Arroz, granos y pastas", r"arroz|frijol\w*|judias|garbanzos?|lentejas?|chicharos|guisantes(?= \()|pasta(?! de | dental| tomate| para| infantil)|espagueti\w*|macarrones|harina|maicena|avena(?= en)|fideos|rigatoni|fusilli|penne|alubias|mixto para|mac y cheese"),
    "viandas": ("Viandas, vegetales y frutas", r"tomate(?= fresco| cherry)|cebollas?|ajo\b|dientes de ajo|aji\b|malanga|yuca|boniato|platano(?= verde)|aguacate 1|limon natural|papas(?= enteras| prefritas| mydivel)|brocoli|coliflor|espinaca|calabacin|pimientos?|zanahoria|remolacha|menestras?|coles|maiz|guisantes|macedonia|ensalad(?:as?|illa)|frutas|champi\w+|melocoton\w*|pina en|peras en|manzanas en|fresas en|cerezas|cocktail 5|verduras|pisto|tomates|ajies|ajos|limon(?:es)?|pepinos?|fruta bomba|berenjena|papas?(?= selecta)|viand\w+|esparragos|fresas? en almibar|fresas enteras|duraznos|mitades de|ejotes|batatas|del campo a|(?:coco|platano|pina) deshidratad[oa]|vegetales"),
    "despensa": ("Aceite, azúcar y condimentos", r"aceite|azucar|\bsal\b|vinagre|salsas?|pasta (?:de )?tomate|tomate(?! fresco| cherry)|mayonesa|ketchup|mostaza|sazon\w*|adobo|pimienta|pimenton|cominos?|canela|oregano|perejil|hierbas|calditos|caldo|aceitunas?|pepinillos|cebollita\w*|banderillas|encurtidos|naranja agria|aderezo|colorante|sobfrito|molinillo|pasta para|condimentos?|pollo sazonador|sopa|mojo|levadura|laurel|nuez moscada|curcuma|extracto de|saborizante|vainilla liquida|margarina|manteca|tomillo|romero|albahaca|anis|clavos|jengibre|jalapeno|chile|cebollino|cilantro|edulcorante|semilla de"),
    "dulces": ("Pan, dulces y snacks", r"galletas?|compotas?|guayaba|dulce de|palmeras?|donas?|sorbetos?|chocolates?|caramelos|bombones|turron\w*|mermelada|confitura|gelatina|drops|trufas|chupa|snack|pringles|mister potato|palomitas|coctel(?= picoteo| host)|plancha(?= selva| tira)|biscocho|cake|huevo sorpresa|crema de cacao|picot|pan|pancitos|bonete|bonette|gomitas|chicles?|siropes?|jarabe|flan|cereal(?:es)?|nutella|crema de avellanas|mantequilla de mani|mani|manies|magdalenas?|tartas?|coco rallado|cascos de|barras? de|kit barras|miel|jalea|timba|fanguito|bon bon|push pop|ring pop|frutos secos|anacardos|chispas|caramelo|papitas|chips|pasta de mango|tableta|surtido hersheys"),
    "bebidas": ("Bebidas y café", r"cafe\b|\bte de|refrescos?|nectar|jugos?|malta|cervezas?|vinos?|ron\b|whis?k?y|vodka|tequila|ginebra|champagne|sidra|oporto|spirit|aguas?\b|mirinda|seven up|energetica|nescafe|te (?=negro|rojo|clasico|verde)|te(?= negro| rojo| clasico| verde)|infusion|cava|red bull|bebidas?|coffee mate|ruavieja|chivas|whiskey|glenlivet|limonada|batido|cacao puro|choco (?:drink|milk|listo)|fresa en polvo"),
    "aseo": ("Aseo, limpieza y salud", r"detergente|jabon\w*|lejia|suavizante|fri?egasuelos?|limpiahogar|lavavajillas|quitagrasas|perlas|papel higienico|servilletas|toall\w+|panales|compresas?|ausonia|almohadillas|pasta dental|colgate|cepillos?|champu|shampoo|acondicionador|gel de|crema(?= corporal| hidratante)|desodorante|colonia|esponjas?|estropajos?|escob\w+|maquin\w+ (?:de|desech)|cuchillas de|mascarillas?|tinte|peine|parches|discos|insecticida|repelente|destupidor|frazada|dicora|paquete de maquinillas|pack infantil(?=.*gel)|aspirina|paracetamol|vaporub|hidrocortisone|triple antibiotic|vitamina c|pulsera|limpiador|desengrasante|antical|ambientador|quita manchas|oxigeno activo|limpiacristales|papel (?:sanitario|de cocina)|servilleta|panal|leche corporal|body milk|locion|polvos de talco|talco|gel(?= fijador| intimo| sanitario| body| roll| de)|after shave|after sun|espuma de|laca|algodon|bastoncillos|bayetas|fregona|haragan|recogedor|povidona|crema(?= de manos| reparadora| rosa| balsamo| glicerina)|tubo crema|almohadilla|blister de|serum"),
    "hogar": ("Hogar y otros", r"ensaladera|set de|bolsas? de|colchon|lampara|bandeja de carton|cafetera|licuadora|ollas?|sarten\w*|caserola|cuchillos?|cuchar\w+|cubiertos|juego|pozuelos?|azulejos|bicicleta|calentador|bomba|kiwan|bombillo|baterias|hachuela|espatula|espumadera|pinza|servidor|mochila|merendero|pullover|jarra"),
}
_RE = {k: re.compile(r"(?<![a-z])(?:" + v[1] + r")(?![a-z])") for k, v in CATEGORIAS.items()}


def categoria_de(nombre):
    t = plano(nombre)
    if re.match(r"(?!mermelada)[a-z ,]+ \+ [a-z]", t) and not _RE["aseo"].search(t):  # "Cerdo + Pollo + Aceite"
        return "combos"
    mejor = min(((m.start(), -(m.end() - m.start()), k) for k, r in _RE.items() if (m := r.search(t))), default=None)
    return mejor[2] if mejor else "hogar"
