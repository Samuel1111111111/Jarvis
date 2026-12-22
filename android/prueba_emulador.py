"""Prueba la app en un emulador ya encendido (la llama .github/workflows/prueba-android.yml).

Uso: python3 android/prueba_emulador.py <api>, con ahora.apk (la de este código) y vieja.apk (la misma, como 1.0.0).
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

APP = "es.jarvis.movil"
API = int(sys.argv[1])
fallos = []
os.makedirs("pantallas", exist_ok=True)


def adb(*orden: str, malo_ok: bool = True) -> str:
    try:
        r = subprocess.run(["adb", *orden], capture_output=True, text=True, errors="replace", timeout=60)
    except subprocess.TimeoutExpired:
        print("     (adb no contesta:", *orden, ")", flush=True)
        return ""
    if r.returncode and not malo_ok:
        raise SystemExit(f"adb {orden}: {r.stdout} {r.stderr}")
    if "no devices" in r.stderr or "device offline" in r.stderr:
        print("Se ha caído el emulador (no la app).", flush=True)
        sys.exit(3)
    return (r.stdout + r.stderr).replace("\r", "")


def ver(nombre: str, bien: bool, detalle: object = "") -> None:
    print(("OK   " if bien else "MAL  ") + nombre, detalle, flush=True)
    if not bien:
        fallos.append(nombre)
        print("     en pantalla:", re.findall(r'text="([^"]+)"', pantalla())[:25], flush=True)


def esperar(que, segundos: float = 30):
    fin = time.time() + segundos
    while time.time() < fin:
        if r := que():
            return r
        time.sleep(1)
    return que()


def version() -> str:
    m = re.search(r"versionName=(\S+)", adb("shell", "dumpsys", "package", APP))
    return m.group(1) if m else ""


def instalada_el() -> str:
    m = re.search(r"firstInstallTime=(.+)", adb("shell", "dumpsys", "package", APP))
    return m.group(1).strip() if m else ""


def pantalla() -> str:
    for _ in range(3):
        adb("shell", "uiautomator", "dump", "/sdcard/v.xml")
        x = adb("shell", "cat", "/sdcard/v.xml")
        if "<hierarchy" in x:
            return x
        time.sleep(1)
    return ""


def foto(nombre: str) -> None:
    with open(f"pantallas/{nombre}.png", "wb") as f:
        f.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout)


def cierres() -> list[str]:
    return re.findall(r"FATAL EXCEPTION[\s\S]{0,900}", adb("logcat", "-d", "-t", "300", "AndroidRuntime:E", "*:S"))[:1]


def tocar(texto: str) -> bool:
    m = re.search(r'<node[^>]*(?:text|content-desc)="(?:' + texto + r')"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', pantalla())
    if not m:
        return False
    a, b, c, d = map(int, m.groups())
    adb("shell", "input", "tap", str((a + c) // 2), str((b + d) // 2))
    return True


def abrir() -> None:
    adb("shell", "am", "start", "-W", "-n", f"{APP}/.MainActivity")
    time.sleep(3)


def escribir(orden: str) -> None:
    tocar("O escr[^\"]*|Or type[^\"]*") or adb("shell", "input", "tap", "400", "2100")
    time.sleep(2)
    adb("shell", "input", "text", orden.replace(" ", "%s"))
    adb("shell", "input", "keyevent", "66")
    time.sleep(3)


with open("VERSION", encoding="utf-8") as f:
    ESTA = f.read().strip()
peticion = urllib.request.Request("https://api.github.com/repos/Samuel1111111111/Jarvis/releases/latest")
if os.environ.get("GH_TOKEN"):
    peticion.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
publicada = json.load(urllib.request.urlopen(peticion, timeout=30))
PUBLICADA = publicada["tag_name"].lstrip("v")
enlace = next(a["browser_download_url"] for a in publicada["assets"] if a["name"] == "Jarvis-Android.apk")
urllib.request.urlretrieve(enlace, "publicada.apk")
adb("shell", "settings", "put", "global", "window_animation_scale", "0")
adb("shell", "settings", "put", "global", "hide_error_dialogs", "1")
adb("shell", "input", "keyevent", "82")
esperar(lambda: "<hierarchy" in pantalla() and "isn't responding" not in pantalla(), 60)

# 1. La de ahora, encima de la publicada, sin borrar nada
adb("install", "publicada.apk", malo_ok=False)
antes = instalada_el()
abrir()
salida = adb("install", "-r", "ahora.apk")
ver("se instala encima de la publicada", "Success" in salida and version() == ESTA and instalada_el() == antes, salida.strip())

# 2. Obedece sin IA
adb("shell", "pm", "grant", APP, "android.permission.RECORD_AUDIO")
adb("logcat", "-c")
abrir()
foto("1-abierta")
ingles = 'text="Tap the orb' in pantalla()
for orden, sale in ([("say Dario is annoying", "Dario is annoying."), ("what is 25 times 4", "100."), ("battery", "You have"),
                     ("set the volume to 40", "Volume at 40%")] if ingles else
                    [("di Dario pesado", "Dario pesado."), ("cuanto es 25 por 4", "100."), ("bateria", "Te queda un"),
                     ("pon el volumen al 40", "Volumen al 40 %")]):
    escribir(orden)
    ver(f"«{orden}»", bool(esperar(lambda: f'text="{sale}' in pantalla(), 15)))
foto("2-ordenes")
ver("no se cierra", not (c := cierres()), c)

# 3. Una vieja se actualiza a la publicada
adb("uninstall", APP)
adb("install", "vieja.apk", malo_ok=False)
adb("logcat", "-c")
antes = instalada_el()
abrir()
hay = esperar(lambda: PUBLICADA in pantalla(), 40)
foto("3-aviso")
ver("avisa de la versión nueva", bool(hay))

ver("sin permiso no se instala sola", version() == "1.0.0")
tocar(f'[^"]*{re.escape(PUBLICADA)}[^"]*')
en_ajustes = esperar(lambda: re.search(r"Allow from this source|Permitir", pantalla()) and "com.android.settings" in pantalla(), 20)
foto("4-permiso")
ver("abre el permiso de Android", bool(en_ajustes))
adb("shell", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")

adb("shell", "input", "keyevent", "4")  # vuelve a Jarvis, que sigue con lo que estaba
abrir()
if API < 31:  # Android pregunta: se confirma
    ver("Android pregunta", bool(esperar(lambda: re.search(r"packageinstaller", pantalla()), 40)))
    foto("5-confirmar")
    esperar(lambda: tocar("(?i:update|install|actualizar|instalar)") and esperar(lambda: version() == PUBLICADA, 10), 40)
nueva = esperar(lambda: version() == PUBLICADA, 60)
foto("6-despues")
ver("se actualiza a la publicada, encima", bool(nueva) and instalada_el() == antes, version())
ver("sin cerrarse mal", not (c := cierres()), c)

# 4. Y del todo sola: otra vieja, con el permiso ya dado, al darle a Inicio (Android 12 o más)
if API >= 31:
    adb("uninstall", APP)
    time.sleep(40)  # Android no deja dos actualizaciones sin preguntar en menos de 30 s
    adb("install", "vieja.apk", malo_ok=False)
    adb("shell", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")
    antes = instalada_el()
    abrir()
    ver("dice que se pone sola", bool(esperar(lambda: re.search(r"installs itself|pone sola", pantalla()), 40)))
    foto("7-sola")
    time.sleep(3)
    ver("mientras la usas, no", version() == "1.0.0", version())
    adb("shell", "input", "keyevent", "3")
    ver("al salir se actualiza sola", bool(esperar(lambda: version() == PUBLICADA, 60)) and instalada_el() == antes, version())
    foto("8-sola-despues")

if fallos:
    print(adb("logcat", "-d", "-t", "60", "AndroidRuntime:E", "Jarvis:*", "PackageInstaller:*", "PackageInstallerSession:*", "*:S")[-6000:])
sys.exit(f"FALLOS: {fallos}" if fallos else None)
