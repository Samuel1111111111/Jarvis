"""
Herramientas de internet para las IAs que no traen las suyas (ChatGPT, Gemini, Ollama):
buscar en la web y leer páginas como texto, sin abrir el navegador.

Es un servidor MCP que Jarvis arranca solo. No se ejecuta a mano.
Buscar usa Brave Search si hay clave (BRAVE_API_KEY) y, si no, DuckDuckGo (gratis, sin clave).
"""

import json
import os
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser

from mcp.server.mcpserver import MCPServer

TROZO = 6000  # caracteres por lectura: lo justo para no gastar de más
NAVEGADOR = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"

INGLES = os.environ.get("JARVIS_IDIOMA", "").startswith("en")  # lo pone herramientas.py
IDIOMA_WEB = "en-US,en;q=0.9" if INGLES else "es-ES,es;q=0.9"

servidor = MCPServer("web", instructions="Buscar en internet y leer páginas como texto.")


class _ATexto(HTMLParser):
    """Saca el texto legible de una página: sin scripts, estilos, menús ni pies."""

    SALTAR = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "iframe", "template"}
    BLOQUES = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "table"}

    def __init__(self, saltar: set[str] | None = None):
        self.SALTAR = self.SALTAR if saltar is None else saltar
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []
        self.titulo = ""
        self._saltando = 0
        self._en_titulo = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SALTAR:
            self._saltando += 1
        elif tag == "title":
            self._en_titulo = not self._saltando and not self.titulo  # no el de un dibujo (<svg><title>)
        elif tag in self.BLOQUES:
            self.partes.append("\n")
        if tag in ("h1", "h2", "h3") and not self._saltando:
            self.partes.append("# ")

    def handle_endtag(self, tag):
        if tag in self.SALTAR and self._saltando:
            self._saltando -= 1
        elif tag == "title":
            self._en_titulo = False
        elif tag in self.BLOQUES:
            self.partes.append("\n")

    def handle_data(self, data):
        if self._en_titulo and not self._saltando:
            self.titulo += data
        elif not self._saltando:
            self.partes.append(data)

    def texto(self) -> str:
        t = "".join(self.partes)
        t = re.sub(r"[ \t\r\f\v]+", " ", t)
        t = re.sub(r"\n\s*\n+", "\n\n", t)
        return "\n".join(linea.strip() for linea in t.splitlines()).strip()


def _descargar(url: str, cabeceras: dict | None = None, limite: int = 3_000_000) -> tuple[bytes, str]:
    peticion = urllib.request.Request(url, headers={"User-Agent": NAVEGADOR, "Accept-Language": IDIOMA_WEB,
                                                    **(cabeceras or {})})
    with urllib.request.urlopen(peticion, timeout=20) as r:
        return r.read(limite), r.headers.get("Content-Type", "")


def _descodificar(datos: bytes, tipo: str) -> str:
    """Con la codificación que diga el servidor o la propia página (muchas webs antiguas no son UTF-8)."""
    dichas = [re.search(r"charset=[\"']?([\w-]+)", tipo),
              re.search(r"<meta[^>]+charset=[\"']?([\w-]+)|<\?xml[^>]+encoding=[\"']([\w-]+)",
                        datos[:4000].decode("ascii", errors="replace"), re.I)]
    for m in dichas:
        if m:
            try:
                return datos.decode(next(g for g in m.groups() if g), errors="replace")
            except LookupError:  # una codificación que no existe
                continue
    try:
        return datos.decode("utf-8")
    except UnicodeDecodeError as e:
        return datos.decode("utf-8" if e.start > len(datos) - 4 else "cp1252", errors="replace")


@servidor.tool(structured_output=False)
def leer_web(url: str, desde: int = 0) -> str:
    """
    Lee una página web y devuelve su texto (sin abrir el navegador; no sirve para webs con sesión iniciada
    como el Moodle o Gmail: para esas usa el navegador). Si es larga, vuelve a llamar con desde=<número que indique>.
    """
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        datos, tipo = _descargar(url)
    except Exception as e:
        return f"Error: no he podido abrir {url} ({e})."
    if "pdf" in tipo:
        return "Es un PDF: descárgalo con el navegador y léelo con leer_archivo."
    html = _descodificar(datos, tipo)
    if "html" not in tipo and "<html" not in html[:2000].lower():
        texto, titulo = html, ""
    else:
        lector = _ATexto()
        lector.feed(html)
        texto, titulo = lector.texto(), lector.titulo.strip()
        if len(texto) < 200:  # hay webs con todo dentro de un formulario o de la cabecera
            lector = _ATexto(_ATexto.SALTAR - {"form", "header", "nav", "footer"})
            lector.feed(html)
            texto = lector.texto()
    trozo = texto[desde:desde + TROZO]
    cabecera = f"Título: {titulo}\n" if titulo and not desde else ""
    sigue = (f"\n\n(Sigue: llama otra vez con desde={desde + TROZO}. Total {len(texto)} caracteres.)"
             if len(texto) > desde + TROZO else "")
    return cabecera + (trozo or "(La página no tiene texto legible: puede que necesite el navegador.)") + sigue


def _brave(consulta: str, cuantos: int) -> list[dict]:
    url = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode(
        {"q": consulta, "count": cuantos, "search_lang": "en" if INGLES else "es"})
    datos, _ = _descargar(url, {"Accept": "application/json", "X-Subscription-Token": os.environ["BRAVE_API_KEY"]})
    return [{"titulo": r.get("title", ""), "url": r.get("url", ""), "resumen": re.sub("<[^>]+>", "", r.get("description", ""))}
            for r in json.loads(datos).get("web", {}).get("results", [])[:cuantos]]


def _duckduckgo(consulta: str, cuantos: int) -> list[dict]:
    from ddgs import DDGS

    return [{"titulo": r.get("title", ""), "url": r.get("href", ""), "resumen": r.get("body", "")}
            for r in DDGS().text(consulta, max_results=cuantos, region="us-en" if INGLES else "es-es")]


@servidor.tool(structured_output=False)
def buscar_web(consulta: str, cuantos: int = 5) -> str:
    """Busca en internet (noticias, el tiempo, resultados, datos actuales…). Devuelve títulos, direcciones y
    resúmenes; si hace falta más detalle, lee una con leer_web."""
    cuantos = max(1, min(int(cuantos), 10))
    try:
        resultados = _brave(consulta, cuantos) if os.environ.get("BRAVE_API_KEY") else _duckduckgo(consulta, cuantos)
    except Exception as e:
        return f"Error al buscar: {e}"
    if not resultados:
        return "Sin resultados."
    return "\n\n".join(f"{i}. {r['titulo']}\n{r['url']}\n{r['resumen']}" for i, r in enumerate(resultados, 1))


if __name__ == "__main__":
    servidor.run()
