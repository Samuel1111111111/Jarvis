"""Los iconos de la app de Mac (.icns) y de Linux (.png) a partir del de Windows (jarvis.ico).

Uso: python instalador/iconos.py   (los deja en build/)
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI.parent / "build"


def icono_grande(lado: int) -> Image.Image:
    ico = Image.open(AQUI / "jarvis.ico")
    ico.size = max(ico.info["sizes"])
    ico.load()
    return ico.convert("RGBA").resize((lado, lado), Image.LANCZOS)


def con_fondo(lado: int = 1024) -> Image.Image:
    """Como los iconos de macOS: un cuadrado redondeado (oscuro, como la ventana) con el núcleo dentro."""
    fondo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    margen, radio = round(lado * 0.1), round(lado * 0.18)
    sombra = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle((margen, margen + lado // 60, lado - margen, lado - margen + lado // 60),
                                            radio, fill=(0, 0, 0, 110))
    fondo.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(lado // 50)))
    ImageDraw.Draw(fondo).rounded_rectangle((margen, margen, lado - margen, lado - margen), radio, fill=(3, 10, 18, 255))
    nucleo = icono_grande(round(lado * 0.68))
    fondo.alpha_composite(nucleo, ((lado - nucleo.width) // 2, (lado - nucleo.height) // 2))
    return fondo


if __name__ == "__main__":
    SALIDA.mkdir(exist_ok=True)
    con_fondo(1024).save(SALIDA / "jarvis.icns")
    con_fondo(512).save(SALIDA / "jarvis-mac.png")
    icono_grande(256).save(SALIDA / "jarvis.png")
    print("Iconos en", SALIDA)
