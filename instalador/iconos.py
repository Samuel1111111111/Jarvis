"""Los iconos de la app de Mac (.icns) y de Linux (.png), con el mismo logo que el de Windows (dibujar_logo.py).

Uso: python instalador/iconos.py   (los deja en build/)
"""

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageFilter

import dibujar_logo

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI.parent / "build"


@lru_cache(maxsize=1)
def _logo() -> Image.Image:
    return dibujar_logo.dibujar(1024)


def icono_grande(lado: int) -> Image.Image:
    """El logo, con su fondo oscuro redondeado (Linux, la ventana)."""
    return _logo().resize((lado, lado), Image.LANCZOS)


def con_fondo(lado: int = 1024) -> Image.Image:
    """Como los iconos de macOS: el logo un poco más pequeño, con aire alrededor y una sombra suave."""
    icono = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    interior = round(lado * 0.86)
    logo = icono_grande(interior)
    sombra = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    hueco = (lado - interior) // 2
    alfa = logo.getchannel("A").point(lambda v: v * 110 // 255)
    sombra.paste((0, 0, 0, 255), (hueco, hueco + lado // 60), alfa)
    icono.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(lado // 50)))
    icono.alpha_composite(logo, (hueco, hueco))
    return icono


if __name__ == "__main__":
    SALIDA.mkdir(exist_ok=True)
    con_fondo(1024).save(SALIDA / "jarvis.icns")
    con_fondo(512).save(SALIDA / "jarvis-mac.png")
    icono_grande(256).save(SALIDA / "jarvis.png")
    print("Iconos en", SALIDA)
