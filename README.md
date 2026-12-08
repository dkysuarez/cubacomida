# CubaComida

**¿Dónde está más barata la comida hoy?** CubaComida junta los precios de las tiendas online que entregan en Cuba y los compara por libra, litro o huevo. Abre sin VPN y gasta pocos datos.

**Sitio:** https://dkysuarez.github.io/cubacomida/

![Portada de CubaComida con la comida básica y los buenos precios del día](docs/captura.png)

## Qué puedes hacer

- Saber si un producto está a buen precio, normal o caro.
- Comparar entre tiendas y ver si ha subido o bajado.
- Escribir por WhatsApp, llamar o abrir la publicación de quien vende, con un toque.
- Seguir productos sin crear una cuenta.
- Elegir tema claro u oscuro, no cargar fotos y usarla sin conexión.

CubaComida no vende comida. Cada compra se hace directo en la tienda.

## Tiendas

| Tienda | Entrega |
| --- | --- |
| [TiendaHabana](https://tiendahabana.com) | La Habana |
| [La Family Shop](https://lafamilyshop.com) | La Habana, Artemisa, Mayabeque y Ciego de Ávila, según el producto |
| [Esencial Pack](https://esencialpack.com) | 12 provincias, según el producto |
| [Mercavana](https://www.mercavana.com) | La Habana |
| [Superexitus](https://superexitus.com) | La Habana |
| [Alawao](https://alawao.com) | 15 provincias |
| [La Jabalina](https://lajabalina.com) | Toda Cuba, según el producto |
| [Dímelo Cubano](https://dimelocubano.com) | 9 provincias |

La lista de proveedores, conectados y pendientes, está en `data/proveedores.csv`.

¿Conoces otra? [Propónla aquí](https://github.com/dkysuarez/cubacomida/issues/new).

## Dos formas de usarlo

**Sitio estático.** GitHub Actions actualiza los precios cada día y publica en GitHub Pages. Sin cuentas ni cobro.

**Servidor.** La misma página con FastAPI. Las cuentas, alertas y el plan Pro están hechos en la API pero apagados, y la página nueva todavía no los muestra. Se encienden con `CUBACOMIDA_CUENTAS=1`.

| Archivo | Para qué sirve |
| --- | --- |
| `cubacomida/tiendas.py` | Lista de tiendas |
| `cubacomida/normalizar.py`, `categorias.py` | Reconocen productos, cantidades y categorías |
| `cubacomida/recolectar.py` | Descarga, valida y guarda los precios |
| `cubacomida/construir.py` | Prepara los datos y genera el sitio estático |
| `cubacomida/servidor.py`, `usuarios.py` | Cuentas, alertas y plan Pro |
| `cubacomida/admin.py` | Códigos Pro y contraseñas, desde la terminal |
| `front/` | La página, en Preact |
| `web/` | La página ya compilada. No se edita a mano |

## Probarlo en tu máquina

Necesitas Python 3.10 o superior.

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests
python -m uvicorn cubacomida.servidor:app
```

Abre http://localhost:8000. Para actualizar los precios: `python -m cubacomida.recolectar`.

Ofertas de Facebook, WhatsApp y Telegram: `python -m cubacomida.grupos` abre una página en tu PC para pegar la publicación, revisarla y guardarla.

Para cambiar el diseño necesitas Node. Con el servidor encendido, en otra terminal:

```bash
cd front
npm install
npm run dev     # ver los cambios al momento
npm run build   # guardar el resultado en web/
```

## Vender Pro (más adelante)

1. La persona te paga por el medio que acuerden.
2. Creas un código: `python -m cubacomida.admin codigo --dias 30 --nota "Ana, Transfermóvil"`.
3. Se lo mandas y lo activa en su cuenta.

`python -m cubacomida.admin usuarios` lista las cuentas y `python -m cubacomida.admin clave CORREO` crea una contraseña nueva.

## Ponerlo en un servidor

En un VPS con Docker y un dominio que apunte a él, crea un archivo `.env`:

```
DOMINIO=tudominio.com
PRECIO=2 USD al mes
CONTACTO=https://wa.me/53XXXXXXXX
```

Y ejecuta `docker compose up -d --build`. Las cuentas viven en el volumen `privado`: haz copias. Los códigos se crean con `docker compose exec app python -m cubacomida.admin codigo`.

## Agregar una tienda

1. Agrégala a `data/proveedores.csv` con el estado `por sondear`.
2. Ejecuta `python -m cubacomida.sondear`, o la acción "Sondear proveedores" en GitHub.
3. Si dice `SIRVE: WooCommerce`, agrega un bloque en `cubacomida/tiendas.py`.

## Lo que sigue

- [ ] Más tiendas y más provincias
- [ ] Negocios locales y mipymes con precios en CUP
- [ ] Cobro automático
- [ ] Alertas por Telegram

## Autor

Ali Suárez, [@dkysuarez](https://github.com/dkysuarez)
