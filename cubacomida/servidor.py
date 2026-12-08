"""Servidor de CubaComida: la página, los datos y las cuentas.

Uso: python -m uvicorn cubacomida.servidor:app
"""
import json
import os
import sys
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import usuarios as U
from .construir import RAIZ, cargar, de_provincia, hoy_cuba
from .normalizar import TIPOS
from .recolectar import DATA, HOSTS_FOTO, hosts
from .recolectar import principal as recolectar
from .tiendas import PROVINCIAS, TIENDAS

DIAS_GRATIS = 30
ALERTAS = {False: 1, True: 20}
FOTOS = " ".join("https://" + h for h in [*(h for t in TIENDAS.values() for h in hosts(t)), *HOSTS_FOTO])
CUENTAS = os.environ.get("CUBACOMIDA_CUENTAS") == "1"  # apagadas hasta que toque cobrar
PLAN = {"precio": os.environ.get("CUBACOMIDA_PRECIO", "2 USD al mes"), "contacto": os.environ.get("CUBACOMIDA_CONTACTO", ""),
        "dias_gratis": DIAS_GRATIS, "alertas_gratis": ALERTAS[False], "alertas_pro": ALERTAS[True]}


def cada_dia():
    """Actualiza los precios a las 5 de la mañana en Cuba."""
    while True:
        ahora = datetime.now(timezone(timedelta(hours=-5)))
        prox = ahora.replace(hour=5, minute=17, second=0)
        time.sleep(((prox if prox > ahora else prox + timedelta(days=1)) - ahora).total_seconds())
        try:
            recolectar()
        except (Exception, SystemExit) as e:
            print(f"No se actualizaron los precios: {e}", file=sys.stderr)


@asynccontextmanager
async def vida(_):
    U.iniciar()
    if os.environ.get("CUBACOMIDA_RECOLECTAR") == "1":
        threading.Thread(target=cada_dia, daemon=True).start()
    yield


app = FastAPI(title="CubaComida", lifespan=vida, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def proteger(request: Request, seguir):
    # Un formulario de otro sitio no puede mandar esta cabecera: corta el CSRF.
    if request.method not in ("GET", "HEAD") and request.headers.get("x-cubacomida") != "1":
        return Response(status_code=403)
    if request.url.path.startswith("/api/") and not CUENTAS:
        return Response(status_code=404)
    r = await seguir(request)
    r.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' " + FOTOS + "; font-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/"):
        r.headers["Cache-Control"] = "no-store"
    else:
        r.headers.setdefault("Cache-Control", "no-cache")  # pregunta siempre si hay versión nueva
    return r


# --- Precios ---
_cache = {}


def datos(pro, prov):
    marca = (hoy_cuba(), *((DATA / f).stat().st_mtime_ns if (DATA / f).exists() else 0
                           for f in ("catalogo.json", "historial.csv", "diario.csv", "tasas.json", "cortes.csv", "supermarket23.json", "mercazon.json", "grupos.json")))
    if _cache.get(pro, (None,))[0] != marca:
        todo = {**cargar(DIAS_GRATIS if CUENTAS and not pro else None), **({"plan": PLAN} if CUENTAS else {})}
        _cache[pro] = (marca, [json.dumps(de_provincia(todo, i), ensure_ascii=False, separators=(",", ":")).encode() for i in range(len(PROVINCIAS))])
    return _cache[pro][1][prov]


def quien(request: Request):
    token = request.cookies.get("sesion")
    return U.de_sesion(token) if token else None


def usuario(u=Depends(quien)):
    if not u:
        raise HTTPException(401, "Entra en tu cuenta para hacer esto.")
    return u


Quizas, Usuario = Annotated[object, Depends(quien)], Annotated[object, Depends(usuario)]


def es_pro(u):
    return bool(u) and u["pro_hasta"] > time.time()


@app.get("/datos-{prov}.json")
def ver_datos(u: Quizas, prov: int):
    if not 0 <= prov < len(PROVINCIAS):
        raise HTTPException(404)
    return Response(datos(es_pro(u), prov), media_type="application/json", headers={"Cache-Control": "private, no-cache"})


# --- Cuentas ---
_intentos = defaultdict(deque)
_cerrojo = threading.Lock()


def frenar(clave, maximo=10, ventana=900):
    ahora = time.time()
    with _cerrojo:
        if len(_intentos) > 20000:
            _intentos.clear()
        q = _intentos[clave]
        while q and q[0] < ahora - ventana:
            q.popleft()
        if len(q) >= maximo:
            raise HTTPException(429, "Demasiados intentos. Espera 15 minutos.")
        q.append(ahora)


class Acceso(BaseModel):
    correo: str = Field(max_length=200, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")
    clave: str = Field(min_length=8, max_length=200)


class Codigo(BaseModel):
    codigo: str = Field(max_length=30)


class Alerta(BaseModel):
    tipo: str
    provincia: int = Field(ge=0, lt=len(PROVINCIAS))
    eur: float = Field(gt=0, lt=1000, allow_inf_nan=False)


class Jaba(BaseModel):
    jaba: dict[str, Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)]] = Field(max_length=len(TIPOS))


