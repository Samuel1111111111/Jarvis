"""El enrutador: cada pregunta, a la IA más barata que pueda con ella (idea de OpenJarvis, de Stanford).

1. Se puntúa con reglas, sin gastar IA, lo difícil que es la pregunta y si necesita herramientas
   (navegador, PC, archivos) o datos de actualidad.
2. Lo fácil y sin herramientas lo contesta la IA de tu PC (Ollama), gratis, si la has activado.
3. Lo demás va a tu IA principal. Con Claude o ChatGPT con tu plan, el modelo y el esfuerzo se eligen según la
   dificultad (nunca más caros que los que has puesto en los ajustes): así el límite de tu plan dura mucho más.
Las dos IAs comparten lo último que se ha hablado, para que la conversación siga aunque cambie quién contesta.
"""

import json
import re
import time
import urllib.request

import cerebros
from ajustes import normalizar

# ---------- ¿Lo difícil que es? ----------

_HERRAMIENTAS = re.compile(
    r"\b(?:abre|abrir|abreme|entra|busca|buscame|buscar|mira|mirame|revisa|descarga|descargame|navega|"
    r"pantalla|clic|click|pulsa|escribe en|rellena|envia|enviale|manda|mandale|correo|email|gmail|moodle|"
    r"youtube|web|pagina|internet|google|archivo|archivos|carpeta|documento|pdf|descargas|escritorio|instala|"
    r"ejecuta|ventana|captura|chrome|navegador|whatsapp|calendario|agenda)\b")
_ACTUALIDAD = re.compile(
    r"\b(?:hoy|ahora mismo|actual|actualmente|ultimo|ultima|ultimos|ultimas|esta semana|este mes|manana|ayer|"
    r"tiempo hace|temperatura|clima|llueve|llovera|noticias|resultado|marcador|precio|cuesta|cuanto vale|"
    r"cotiza|bolsa|horario|partido|elecciones|20[2-9]\d)\b")
_DIFICIL = re.compile(
    r"\b(?:explica|explicame|por que|analiza|compara|diferencias?|ventajas|inconvenientes|demuestra|resuelve|"
    r"calcula|deriva|derivada|integral|ecuacion|ejercicio|problema|codigo|programa|programar|funcion|script|"
    r"java|python|javascript|sql|html|css|error|bug|depura|redacta|redactame|escribe un|escribeme|ensayo|"
    r"redaccion|resumen|resume|resumeme|traduce este|traduceme este|plan|estrategia|optimiza|disena|"
    r"paso a paso|razona|detalla|en profundidad)\b")
_CODIGO = re.compile(r"```|\bdef \w+\(|\bclass \w+|\bpublic static\b|[{};]\s*$|#include|=>|\bSELECT\b", re.M)
_PASOS = re.compile(r"\b(?:y luego|y despues|despues|primero|segundo|a continuacion|ademas|por ultimo)\b|^\s*\d+[.)]\s",
                    re.M)


def analizar(texto: str) -> dict:
    """{"nivel": "facil"|"normal"|"dificil", "herramientas": bool, "actualidad": bool}"""
    o = normalizar(texto)
    puntos = 0
    largo = len(o)
    puntos += 3 if largo > 400 else 2 if largo > 160 else 1 if largo > 70 else 0
    dificiles = len(_DIFICIL.findall(o))
    puntos += (2 if dificiles else 0) + (1 if dificiles > 1 else 0)
    puntos += 3 if _CODIGO.search(texto) else 0
    puntos += min(2, len(_PASOS.findall(o))) + (1 if texto.count("?") > 1 else 0)
    herramientas = bool(_HERRAMIENTAS.search(o))
    nivel = "facil" if puntos <= 1 else "normal" if puntos <= 3 else "dificil"
    if herramientas and nivel == "facil":
        nivel = "normal"  # manejar el navegador o el PC necesita un mínimo de cabeza
    return {"nivel": nivel, "herramientas": herramientas, "actualidad": bool(_ACTUALIDAD.search(o))}


# ---------- Modelo y esfuerzo según la dificultad ----------

_COSTE_CLAUDE = {"haiku": 0, "sonnet": 1, "opus": 2, "fable": 3}
_COSTE_ESFUERZO = {e: i for i, e in enumerate(cerebros.ESFUERZOS)}
_POR_NIVEL_CLAUDE = {"facil": ("sonnet", "low"), "normal": ("sonnet", "medium")}
_POR_NIVEL_ESFUERZO = {"facil": "low", "normal": "medium"}


def _mas_barato(a: str, b: str, coste: dict) -> str:
    """El más barato de los dos (si no se conoce alguno, el que puso el usuario)."""
    if a not in coste or b not in coste:
        return b
    return a if coste[a] <= coste[b] else b


def modelo_para(motor: str, nivel: str, modelo: str, esfuerzo: str) -> tuple[str, str]:
    """El modelo y el esfuerzo para ese nivel, sin pasar nunca de los que hay en los ajustes."""
    if nivel == "dificil":
        return modelo, esfuerzo
    if motor == "claude_code":
        m, e = _POR_NIVEL_CLAUDE[nivel]
        return _mas_barato(m, modelo, _COSTE_CLAUDE), _mas_barato(e, esfuerzo, _COSTE_ESFUERZO)
    if motor == "codex":
        return modelo, _mas_barato(_POR_NIVEL_ESFUERZO[nivel], esfuerzo, _COSTE_ESFUERZO)
    return modelo, esfuerzo


# ---------- La IA de tu PC ----------

