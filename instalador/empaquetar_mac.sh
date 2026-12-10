#!/usr/bin/env bash
# Hace dist/Jarvis-Mac.dmg a partir de la app ya montada por PyInstaller (dist/Jarvis.app).
# Al abrir el .dmg sale Jarvis y un acceso a Aplicaciones: se arrastra uno encima del otro.
#
# Uso (en un Mac, desde la carpeta de Jarvis):
#   python instalador/iconos.py
#   pyinstaller --noconfirm --distpath dist --workpath build/pyi instalador/jarvis.spec
#   bash instalador/empaquetar_mac.sh [nombre.dmg]
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"
SALIDA="dist/${1:-Jarvis-Mac.dmg}"
[ -d dist/Jarvis.app ] || { echo "Falta dist/Jarvis.app: primero pyinstaller instalador/jarvis.spec" >&2; exit 1; }

# Sin firma de Apple (cuesta 99 $/año): firma «ad hoc», que es lo mínimo para que se abra en los Mac con chip M
codesign --force --deep --sign - dist/Jarvis.app

CARPETA="$(mktemp -d)"
cp -R dist/Jarvis.app "$CARPETA/"
ln -s /Applications "$CARPETA/Aplicaciones"
rm -f "$SALIDA"
hdiutil create -volname "Jarvis" -srcfolder "$CARPETA" -fs HFS+ -format UDZO -imagekey zlib-level=9 -ov "$SALIDA"
rm -rf "$CARPETA"
ls -lh "$SALIDA"
