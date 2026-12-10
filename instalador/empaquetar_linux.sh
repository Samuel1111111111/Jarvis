#!/usr/bin/env bash
# Hace los paquetes de Linux a partir de la app ya montada por PyInstaller (dist/jarvis):
#   dist/Jarvis-Ubuntu.deb  -> Ubuntu, Debian, Linux Mint, Pop!_OS...
#   dist/Jarvis-Fedora.rpm  -> Fedora (y openSUSE, aunque ahí no está probada)
#
# Uso (desde la carpeta de Jarvis):
#   python instalador/iconos.py
#   pyinstaller --noconfirm --distpath dist --workpath build/pyi instalador/jarvis.spec
#   bash instalador/empaquetar_linux.sh
# Necesita dpkg-deb y rpmbuild (en Ubuntu: sudo apt install rpm).
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"
VERSION="$(tr -d '[:space:]' < VERSION)"
PAQUETE="jarvis-asistente"
DESTINO="/opt/$PAQUETE"
APP="dist/jarvis"
[ -x "$APP/jarvis" ] || { echo "Falta $APP: primero pyinstaller instalador/jarvis.spec" >&2; exit 1; }
[ -f build/jarvis.png ] || { echo "Falta build/jarvis.png: primero python instalador/iconos.py" >&2; exit 1; }

DESCRIPCION_CORTA="Asistente de voz en castellano y catalán"
DESCRIPCION_LARGA="Dile «Jarvis» y lo que necesites: abre programas y webs, controla el ordenador, dicta textos y responde con IA (Claude, ChatGPT, Gemini, Groq u Ollama)."

# --- Lo que va dentro, igual en los dos paquetes -----------------------------------------------------------
raiz_paquete() {  # $1 = carpeta donde montar /opt, /usr/bin, /usr/share...
    local r="$1"
    mkdir -p "$r$DESTINO" "$r/usr/bin" "$r/usr/share/applications" "$r/usr/share/icons/hicolor/256x256/apps"
    cp -a "$APP/." "$r$DESTINO/"
    ln -sf "$DESTINO/jarvis" "$r/usr/bin/jarvis"
    cp build/jarvis.png "$r/usr/share/icons/hicolor/256x256/apps/jarvis.png"
    cat > "$r/usr/share/applications/jarvis.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Jarvis
GenericName=Asistente de voz
Comment=$DESCRIPCION_CORTA
Exec=$DESTINO/jarvis
Icon=jarvis
Terminal=false
Categories=Utility;Accessibility;
Keywords=voz;asistente;ia;claude;dictado;veu;assistent;
StartupWMClass=jarvis
EOF
}

# --- Ubuntu / Debian (.deb) ----------------------------------------------------------------------------------
paquete_deb() {
    local r
    r="$(mktemp -d)"
    raiz_paquete "$r"
    mkdir -p "$r/DEBIAN"
    local tamano
    tamano="$(du -sk "$r" | cut -f1)"
    cat > "$r/DEBIAN/control" <<EOF
Package: $PAQUETE
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Maintainer: Jarvis <noreply@github.com>
Homepage: https://github.com/Samuel1111111111/Jarvis
Installed-Size: $tamano
Depends: libportaudio2, libasound2t64 | libasound2, libnss3, libegl1, libgl1, libfontconfig1, libdbus-1-3,
 libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0,
 libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1, libxcomposite1, libxdamage1, libxrandr2,
 libxtst6, libxkbfile1
Recommends: xclip, wl-clipboard, wmctrl, playerctl, libespeak-ng1
Description: $DESCRIPCION_CORTA
 $DESCRIPCION_LARGA
EOF
    chmod -R u+rwX,go+rX,go-w "$r"
    dpkg-deb --root-owner-group -Zxz --build "$r" dist/Jarvis-Ubuntu.deb
    rm -rf "$r"
}

# --- Fedora (.rpm) -------------------------------------------------------------------------------------------
paquete_rpm() {
    local arbol r
    arbol="$(mktemp -d)"
    r="$arbol/raiz"
    raiz_paquete "$r"
    mkdir -p "$arbol/SPECS"
    cat > "$arbol/SPECS/jarvis.spec" <<EOF
Name:           $PAQUETE
Version:        $VERSION
Release:        1
Summary:        $DESCRIPCION_CORTA
License:        MIT
URL:            https://github.com/Samuel1111111111/Jarvis
BuildArch:      x86_64
# La app ya lleva Python y sus librerías dentro: no hay que buscarle dependencias ni tocar sus archivos
AutoReqProv:    no
%global debug_package %{nil}
%global __os_install_post %{nil}
%global _build_id_links none
Requires:       portaudio, alsa-lib, nss, mesa-libEGL, mesa-libGL, fontconfig, dbus-libs, libxkbcommon-x11
Requires:       xcb-util-cursor, xcb-util-wm, xcb-util-image, xcb-util-keysyms, xcb-util-renderutil
Requires:       libXcomposite, libXdamage, libXrandr, libXtst, libxkbfile
Recommends:     xclip, wl-clipboard, wmctrl, playerctl, espeak-ng

%description
$DESCRIPCION_LARGA

%install
mkdir -p %{buildroot}
cp -a $r/. %{buildroot}/

%files
$DESTINO
/usr/bin/jarvis
/usr/share/applications/jarvis.desktop
/usr/share/icons/hicolor/256x256/apps/jarvis.png
EOF
    rpmbuild --quiet -bb --define "_topdir $arbol" --define "_binary_payload w6T.xzdio" "$arbol/SPECS/jarvis.spec"
    cp "$arbol"/RPMS/x86_64/*.rpm dist/Jarvis-Fedora.rpm
    rm -rf "$arbol"
}

case "${1:-todo}" in
    deb) paquete_deb ;;
    rpm) paquete_rpm ;;
    *) paquete_deb; paquete_rpm ;;
esac
ls -lh dist/Jarvis-*.deb dist/Jarvis-*.rpm 2>/dev/null || true
