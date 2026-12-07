"""Cuentas, sesiones, alertas, jaba y códigos Pro en SQLite."""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

RUTA = Path(os.environ.get("CUBACOMIDA_DB", Path(__file__).resolve().parent.parent / "privado" / "usuarios.db"))
DIA = 86400
SESION = 60 * DIA

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios(id INTEGER PRIMARY KEY, correo TEXT UNIQUE NOT NULL, clave TEXT NOT NULL,
  pro_hasta INTEGER NOT NULL DEFAULT 0, jaba TEXT NOT NULL DEFAULT '{}', creado INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sesiones(token TEXT PRIMARY KEY, usuario INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE, vence INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS alertas(id INTEGER PRIMARY KEY, usuario INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
  tipo TEXT NOT NULL, provincia INTEGER NOT NULL, eur REAL NOT NULL, UNIQUE(usuario, tipo, provincia));
CREATE TABLE IF NOT EXISTS codigos(codigo TEXT PRIMARY KEY, dias INTEGER NOT NULL, nota TEXT NOT NULL DEFAULT '',
  creado INTEGER NOT NULL, usado INTEGER, usuario INTEGER REFERENCES usuarios(id) ON DELETE SET NULL);
"""


@contextmanager
def db():
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(RUTA, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def iniciar():
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript(ESQUEMA)
        c.execute("DELETE FROM sesiones WHERE vence < ?", (int(time.time()),))


def _scrypt(clave, sal):
    return hashlib.scrypt(clave.encode(), salt=sal, n=2**15, r=8, p=1, maxmem=2**26).hex()


def cifrar(clave):
    sal = secrets.token_bytes(16)
    return sal.hex() + "$" + _scrypt(clave, sal)


_FALSA = cifrar("x")


def huella(token):
    return hashlib.sha256(token.encode()).hexdigest()


def registrar(correo, clave):
    """Devuelve el id, o None si el correo ya existe."""
    cifrada = cifrar(clave)
    try:
        with db() as c:
            return c.execute("INSERT INTO usuarios(correo, clave, creado) VALUES(?,?,?)", (correo, cifrada, int(time.time()))).lastrowid
    except sqlite3.IntegrityError:
        return None


def comprobar(correo, clave):
    with db() as c:
        u = c.execute("SELECT id, clave FROM usuarios WHERE correo=?", (correo,)).fetchone()
    # Con un correo inexistente se hace el mismo trabajo, para no delatarlo por el tiempo.
    sal, esperado = (u["clave"] if u else _FALSA).split("$")
    bien = hmac.compare_digest(_scrypt(clave, bytes.fromhex(sal)), esperado)
    return u["id"] if u and bien else None


def abrir_sesion(usuario):
    token = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("INSERT INTO sesiones VALUES(?,?,?)", (huella(token), usuario, int(time.time()) + SESION))
    return token


def cerrar_sesion(token):
    with db() as c:
        c.execute("DELETE FROM sesiones WHERE token=?", (huella(token),))


def de_sesion(token):
    with db() as c:
        return c.execute("SELECT u.* FROM sesiones s JOIN usuarios u ON u.id=s.usuario WHERE s.token=? AND s.vence>?",
                         (huella(token), int(time.time()))).fetchone()


def cambiar_clave(correo, clave):
    with db() as c:
        n = c.execute("UPDATE usuarios SET clave=? WHERE correo=?", (cifrar(clave), correo)).rowcount
        c.execute("DELETE FROM sesiones WHERE usuario=(SELECT id FROM usuarios WHERE correo=?)", (correo,))
    return bool(n)


def borrar(usuario):
    with db() as c:
        c.execute("DELETE FROM usuarios WHERE id=?", (usuario,))


def crear_codigo(dias, nota=""):
    codigo = "-".join("".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(4)) for _ in range(3))
    with db() as c:
        c.execute("INSERT INTO codigos(codigo, dias, nota, creado) VALUES(?,?,?,?)", (codigo, dias, nota, int(time.time())))
    return codigo


def canjear(usuario, codigo):
    ahora = int(time.time())
    with db() as c:
        # La condición "usado IS NULL" en el UPDATE impide canjearlo dos veces a la vez.
        f = c.execute("UPDATE codigos SET usado=?, usuario=? WHERE codigo=? AND usado IS NULL RETURNING dias", (ahora, usuario, codigo)).fetchall()
        if not f:
            return False
        c.execute("UPDATE usuarios SET pro_hasta=MAX(pro_hasta, ?)+? WHERE id=?", (ahora, f[0]["dias"] * DIA, usuario))
    return True


def alertas(usuario):
    with db() as c:
        return [dict(f) for f in c.execute("SELECT id, tipo, provincia, eur FROM alertas WHERE usuario=? ORDER BY id", (usuario,))]


def poner_alerta(usuario, tipo, provincia, eur, limite):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        existe = c.execute("SELECT 1 FROM alertas WHERE usuario=? AND tipo=? AND provincia=?", (usuario, tipo, provincia)).fetchone()
        if not existe and c.execute("SELECT COUNT(*) FROM alertas WHERE usuario=?", (usuario,)).fetchone()[0] >= limite:
            return False
        c.execute("INSERT INTO alertas(usuario, tipo, provincia, eur) VALUES(?,?,?,?) ON CONFLICT(usuario, tipo, provincia) DO UPDATE SET eur=excluded.eur",
                  (usuario, tipo, provincia, eur))
    return True


def quitar_alerta(usuario, id_):
    with db() as c:
        c.execute("DELETE FROM alertas WHERE id=? AND usuario=?", (id_, usuario))


def guardar_jaba(usuario, jaba):
    with db() as c:
        c.execute("UPDATE usuarios SET jaba=? WHERE id=?", (json.dumps(jaba), usuario))
