"""Tareas del dueño, desde la terminal.

python -m cubacomida.admin codigo --dias 30 --cantidad 5 --nota "Transfermóvil 8 dic"
python -m cubacomida.admin usuarios
python -m cubacomida.admin clave persona@correo.com
"""
import argparse
import secrets
import time

from . import usuarios as U


def principal():
    p = argparse.ArgumentParser(prog="python -m cubacomida.admin")
    s = p.add_subparsers(dest="que", required=True)
    c = s.add_parser("codigo", help="crear códigos Pro")
    c.add_argument("--dias", type=int, default=30)
    c.add_argument("--cantidad", type=int, default=1)
    c.add_argument("--nota", default="")
    s.add_parser("usuarios", help="ver cuentas")
    k = s.add_parser("clave", help="poner una contraseña nueva a quien la olvidó")
    k.add_argument("correo")
    a = p.parse_args()
    U.iniciar()
    if a.que == "codigo":
        for _ in range(a.cantidad):
            print(U.crear_codigo(a.dias, a.nota))
    elif a.que == "usuarios":
        with U.db() as c:
            for u in c.execute("SELECT correo, pro_hasta FROM usuarios ORDER BY id"):
                print(u["correo"], "Pro hasta " + time.strftime("%Y-%m-%d", time.localtime(u["pro_hasta"])) if u["pro_hasta"] > time.time() else "Gratis")
    else:
        nueva = secrets.token_urlsafe(9)
        print(f"Contraseña nueva: {nueva}" if U.cambiar_clave(a.correo.strip().lower(), nueva) else "No hay una cuenta con ese correo.")


if __name__ == "__main__":
    principal()