def ollama_modelos(tiempo: float = 1.5) -> list[str] | None:
    """Los modelos descargados en Ollama, o None si Ollama no está abierto."""
    url = cerebros.MOTORES["ollama"]["url"].rsplit("/v1", 1)[0] + "/api/tags"
    try:
        with urllib.request.urlopen(url, timeout=tiempo) as r:
            return [m["name"] for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return None


def _modelo_descargado(buscado: str, modelos: list[str]) -> bool:
    nombres = set(modelos) | {m.removesuffix(":latest") for m in modelos}
    return buscado in nombres or f"{buscado}:latest" in nombres


class CerebroHibrido(cerebros.Cerebro):
    """Reparte cada pregunta entre la IA de tu PC y tu IA principal (y elige su modelo según la dificultad)."""

    MAX_RECIENTES = 6

    def __init__(self, config: dict, principal: cerebros.Cerebro, local: cerebros.Cerebro | None,
                 elegir_modelo: bool):
        super().__init__(config)
        self.principal, self.local, self.elegir_modelo = principal, local, elegir_modelo
        self.motor = config.get("motor", "claude_code")
        self.modelo_base = getattr(principal, "modelo", "")
        self.esfuerzo_base = getattr(principal, "esfuerzo", "")
        self.recientes: list[tuple[str, str]] = []  # (pregunta, respuesta) de las dos IAs
        self.sin_contar_al_principal: list[tuple[str, str]] = []  # lo que contestó la local desde la última vez
        self.ultima_ruta = ""  # «local», «sonnet · low»… (para el contador de ahorro)

    @property
    def modelo(self) -> str:
        return self.modelo_base

    def reiniciar(self) -> None:
        self.principal.nuevo_chat()
        if self.local is not None:
            self.local.reiniciar()
        self.recientes, self.sin_contar_al_principal = [], []

    def cancelar(self) -> bool:
        parado = self.principal.cancelar()
        return (self.local.cancelar() if self.local is not None else False) or parado

    def cerrar(self) -> None:
        self.principal.cerrar()
        if self.local is not None:
            self.local.cerrar()

    def preguntar(self, texto: str) -> dict:
        info = analizar(texto)
        salida = None
        if self.local is not None and info["nivel"] == "facil" and not info["herramientas"] and not info["actualidad"]:
            salida = self._preguntar_local(texto)
        if salida is None:
            salida = self._preguntar_principal(texto, info["nivel"])
        self.recientes = (self.recientes + [(texto, str(salida.get("respuesta", "")))])[-self.MAX_RECIENTES:]
        return salida

    def _preguntar_local(self, texto: str) -> dict | None:
        """La IA de tu PC; si falla o no sabe, None (y contesta la principal)."""
        local = self.local
        local.historial = []
        for pregunta, respuesta in self.recientes:
            local.historial += [{"role": "user", "content": pregunta},
                                {"role": "assistant", "content": json.dumps({"respuesta": respuesta, "acciones": []},
                                                                            ensure_ascii=False)}]
        # Los Qwen3 «piensan» antes de contestar: para preguntas fáciles sobra y tarda mucho
        pedir = texto + ("\n/no_think" if local.modelo.lower().startswith("qwen3") else "")
        try:
            salida = local.preguntar(pedir)
        except cerebros.ErrorCerebro as e:
            print(f"(IA del PC: {e}; contesta la principal)")
            return None
        respuesta = str(salida.get("respuesta", "")).strip()
        if not respuesta or respuesta == "No te he entendido.":
            return None
        self.sin_contar_al_principal.append((texto, respuesta))
        self.ultima_ruta = "local"
        return salida

    def _preguntar_principal(self, texto: str, nivel: str) -> dict:
        p = self.principal
        if self.elegir_modelo and hasattr(p, "esfuerzo"):
            p.modelo, p.esfuerzo = modelo_para(self.motor, nivel, self.modelo_base, self.esfuerzo_base)
        if self.sin_contar_al_principal and p.tiene_conversacion():
            antes = "\n".join(f"Usuario: {q}\nJarvis: {r}" for q, r in self.sin_contar_al_principal)
            texto = f"[Mientras tanto, en esta conversación:\n{antes}]\n\n{texto}"
        elif self.sin_contar_al_principal:  # el chat de la principal es nuevo: se le cuenta lo reciente
            antes = "\n".join(f"Usuario: {q}\nJarvis: {r}" for q, r in self.recientes)
            texto = f"[Lo último que se ha hablado:\n{antes}]\n\n{texto}"
        salida = p.preguntar(texto)
        p.ultimo_uso = time.time()
        p.ultimo_intercambio = (texto, str(salida.get("respuesta", "")))
        self.sin_contar_al_principal = []
        self.ultima_ruta = " · ".join(x for x in (getattr(p, "modelo", ""), getattr(p, "esfuerzo", "")) if x) or self.motor
        return salida


def envolver(config: dict, claves: dict, principal: cerebros.Cerebro) -> cerebros.Cerebro:
    """Pone el enrutador delante de la IA principal si sirve de algo (si no, la devuelve tal cual)."""
    motor = config.get("motor", "claude_code")
    elegir_modelo = bool(config.get("modelo_segun_dificultad", True)) and motor in cerebros.CON_PLAN
    local = None
    if config.get("ia_local") and motor != "ollama":
        modelo_local = (config.get("modelo_local") or "qwen3:8b").strip()
        modelos = ollama_modelos()
        if modelos is None:
            print("(IA del PC: Ollama no está abierto; todo va a la IA principal)")
        elif not _modelo_descargado(modelo_local, modelos):
            print(f"(IA del PC: falta descargar el modelo; abre una terminal y escribe: ollama pull {modelo_local})")
        else:
            copia = {**config, "modelos": {**config.get("modelos", {}), "ollama": modelo_local}}
            local = cerebros.CerebroCompatible(copia, "ollama", None, claves, con_herramientas=False)
    if local is None and not elegir_modelo:
        return principal
    return CerebroHibrido(config, principal, local, elegir_modelo)