def perfil(u):
    return {"correo": u["correo"], "pro": es_pro(u), "pro_hasta": u["pro_hasta"] if es_pro(u) else None,
            "jaba": json.loads(u["jaba"]), "alertas": U.alertas(u["id"])}


def entrar_con(id_, respuesta):
    token = U.abrir_sesion(id_)
    respuesta.set_cookie("sesion", token, max_age=U.SESION, httponly=True, secure=True, samesite="lax")
    return perfil(U.de_sesion(token))


@app.get("/api/yo")
def yo(u: Quizas):
    return perfil(u) if u else None


@app.post("/api/registro")
def registro(a: Acceso, request: Request, respuesta: Response):
    frenar(("registro", request.client.host))
    id_ = U.registrar(a.correo.strip().lower(), a.clave)
    if not id_:
        raise HTTPException(409, "Ya hay una cuenta con ese correo. Prueba a entrar.")
    return entrar_con(id_, respuesta)


@app.post("/api/entrar")
def entrar(a: Acceso, request: Request, respuesta: Response):
    correo = a.correo.strip().lower()
    frenar(("ip", request.client.host), 30)
    frenar(("correo", correo))
    id_ = U.comprobar(correo, a.clave)
    if not id_:
        raise HTTPException(401, "El correo o la contraseña no coinciden.")
    return entrar_con(id_, respuesta)


@app.post("/api/salir", status_code=204)
def salir(request: Request, respuesta: Response):
    if token := request.cookies.get("sesion"):
        U.cerrar_sesion(token)
    respuesta.delete_cookie("sesion", httponly=True, secure=True, samesite="lax")


@app.delete("/api/yo", status_code=204)
def borrar(u: Usuario, respuesta: Response):
    U.borrar(u["id"])
    respuesta.delete_cookie("sesion", httponly=True, secure=True, samesite="lax")


@app.post("/api/codigo")
def codigo(c: Codigo, u: Usuario, request: Request):
    frenar(("codigo", u["id"]))
    if not U.canjear(u["id"], c.codigo.strip().upper()):
        raise HTTPException(400, "Ese código no existe o ya se usó.")
    return perfil(quien(request))


@app.post("/api/alertas")
def alerta(a: Alerta, u: Usuario):
    if a.tipo not in TIPOS:
        raise HTTPException(422, "Ese producto no existe.")
    if not U.poner_alerta(u["id"], a.tipo, a.provincia, a.eur, ALERTAS[es_pro(u)]):
        raise HTTPException(402, f"Tu plan permite {ALERTAS[es_pro(u)]}. Quita una alerta" + ("." if es_pro(u) else " o pásate a Pro."))
    return U.alertas(u["id"])


@app.delete("/api/alertas/{id_}")
def sin_alerta(id_: int, u: Usuario):
    U.quitar_alerta(u["id"], id_)
    return U.alertas(u["id"])


@app.put("/api/jaba", status_code=204)
def jaba(j: Jaba, u: Usuario):
    if not es_pro(u):
        raise HTTPException(402, "Guardar la jaba en tu cuenta es parte de Pro.")
    U.guardar_jaba(u["id"], {k: v for k, v in j.jaba.items() if k in TIPOS})


app.mount("/", StaticFiles(directory=RAIZ / "web", html=True))
