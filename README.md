# CubaComida

**¿Dónde está más barata la comida hoy?** CubaComida junta precios de tiendas online y de vendedores de Facebook, y te dice quién vende más barato. Es gratis, no pide registro y abre en Cuba sin VPN.

**Entrar:** https://cubacomida.github.io

<img src="docs/captura.png" alt="Portada de CubaComida con el arroz de 1 kg más barato, el promedio y el más caro" width="300">

## Qué puedes hacer

- Ver lo más barato de cada cosa, el promedio y lo más caro.
- Elegir el tamaño que compras: una libra, 1 kg, 10 libras, o sacos y cajas.
- Escribir, llamar o abrir la publicación de quien vende, con un toque.
- Ver si un producto subió o bajó, y seguirlo sin crear una cuenta.
- Ahorrar datos sin fotos y ver lo último que cargaste sin conexión.

CubaComida no vende comida ni cobra comisión. El trato es directo con quien vende.

## Cómo comparamos

- **Se comparan paquetes del mismo tamaño**, por lo que pagas. Nunca un saco contra una bolsa.
- **Cada precio sale en la moneda que pide el vendedor.** Lo que se paga en CUP nunca compite con lo que se paga en dólares o euros.
- El precio es el del paquete completo, sin el envío.
- Solo comida, siempre con precio y con una forma de contactar.
- Un precio con más de 7 días no se muestra.

## De dónde salen los precios

| Fuente | Cómo se actualiza |
| --- | --- |
| TiendaHabana, La Family Shop, Esencial Pack, Mercavana, Superexitus, Alawao, La Jabalina, Dímelo Cubano y Propersa | Sola, cada día |
| Mercatoria | Sola, cada 3 días |
| Supermarket23 (solo La Habana) y Mercazón | A mano, cada semana, desde la PC |
| Grupos de Facebook y WhatsApp | A mano, cada semana. El teléfono del vendedor solo se publica con su permiso |

La lista completa, con los pendientes, está en `data/proveedores.csv`.

## Probarlo en tu PC

Necesitas Python 3.10 o superior.

```bash
git pull
pip install -r requirements-dev.txt
python -m cubacomida.construir
python -m uvicorn cubacomida.servidor:app
```

Abre http://localhost:8000.

| Para | Comando |
| --- | --- |
| Actualizar las tiendas web | `python -m cubacomida.recolectar` |
| Leer Supermarket23 | `python -m cubacomida.supermarket23` |
| Leer Mercazón | `python -m cubacomida.supermarket23 mercazon` |
| Agregar ofertas de Facebook o WhatsApp | `python -m cubacomida.grupos` y abrir http://localhost:8001 |
| Pasar las pruebas | `python -m unittest discover -s tests` |

## Cómo se publica

Este repositorio es privado. Con cada cambio en `main`, y una vez al día, GitHub Actions actualiza los precios y manda solo la página terminada a `cubacomida/cubacomida.github.io`.

## Cómo está hecho

| Archivo | Para qué sirve |
| --- | --- |
| `cubacomida/tiendas.py` | Lista de tiendas |
| `cubacomida/recolectar.py`, `mercatoria.py`, `supermarket23.py`, `grupos.py` | Traen los precios |
| `cubacomida/normalizar.py`, `categorias.py` | Reconocen qué es cada producto y cuánto trae |
| `cubacomida/construir.py` | Arma la página |
| `front/` | La página, en Preact. Se compila con `npm run build` |
| `web/` | La página ya compilada. No se edita a mano |

Las cuentas, las alertas y el plan Pro existen en `servidor.py`, `usuarios.py` y `admin.py`, pero están apagados.

## Autor

Ali Suárez, [@dkysuarez](https://github.com/dkysuarez)
