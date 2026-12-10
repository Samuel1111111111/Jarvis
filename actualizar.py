"""
Actualizador automático: mira en GitHub (Releases) si hay una versión nueva de Jarvis, descarga la de tu
sistema, comprueba que llega entera y sin cambios (huella SHA-256 que publica GitHub) y la instala:

- Windows: el mismo Jarvis-Instalador.exe, en modo /ACTUALIZAR (no vuelve a preguntar nada ni toca tus ajustes).
- Mac: cambia Jarvis.app por la nueva (desde el .dmg) y la vuelve a abrir.
- Linux: el .deb o el .rpm con apt o dnf (pide tu contraseña, como cualquier programa que se instala).

Tus ajustes, claves y memoria no se tocan: están fuera de la app (ver plataforma.DATOS).
"""

import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import plataforma
from plataforma import BASE, DATOS

REPO = "Samuel1111111111/Jarvis"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGINA = f"https://github.com/{REPO}/releases/latest"
CARPETA = DATOS / "actualizacion"
CABECERAS = {"User-Agent": "Jarvis-actualizador", "Accept": "application/vnd.github+json"}


class ErrorActualizar(Exception):
    pass


def version_actual() -> str:
    try:
        return (BASE / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "0"


def numeros(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version)[:3]) or (0,)


def es_mas_nueva(nueva: str, actual: str) -> bool:
    return numeros(nueva) > numeros(actual)


def _instalado_con(gestor: str) -> bool:
    """¿La app de Linux la instaló dpkg (Ubuntu) o rpm (Fedora)?"""
    orden = ["dpkg", "-S", sys.executable] if gestor == "dpkg" else ["rpm", "-qf", sys.executable]
    try:
        return shutil.which(orden[0]) is not None and subprocess.run(orden, capture_output=True, timeout=15).returncode == 0
    except Exception:
        return False


def archivo_del_sistema() -> str | None:
    """El archivo de Releases que le toca a este ordenador, o None si así no se puede actualizar sola (por ejemplo,
    si se ejecuta desde el código descargado)."""
    if plataforma.ES_WINDOWS:
        # Solo si se instaló con el asistente (Inno Setup deja su desinstalador al lado)
        return "Jarvis-Instalador.exe" if any(BASE.glob("unins*.exe")) else None
    if not plataforma.CONGELADO:
        return None
    if plataforma.ES_MAC:
        return "Jarvis-Mac.dmg" if platform.machine() == "arm64" else "Jarvis-Mac-Intel.dmg"
    if _instalado_con("dpkg"):
        return "Jarvis-Ubuntu.deb"
    if _instalado_con("rpm"):
        return "Jarvis-Fedora.rpm"
    return None


def _leer(url: str, tiempo: float = 20) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=tiempo) as r:
        return r.read()


def buscar() -> dict | None:
    """Si hay una versión más nueva que esta: {version, notas, archivo, url, sha256, tamano, pagina}. Si no, None.
    «archivo» es None si esta instalación no se puede actualizar sola (entonces solo se avisa)."""
    datos = json.loads(_leer(API))
    version = str(datos.get("tag_name", "")).lstrip("vV")
    if not version or datos.get("draft") or datos.get("prerelease") or not es_mas_nueva(version, version_actual()):
        return None
    info = {"version": version, "notas": (datos.get("body") or "").strip(), "archivo": None, "url": None,
            "sha256": None, "tamano": 0, "pagina": datos.get("html_url") or PAGINA}
    nombre = archivo_del_sistema()
    for adjunto in datos.get("assets", []):
        if nombre and adjunto.get("name") == nombre:
            huella = str(adjunto.get("digest") or "")
            info.update(archivo=nombre, url=adjunto.get("browser_download_url"), tamano=adjunto.get("size", 0),
                        sha256=huella.split(":", 1)[1].lower() if huella.startswith("sha256:") else None)
    return info


def descargar(info: dict, progreso=lambda hecho, total: None) -> Path:
    """Descarga el archivo y comprueba su huella. Si algo no cuadra, lo borra y da error (nunca instala algo
    que no sea exactamente lo publicado)."""
    if not info.get("url"):
        raise ErrorActualizar("Esta versión no trae archivo para tu sistema.")
    if not info.get("sha256"):
        raise ErrorActualizar("GitHub no da la huella del archivo: por seguridad, no se instala sola.")
    CARPETA.mkdir(parents=True, exist_ok=True)
    for viejo in CARPETA.iterdir():  # lo de actualizaciones anteriores
        if viejo.is_file():
            viejo.unlink(missing_ok=True)
    destino = CARPETA / info["archivo"]
    parcial = destino.with_suffix(destino.suffix + ".parcial")
    suma, hecho = hashlib.sha256(), 0
    with urllib.request.urlopen(urllib.request.Request(info["url"], headers={"User-Agent": CABECERAS["User-Agent"]}),
                                timeout=60) as r, open(parcial, "wb") as f:
        total = int(r.headers.get("Content-Length") or info.get("tamano") or 0)
        while trozo := r.read(1 << 20):
            f.write(trozo)
            suma.update(trozo)
            hecho += len(trozo)
            progreso(hecho, total)
    if suma.hexdigest() != info["sha256"]:
        parcial.unlink(missing_ok=True)
        raise ErrorActualizar("La descarga no coincide con la publicada (huella distinta): no se instala.")
    parcial.replace(destino)
    return destino


