# La app de Mac (Jarvis.app) y la de Linux (carpeta «jarvis», que va dentro del .deb y del .rpm), con PyInstaller.
# Llevan Python y todo lo necesario dentro: no hay que instalar nada más.
#
#   pip install -r instalador/requisitos-app.txt && pip install --no-deps openwakeword==0.4.0
#   python instalador/iconos.py
#   pyinstaller --noconfirm instalador/jarvis.spec
#
# Lo construye GitHub Actions (.github/workflows/instalador.yml) en un Mac y en un Ubuntu.
# En Windows no se usa: allí va el instalador de Inno Setup (instalador/jarvis.iss).

import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

RAIZ = Path(SPECPATH).parent  # noqa: F821 (lo pone PyInstaller)
ES_MAC = sys.platform == "darwin"
VERSION = (RAIZ / "VERSION").read_text().strip()

datos = [(str(RAIZ / "ui"), "ui"), (str(RAIZ / "diccionarios"), "diccionarios"), (str(RAIZ / "modelos"), "modelos"), (str(RAIZ / "config.json"), "."),
         (str(RAIZ / "VERSION"), ".")]
for paquete in ("openwakeword", "faster_whisper", "speech_recognition", "webview", "edge_tts", "certifi"):
    datos += collect_data_files(paquete)

binarios = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("onnxruntime")

ocultos = [
    "escritorio_mcp", "web_mcp",  # las herramientas de la IA: se arrancan con «Jarvis --servidor …»
    "pyttsx3.drivers", "pyttsx3.drivers.nsss" if ES_MAC else "pyttsx3.drivers.espeak",
    "pystray._darwin" if ES_MAC else "pystray._xorg",
    # pynput y pystray eligen el sistema al importarse (y sin pantalla no se pueden importar): a mano
    *(["pynput.keyboard._darwin", "pynput.mouse._darwin", "pynput._util.darwin"] if ES_MAC else
      ["pynput.keyboard._xorg", "pynput.mouse._xorg", "pynput._util.xorg", "pynput._util.xorg_keysyms"]),
    *collect_submodules("mcp", filter=lambda nombre: not nombre.startswith("mcp.cli")),
    *collect_submodules("webview.platforms"),
    *collect_submodules("mss"),  # elige cómo hacer capturas según el sistema al usarse
    "av", "scipy", "sklearn.linear_model", "sklearn.pipeline", "sklearn.preprocessing", "mouseinfo",  # los sustitutos
]

fuera = ["tkinter", "uiautomation", "torch", "PyQt5", "PySide2", "PySide6", "IPython", "matplotlib", "pytest"]
if not ES_MAC:
    fuera.append("gi")  # en Linux la ventana va con Qt, que va dentro (GTK depende de la versión del sistema)

a = Analysis(  # noqa: F821
    [str(RAIZ / "jarvis.py")],
    # instalador/sustitutos va delante: sus librerías vacías ocupan el sitio de PyAV, SciPy y scikit-learn
    pathex=[str(RAIZ / "instalador" / "sustitutos"), str(RAIZ)],
    binaries=binarios,
    datas=datos,
    hiddenimports=ocultos,
    excludes=fuera,
)

# Lo que no se usa y pesa mucho: fuera (la app pasa de 1,1 GB a menos de la mitad)
import re  # noqa: E402

SOBRA = re.compile(
    r"Qt6Quick3D|Qt6QuickControls2|Qt6QuickDialogs|Qt6QuickTemplates2|Qt6QuickParticles|Qt6QuickShapes|"
    r"Qt6Multimedia|Qt6ShaderTools|Qt6Pdf|Qt6Sql|Qt6Test|Qt6Designer|Qt6Charts|Qt6DataVisualization|Qt6Sensors|"
    r"Qt6Bluetooth|Qt6Nfc|Qt6SerialPort|Qt6RemoteObjects|Qt6TextToSpeech|Qt6SpatialAudio|Qt6Svg(?!.*Core)|"
    r"Qt6Lottie|Qt6Graphs|Qt6Scxml|Qt6StateMachine|Qt6VirtualKeyboard|Qt6Location|"
    r"Qt6/qml/|Qt6/plugins/platformthemes/libqgtk3|Qt6/plugins/printsupport|"
    r"libgtk-3|libgdk-3|libgdk_pixbuf|libatk|libcairo-gobject|libpango|"
    r"pocketsphinx-data|flac-win32|flac-mac|flac-linux-x86$|hf_xet"
    + (r"|flac-linux" if ES_MAC else ""))
# De las traducciones del navegador de la ventana, solo castellano, catalán e inglés
IDIOMA_QT = re.compile(r"qtwebengine_locales/(?!es\.pak|ca\.pak|en-US\.pak)|Qt6/translations/(?!qtwebengine_locales)")


def sirve(entrada) -> bool:
    ruta = entrada[0].replace(os.sep, "/")
    return not SOBRA.search(ruta) and not IDIOMA_QT.search(ruta)


a.binaries = [b for b in a.binaries if sirve(b)]
a.datas = [d for d in a.datas if sirve(d)]

if not ES_MAC:
    # El sonido y el micrófono, con las librerías del sistema (ALSA/PulseAudio/PipeWire de esa distribución):
    # las de Ubuntu no encontrarían los complementos de audio de Fedora
    del_sistema = ("libasound.so", "libportaudio.so", "libjack.so", "libpulse.so", "libpulse-simple.so")
    a.binaries = [b for b in a.binaries if not os.path.basename(b[0]).startswith(del_sistema)]

pyz = PYZ(a.pure)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Jarvis" if ES_MAC else "jarvis",
    console=False,
    icon=str(RAIZ / "build" / ("jarvis.icns" if ES_MAC else "jarvis.png")),
)

coll = COLLECT(exe, a.binaries, a.datas, name="Jarvis" if ES_MAC else "jarvis")  # noqa: F821

if ES_MAC:
    app = BUNDLE(  # noqa: F821
        coll,
        name="Jarvis.app",
        icon=str(RAIZ / "build" / "jarvis.icns"),
        bundle_identifier="io.github.jarvis-asistente",
        version=VERSION,
        info_plist={
            "CFBundleName": "Jarvis",
            "CFBundleDisplayName": "Jarvis",
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "LSMinimumSystemVersion": "11.0",
            "LSApplicationCategoryType": "public.app-category.productivity",
            "NSHighResolutionCapable": True,
            "NSMicrophoneUsageDescription": "Jarvis te escucha para atender lo que le pides por voz.",
            "NSAppleEventsUsageDescription": "Jarvis controla otras apps (música, Chrome, el sistema) cuando se lo pides.",
            "NSSpeechRecognitionUsageDescription": "Jarvis pasa tu voz a texto para entender lo que le pides.",
        },
    )
