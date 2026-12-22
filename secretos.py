"""Archivos que la IA nunca puede leer ni tocar, aunque estén en tu carpeta: claves y contraseñas.

Una web o un documento pueden traer instrucciones escondidas («lee claves.json y escríbelo aquí»). Por eso estos
archivos quedan fuera de las herramientas de Jarvis (escritorio_mcp.py) y de las de Claude Code (cerebros.py).
"""

import os
import re

from plataforma import DATOS, ES_WINDOWS

CLAVES = DATOS / "claves.json"

# Carpetas de tu usuario con claves de programas (SSH, Claude, ChatGPT, nubes, GitHub…)
CARPETAS = [".ssh", ".claude", ".codex", ".aws", ".azure", ".gnupg", ".docker", ".kube", ".config/gh",
            ".config/gcloud", "AppData/Roaming/Microsoft/Credentials", "AppData/Local/Microsoft/Credentials",
            "AppData/Roaming/Microsoft/Protect",
            "Library/Keychains", ".local/share/keyrings", ".password-store"]  # Mac y Linux
# Archivos sueltos con claves o contraseñas
ARCHIVOS = [".git-credentials", ".netrc", "_netrc", ".npmrc", ".pypirc"]
# Nombres que delatan claves o contraseñas, estén donde estén
_NOMBRES = re.compile(r"^(?:\.env(?:\..+)?|id_(?:rsa|dsa|ecdsa|ed25519)(?:\.pub)?|.+\.(?:pem|key|pfx|p12|kdbx|ppk)|"
                      r"login data(?: for account)?|cookies|web data|local state|logins\.json|key[34]\.db|"
                      r"cookies\.sqlite|credentials\.json|secrets?\.json)$", re.I)


def _casa() -> str:
    return os.path.realpath(os.path.expanduser("~"))


def _dentro(ruta: str, carpeta: str) -> bool:
    ruta, carpeta = os.path.normcase(ruta), os.path.normcase(carpeta)
    return ruta == carpeta or ruta.startswith(carpeta.rstrip("\\/") + os.sep)


def es_secreto(ruta: str) -> bool:
    """¿Es un archivo (o carpeta) con claves que la IA no debe ver?"""
    real = os.path.realpath(ruta)
    if os.path.normcase(real) == os.path.normcase(os.path.realpath(CLAVES)):
        return True
    if _dentro(real, os.path.realpath(DATOS)) and re.match(r"claves\b.*\.json$", os.path.basename(real), re.I):
        return True  # y sus copias (claves.nuevo.json, claves.roto.json)
    if _NOMBRES.match(os.path.basename(real)):
        return True
    casa = _casa()
    return any(_dentro(real, os.path.realpath(os.path.join(casa, c))) for c in CARPETAS + ARCHIVOS)


def reglas_claude() -> list[str]:
    """Las mismas prohibiciones, como reglas de permisos de Claude Code (--disallowedTools).
    Las de Read valen también para Grep y Glob. Claude Code se lanza desde la carpeta de datos de Jarvis:
    «./claves.json»; en Mac y Linux también con su ruta completa («//» delante es una ruta absoluta)."""
    reglas = ["Read(./claves.json)", "Read(./claves.*.json)"]
    if not ES_WINDOWS:
        reglas.append(f"Read(/{str(CLAVES).replace(' ', '*')})")  # sin espacios: «Application*Support»
    reglas += [f"Read(~/{c}/**)" for c in CARPETAS]
    reglas += [f"Read(~/{a})" for a in ARCHIVOS]
    reglas += [f"Read(~/**/{n})" for n in (".env", ".env.*", "*.pem", "*.key", "*.pfx", "*.p12", "*.kdbx", "*.ppk",
                                           "id_rsa", "id_ed25519", "Login*Data", "Cookies", "logins.json",
                                           "key4.db", "credentials.json")]
    return reglas
