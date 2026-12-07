# CubaComida

**¿Dónde está más barata la comida hoy?** CubaComida junta los precios de las tiendas online que entregan en Cuba y los compara por libra, litro o huevo. Abre sin VPN y gasta pocos datos.

**Sitio:** https://dkysuarez.github.io/cubacomida/

![Tablilla de precios y jaba de la compra en CubaComida](docs/captura.png)

*Captura hecha con datos de muestra.*

## Qué puedes hacer

- Ver el mejor precio de cada básico: arroz, frijoles, aceite, huevos, pollo y más.
- Elegir tu provincia y ver solo lo que llega allí.
- Armar tu jaba y saber cuánto cuesta la compra completa en cada tienda.
- Mandar la lista por WhatsApp a quien va a pagar.
- Cambiar entre USD, EUR y CUP al cambio informal.
- Consultar los últimos precios sin conexión.

CubaComida no vende ni cobra. Cada compra se hace directo en la tienda.

## Tiendas

| Tienda | Entrega |
| --- | --- |
| [TiendaHabana](https://tiendahabana.com) | La Habana |
| [La Family Shop](https://lafamilyshop.com) | Según el producto |

¿Conoces otra? [Propónla aquí](https://github.com/dkysuarez/cubacomida/issues/new).

## Cómo funciona

1. Cada día, GitHub Actions lee los catálogos públicos de las tiendas.
2. El código reconoce qué es cada producto y cuánto trae. Si los datos parecen rotos, conserva los anteriores.
3. Guarda los cambios de precio en `data/historial.csv`.
4. Genera una página estática y la publica en GitHub Pages.

Está hecho con Python y JavaScript, sin dependencias ni servidor.

| Archivo | Para qué sirve |
| --- | --- |
| `cubacomida/tiendas.py` | Lista de tiendas |
| `cubacomida/normalizar.py` | Reconoce productos y cantidades |
| `cubacomida/recolectar.py` | Descarga, valida y guarda los precios |
| `cubacomida/construir.py` | Genera el sitio |
| `web/` | La página |

## Probarlo en tu máquina

Necesitas Python 3.10 o superior. La opción `--muestra` no gasta internet:

```bash
git clone https://github.com/dkysuarez/cubacomida.git
cd cubacomida
python -m unittest discover -s tests
python -m cubacomida.construir --muestra
python -m http.server -d sitio
```

Abre http://localhost:8000. Para usar precios reales, ejecuta `python -m cubacomida.recolectar` y después `python -m cubacomida.construir`.

## Agregar una tienda

Si la tienda usa WooCommerce, abre `https://LA-TIENDA/wp-json/wc/store/v1/products?per_page=3`. Si ves una lista de productos con precios en EUR, agrega un bloque en `cubacomida/tiendas.py`.

## Tasa del CUP

Guarda tu token de la API de elTOQUE como secreto `ELTOQUE_TOKEN` para actualizarla cada día. Sin token, edita `cup_por_eur` y `fecha_cup` en `data/tasas.json`.

## Lo que sigue

- [ ] Más tiendas y más provincias
- [ ] Gráfica del histórico de precios
- [ ] Costo de envío dentro del total
- [ ] Precios de mipymes en CUP

## Autor

Ali Suárez, [@dkysuarez](https://github.com/dkysuarez)
