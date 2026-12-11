"""El logo de Jarvis (instalador/jarvis.ico): el núcleo de la pantalla, una esfera de puntos de luz con anillos,
sobre un cuadrado oscuro redondeado para que se vea en barras de tareas claras y oscuras.

Uso: python instalador/dibujar_logo.py   (rehace jarvis.ico; luego iconos.py saca los de Mac y Linux)
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
CIAN = (80, 220, 255)
CIAN_CLARO = (190, 245, 255)


def _brillo(lado: int, centro: tuple[float, float], radio: float, color, alfa: int) -> Image.Image:
    capa = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    x, y = centro
    ImageDraw.Draw(capa).ellipse((x - radio, y - radio, x + radio, y + radio), fill=(*color, alfa))
    return capa.filter(ImageFilter.GaussianBlur(radio * 0.45))


def _fondo(lado: int) -> Image.Image:
    """Cuadrado redondeado azul noche, un poco más claro arriba, con un borde cian fino."""
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    margen, radio = round(lado * 0.04), round(lado * 0.22)
    degradado = Image.new("RGBA", (lado, lado))
    d = ImageDraw.Draw(degradado)
    for y in range(lado):
        t = y / lado
        d.line([(0, y), (lado, y)], fill=(round(10 - 6 * t), round(28 - 16 * t), round(48 - 24 * t), 255))
    mascara = Image.new("L", (lado, lado), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((margen, margen, lado - margen, lado - margen), radio, fill=255)
    img.paste(degradado, (0, 0), mascara)
    ImageDraw.Draw(img).rounded_rectangle((margen, margen, lado - margen, lado - margen), radio,
                                          outline=(*CIAN, 120), width=max(1, lado // 128))
    return img


def _anillo(lado: int, c: float, r: float, inclinacion: float, giro: float, ancho: int, alfa: int) -> Image.Image:
    """Una elipse (un anillo visto en 3D) girada; la mitad de delante más brillante."""
    capa = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    puntos = []
    for i in range(361):
        a = math.radians(i)
        x, y, z = r * math.cos(a), r * math.sin(a) * math.cos(inclinacion), r * math.sin(a) * math.sin(inclinacion)
        xg = x * math.cos(giro) - y * math.sin(giro)
        yg = x * math.sin(giro) + y * math.cos(giro)
        puntos.append((c + xg, c + yg, z))
    for (x1, y1, z1), (x2, y2, _) in zip(puntos, puntos[1:]):
        delante = z1 < 0
        d.line([(x1, y1), (x2, y2)], fill=(*CIAN, alfa if delante else alfa // 3), width=ancho)
    return capa


def dibujar(lado: int = 1024) -> Image.Image:
    img = _fondo(lado)
    c, r = lado / 2, lado * 0.30
    img.alpha_composite(_brillo(lado, (c, c), r * 1.15, (0, 140, 220), 90))
    # La esfera: puntos repartidos (Fibonacci), más grandes y brillantes los de delante
    capa = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    n, oro = 340, math.pi * (3 - math.sqrt(5))
    inclina = math.radians(18)
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        rr = math.sqrt(1 - y * y)
        x, z = math.cos(oro * i) * rr, math.sin(oro * i) * rr
        y, z = y * math.cos(inclina) - z * math.sin(inclina), y * math.sin(inclina) + z * math.cos(inclina)
        cerca = (z + 1) / 2  # 1 = delante
        px, py = c + x * r, c - y * r
        t = lado * (0.0045 + 0.006 * cerca)
        color = tuple(round(a + (b - a) * cerca) for a, b in zip(CIAN, CIAN_CLARO))
        d.ellipse((px - t, py - t, px + t, py + t), fill=(*color, round(70 + 185 * cerca)))
    img.alpha_composite(capa)
    # Anillos inclinados alrededor
    img.alpha_composite(_anillo(lado, c, r * 1.32, math.radians(72), math.radians(-24), max(2, lado // 90), 235))
    img.alpha_composite(_anillo(lado, c, r * 1.18, math.radians(68), math.radians(38), max(2, lado // 150), 170))
    # El núcleo: un punto blanco con halo
    img.alpha_composite(_brillo(lado, (c, c), r * 0.42, CIAN, 200))
    img.alpha_composite(_brillo(lado, (c, c), r * 0.16, (255, 255, 255), 255))
    nucleo = r * 0.09
    ImageDraw.Draw(img).ellipse((c - nucleo, c - nucleo, c + nucleo, c + nucleo), fill=(255, 255, 255, 255))
    return img


def pequeno(lado: int) -> Image.Image:
    """Para 16-32 px los puntos no se ven: fondo, un aro y el núcleo, que se reconozca."""
    escala = 16
    grande = lado * escala
    img = _fondo(grande)
    c, r = grande / 2, grande * 0.30
    img.alpha_composite(_brillo(grande, (c, c), r * 1.1, (0, 150, 230), 150))
    d = ImageDraw.Draw(img)
    ancho = round(grande * 0.085)
    d.ellipse((c - r, c - r, c + r, c + r), outline=(*CIAN, 255), width=ancho)
    img.alpha_composite(_brillo(grande, (c, c), r * 0.55, (255, 255, 255), 255))
    nucleo = r * 0.32
    d = ImageDraw.Draw(img)
    d.ellipse((c - nucleo, c - nucleo, c + nucleo, c + nucleo), fill=(235, 252, 255, 255))
    return img.resize((lado, lado), Image.LANCZOS)


if __name__ == "__main__":
    grande = dibujar(1024)
    tamanos = [16, 24, 32, 48, 64, 128, 256]
    imagenes = [pequeno(t) if t <= 32 else grande.resize((t, t), Image.LANCZOS) for t in tamanos]
    imagenes[-1].save(AQUI / "jarvis.ico", sizes=[(t, t) for t in tamanos], append_images=imagenes[:-1])
    grande.save(AQUI.parent / "build" / "logo-1024.png") if (AQUI.parent / "build").is_dir() else None
    print("Logo nuevo en", AQUI / "jarvis.ico")