def _lanzar_aparte(orden: list[str]) -> None:
    """Arranca algo que sigue vivo aunque Jarvis se cierre."""
    if plataforma.ES_WINDOWS:
        subprocess.Popen(orden, creationflags=0x00000008 | 0x00000200, close_fds=True)  # DETACHED, NEW_PROCESS_GROUP
    else:
        subprocess.Popen(orden, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, close_fds=True)


def _app_mac() -> Path:
    """La carpeta Jarvis.app en la que se está ejecutando."""
    return Path(sys.executable).resolve().parents[2]


def puede_sola() -> bool:
    """¿Se puede instalar sin preguntarte nada? En Linux hace falta tu contraseña, así que no."""
    if plataforma.ES_LINUX:
        return False
    if plataforma.ES_MAC:
        return os.access(_app_mac().parent, os.W_OK)
    return True


def instalar(ruta: Path) -> str:
    """Pone en marcha la instalación. Devuelve "cerrar" si Jarvis tiene que cerrarse ya para que acabe (se vuelve
    a abrir solo al terminar)."""
    pid = os.getpid()
    if plataforma.ES_WINDOWS:
        # El instalador cierra Jarvis, actualiza sin preguntar (solo se ve la barra de progreso) y lo vuelve a abrir
        _lanzar_aparte([str(ruta), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/ACTUALIZAR"])
        return "cerrar"
    if plataforma.ES_MAC:
        app = _app_mac()
        if not os.access(app.parent, os.W_OK):
            plataforma.abrir(str(ruta))  # sin permiso para cambiarla: se abre el .dmg y se arrastra a mano
            raise ErrorActualizar("No puedo cambiar Jarvis en su carpeta: te abro el .dmg, arrastra Jarvis a "
                                  "Aplicaciones y elige «Reemplazar».")
        guion = f"""#!/bin/bash
# Actualizar Jarvis: espera a que se cierre, cambia la app por la nueva y la vuelve a abrir
APP={shlex.quote(str(app))}
DMG={shlex.quote(str(ruta))}
while kill -0 {pid} 2>/dev/null; do sleep 0.5; done
MONTADO="$(mktemp -d)"
if hdiutil attach -nobrowse -readonly -mountpoint "$MONTADO" "$DMG"; then
  rm -rf "$APP.viejo"
  if mv "$APP" "$APP.viejo" && ditto "$MONTADO/Jarvis.app" "$APP"; then
    rm -rf "$APP.viejo"
  else
    rm -rf "$APP"; mv "$APP.viejo" "$APP"
  fi
  hdiutil detach "$MONTADO" -quiet
fi
rm -f "$DMG"
open "$APP"
"""
        archivo = CARPETA / "actualizar.sh"
        archivo.write_text(guion, encoding="utf-8")
        _lanzar_aparte(["/bin/bash", str(archivo)])
        return "cerrar"
    # Linux: apt o dnf con la ventana de contraseña del sistema (pkexec); si no hay, el centro de software
    if ruta.suffix == ".deb":
        orden = ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", "--allow-downgrades", str(ruta)]
    else:
        orden = ["dnf", "install", "-y", str(ruta)]
    if not shutil.which("pkexec"):
        plataforma.abrir(str(ruta))
        raise ErrorActualizar("Te abro el paquete nuevo: pulsa «Instalar» o «Actualizar» y luego vuelve a abrir Jarvis.")
    resultado = subprocess.run(["pkexec", *orden], capture_output=True, text=True)
    if resultado.returncode != 0:
        if resultado.returncode in (126, 127):  # ha cancelado la contraseña
            raise ErrorActualizar("No se ha actualizado: hace falta tu contraseña.")
        raise ErrorActualizar(f"apt/dnf ha fallado: {(resultado.stderr or resultado.stdout).strip()[-300:]}")
    ruta.unlink(missing_ok=True)
    guion = f"while kill -0 {pid} 2>/dev/null; do sleep 0.5; done; exec {shlex.quote(sys.executable)}"
    _lanzar_aparte(["/bin/sh", "-c", guion])
    return "cerrar"
