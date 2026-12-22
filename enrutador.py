"""El enrutador: cada pregunta, a la IA más barata que pueda con ella (idea de OpenJarvis, de Stanford).

1. Se puntúa con reglas, sin gastar IA, lo difícil que es la pregunta y si necesita herramientas
   (navegador, PC, archivos) o datos de actualidad.
2. Lo fácil y sin herramientas lo contesta la IA de tu PC (Ollama), gratis, si la has activado.
3. Lo demás va a tu IA principal. Con Claude o ChatGPT con tu plan, el modelo y el esfuerzo se eligen según la
   dificultad (nunca más caros que los que has puesto en los ajustes): así el límite de tu plan dura mucho más.
   Con Claude, lo que no necesita manejar Chrome ni el PC va «ligero»: sin cargar esas herramientas ni el chat
   guardado (Claude in Chrome solo ya son unos 12.000 tokens en cada paso).
4. Si a tu IA principal se le acaba el uso (el límite del plan o el uso gratis del día), Jarvis sigue solo con
   otra gratis que tengas (Groq, Gemini o la de tu PC) y vuelve a la tuya pasado un rato.
Todas comparten lo último que se ha hablado, para que la conversación siga aunque cambie quién contesta.
"""

import json
import re
import time
import urllib.request

import cerebros
import plataforma
from ajustes import normalizar

# ---------- ¿Lo difícil que es? ----------

_HERRAMIENTAS = re.compile(
    r"\b(?:abre|abrir|abreme|entra|busca|buscame|buscar|mira|mirame|revisa|descarga|descargame|navega|"
    r"pantalla|clic|click|pulsa|escribe en|rellena|envia|enviale|manda|mandale|correo|email|gmail|moodle|"
    r"youtube|web|pagina|internet|google|archivo|archivos|carpeta|documento|pdf|descargas|escritorio|instala|"
    r"ejecuta|ventana|captura|chrome|navegador|whatsapp|calendario|agenda|"
    # catalán
    r"obre|obrir|cerca|cercar|baixa'm|descarrega|clica|omple|envia'm|correu|fitxers?|escriptori|finestra|calendari|"
    # inglés
    r"open|launch|search|look up|screen|press the|fill in|fill out|send|mail|inbox|browser|website|webpage|files?|"
    r"folders?|document|downloads?|desktop|install|window|screenshot|calendar|type (?:in|this|into)|log in|my messages)\b")
_ACTUALIDAD = re.compile(
    r"\b(?:hoy|ahora mismo|actual|actualmente|ultimo|ultima|ultimos|ultimas|esta semana|este mes|manana|ayer|"
    r"tiempo hace|temperatura|clima|llueve|llovera|noticias|resultado|marcador|precio|cuesta|cuanto vale|"
    r"cotiza|bolsa|horario|partido|elecciones|20[2-9]\d|"
    r"avui|ara mateix|darrera?|aquesta setmana|aquest mes|dema|ahir|temps fa|plou|ploura|noticies|resultat|preu|"
    r"horari|partit|eleccions|"
    r"today|tonight|right now|currently|current|latest|this week|this month|tomorrow|yesterday|weather|temperature|"
    r"raining|news|score|price|how much (?:is|are|does|do)|stock|schedule|who won|match|elections?)\b")
_DIFICIL = re.compile(
    r"\b(?:explica|explicame|por que|analiza|compara|diferencias?|ventajas|inconvenientes|demuestra|resuelve|"
    r"calcula|deriva|derivada|integral|ecuacion|ejercicio|problema|codigo|programa|programar|funcion|script|"
    r"java|python|javascript|sql|html|css|error|bug|depura|redacta|redactame|escribe un|escribeme|ensayo|"
    r"redaccion|resumen|resume|resumeme|traduce este|traduceme este|plan|estrategia|optimiza|disena|"
    r"paso a paso|razona|detalla|en profundidad|"
    r"explica'm|per que|analitza|diferencies|avantatges|demostra|resol|equacio|exercici|codi|funcio|escriu un|"
    r"assaig|resum|resumeix|estrategia|optimitza|dissenya|pas a pas|raona|"
    r"explain|why|analy[sz]e|compare|differences?|advantages|prove|solve|calculate|derivative|equation|exercise|"
    r"problem|code|program|function|debug|write (?:a|an|me|some)|essay|summary|summari[sz]e|translate this|"
    r"strategy|optimi[sz]e|design|step by step|in depth|in detail)\b")
_CODIGO = re.compile(r"```|\bdef \w+\(|\bclass \w+|\bpublic static\b|[{};]\s*$|#include|=>|\bSELECT\b", re.M)
_PASOS = re.compile(r"\b(?:y luego|y despues|despues|primero|segundo|a continuacion|ademas|por ultimo|"
                    r"i despres|and then|after that|finally)\b|^\s*\d+[.)]\s",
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
    return {"nivel": nivel, "herramientas": herramientas, "actualidad": bool(_ACTUALIDAD.search(o)),
            "codigo": bool(_CODIGO.search(texto)) or bool(re.search(r"\b(?:codigo|programa|script|python|java|sql|codi|code|program)\b", o))}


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


def modelo_para(motor: str, nivel: str, modelo: str, esfuerzo: str, herramientas: bool = False,
                codigo: bool = False) -> tuple[str, str]:
    """El modelo y el esfuerzo para ese nivel, sin pasar nunca de los que hay en los ajustes."""
    if nivel == "dificil" and herramientas and not codigo and motor == "claude_code":
        # Manejar Chrome o el PC son muchos pasos, y cada paso relee todo: con Opus y esfuerzo alto es lo que más
        # gasta del plan. Sonnet lo hace bien (leer el Moodle, el correo, hacer un resumen…)
        return _mas_barato("sonnet", modelo, _COSTE_CLAUDE), _mas_barato("medium", esfuerzo, _COSTE_ESFUERZO)
    if nivel == "dificil":
        return modelo, esfuerzo
    if motor == "claude_code":
        m, e = _POR_NIVEL_CLAUDE[nivel]
        return _mas_barato(m, modelo, _COSTE_CLAUDE), _mas_barato(e, esfuerzo, _COSTE_ESFUERZO)
    if motor == "codex":
        return modelo, _mas_barato(_POR_NIVEL_ESFUERZO[nivel], esfuerzo, _COSTE_ESFUERZO)
    return modelo, esfuerzo


# ---------- Respuestas ligeras (Claude sin Chrome ni herramientas del PC) ----------

# «Abre el Moodle», «busca en Google…»: basta con las acciones de Jarvis (abrir una web, un atajo, un programa)
_VERBOS_ABRIR = {"abre", "abrir", "abreme", "busca", "buscame", "buscar", "obre", "obrir", "cerca", "cercar",
                 "open", "launch", "search", "look up"}
_SITIOS = {"google", "youtube", "web", "pagina", "chrome", "navegador", "internet", "moodle", "gmail", "correo",
           "email", "whatsapp", "calendario", "agenda", "correu", "calendari", "calendar", "browser", "website", "inbox"}
_BUSCAR = re.compile(r"\b(?:busca|buscame|buscar|averigua|consulta|cerca|cercar|search|look up|find out)\b")
_POR_NIVEL_LIGERO = {"facil": ("haiku", "low"), "normal": ("sonnet", "low")}


def basta_ligero(texto: str, info: dict) -> bool:
    """¿Se puede contestar sin manejar Chrome ni el PC? (Si se equivoca, Claude lo dice y va a la completa.)"""
    if not info["herramientas"]:
        return True
    o = normalizar(texto)
    palabras = set(_HERRAMIENTAS.findall(o))
    return (palabras <= _VERBOS_ABRIR | _SITIOS and bool(palabras & _VERBOS_ABRIR) and len(o) <= 90
            and not _PASOS.search(o))


def modelo_ligero(nivel: str, modelo: str, esfuerzo: str, elegir: bool = True) -> tuple[str, str]:
    """Lo fácil con Haiku, lo normal con Sonnet y esfuerzo bajo, lo difícil con lo de los ajustes."""
    if not elegir or nivel not in _POR_NIVEL_LIGERO:
        return modelo, esfuerzo
    m, e = _POR_NIVEL_LIGERO[nivel]
    return _mas_barato(m, modelo, _COSTE_CLAUDE), _mas_barato(e, esfuerzo, _COSTE_ESFUERZO)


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


# ---------- Reservas: si se acaba el uso de una IA, sigue otra ----------

GRATIS = ("groq", "gemini", "ollama")  # en este orden: la más rápida primero, la de tu PC la última


def nombre_corto(motor: str) -> str:
    return "la IA de tu PC" if motor == "ollama" else cerebros.MOTORES[motor]["nombre"].split(" (")[0]


def ollama_instalado() -> bool:
    return plataforma.ollama_instalado()


def reservas_posibles(config: dict, claves: dict) -> list[str]:
    """Las IAs gratis que podrían sustituir a la principal (sin comprobar aún si funcionan)."""
    if not config.get("reservas_automaticas", True):
        return []
    motor = config.get("motor", "claude_code")
    return [m for m in GRATIS if m != motor and (claves.get(m) if m != "ollama" else ollama_instalado())]


def crear_reserva(config: dict, claves: dict, motor: str) -> cerebros.Cerebro:
    """Una IA gratis lista para contestar; ErrorCerebro si no se puede (sin clave, Ollama cerrado…)."""
    if motor == "ollama":
        modelo = (config.get("modelos", {}).get("ollama") or config.get("modelo_local") or "qwen3:8b").strip()
        modelos = ollama_modelos()
        if modelos is None or not _modelo_descargado(modelo, modelos):
            raise cerebros.ErrorCerebro("Ollama no está abierto o le falta el modelo")
        config = {**config, "modelos": {**config.get("modelos", {}), "ollama": modelo}}
    return cerebros.crear_principal(config, claves, motor)


class CerebroHibrido(cerebros.Cerebro):
    """Reparte cada pregunta entre la IA de tu PC y tu IA principal (y elige su modelo según la dificultad).

    Si a la principal se le acaba el uso, sigue con una reserva gratis y vuelve a la principal pasado un rato.
    """

    MAX_RECIENTES = 6
    VOLVER_TRAS = 30 * 60  # segundos con la reserva antes de probar otra vez la principal

    def __init__(self, config: dict, principal: cerebros.Cerebro, local: cerebros.Cerebro | None,
                 elegir_modelo: bool, claves: dict | None = None, reservas: list[str] | None = None):
        super().__init__(config)
        self.principal, self.local, self.elegir_modelo = principal, local, elegir_modelo
        self.claves = claves or {}
        self.motor = config.get("motor", "claude_code")
        self.modelo_base = getattr(principal, "modelo", "")
        self.esfuerzo_base = getattr(principal, "esfuerzo", "")
        self.recientes: list[tuple[str, str]] = []  # (pregunta, respuesta) de todas las IAs
        self.sin_contar_al_principal: list[tuple[str, str]] = []  # lo que contestó otra IA desde la última vez
        self.ultima_ruta = ""  # «local», «sonnet · low», «reserva groq»…
        self.en_este_chat: tuple[str, str] | None = None  # modelo y esfuerzo con que va el chat de la principal
        self.ultimo_tipo = "completo"  # para el contador de ahorro: local, ligero, completo o reserva
        # Reservas
        self.reservas = list(reservas or [])  # motores gratis que se pueden probar, por orden
        self.agotadas: dict[str, float] = {}  # motor -> cuándo se le acabó el uso
        self.reserva: cerebros.Cerebro | None = None
        self.motor_reserva = ""
        self.creadas: dict[str, cerebros.Cerebro] = {}

    @property
    def modelo(self) -> str:
        return self.modelo_base

    def _todas(self) -> list[cerebros.Cerebro]:
        return [self.principal, *([self.local] if self.local is not None else []),
                *(c for c in self.creadas.values() if c is not self.local)]

    def reiniciar(self) -> None:
        for c in self._todas():
            c.nuevo_chat() if c is not self.local else c.reiniciar()
        self.recientes, self.sin_contar_al_principal = [], []
        self.en_este_chat = None

    def cancelar(self) -> bool:
        return any([c.cancelar() for c in self._todas()])

    def cerrar(self) -> None:
        for c in self._todas():
            c.cerrar()

    def preguntar(self, texto: str) -> dict:
        info = analizar(texto)
        salida = None
        if self.local is not None and info["nivel"] == "facil" and not info["herramientas"] and not info["actualidad"]:
            salida = self._preguntar_local(texto)
        if salida is None:
            salida = self._preguntar_con_reservas(texto, info)
        self.recientes = (self.recientes + [(texto, str(salida.get("respuesta", "")))])[-self.MAX_RECIENTES:]
        return salida

    def _preguntar_con_reservas(self, texto: str, info: dict) -> dict:
        ahora = time.time()
        if self.reserva is not None and ahora - self.agotadas.get(self.motor, 0) > self.VOLVER_TRAS:
            print(f"(Pruebo otra vez con {nombre_corto(self.motor)})")
            self.reserva, self.motor_reserva = None, ""
        if self.reserva is None:
            try:
                return self._preguntar_principal(texto, info)
            except cerebros.SinCupo as e:
                if not self.reservas:
                    raise
                self.agotadas[self.motor] = time.time()
                aviso = f"Se ha acabado el uso de {nombre_corto(self.motor)} por ahora; sigo con"
                print(f"({e})")
        else:
            aviso = ""
        while True:
            if self.reserva is None and not self._siguiente_reserva():
                raise cerebros.SinCupo("Se ha acabado el uso de todas tus IAs por ahora. Prueba dentro de un rato "
                                       "o añade otra IA gratis en los ajustes (Groq, Gemini u Ollama).")
            try:
                salida = self._preguntar_reserva(texto)
            except cerebros.SinCupo as e:
                print(f"({e})")
                self.agotadas[self.motor_reserva] = time.time()
                self.reserva, self.motor_reserva = None, ""
                continue
            if aviso:
                respuesta = str(salida.get("respuesta", "")).strip()
                salida = {**salida, "respuesta": f"{aviso} {nombre_corto(self.motor_reserva)}. {respuesta}".strip()}
            return salida

    def _siguiente_reserva(self) -> bool:
        """Elige la siguiente reserva que funcione (y no se haya agotado hace poco)."""
        ahora = time.time()
        for motor in self.reservas:
            if ahora - self.agotadas.get(motor, 0) < self.VOLVER_TRAS:
                continue
            if motor not in self.creadas:
                try:
                    self.creadas[motor] = crear_reserva(self.config, self.claves, motor)
                except cerebros.ErrorCerebro as e:
                    print(f"(Reserva {nombre_corto(motor)}: {e})")
                    self.agotadas[motor] = ahora  # no se vuelve a probar hasta dentro de un rato
                    continue
            self.reserva, self.motor_reserva = self.creadas[motor], motor
            return True
        return False

    def _preguntar_reserva(self, texto: str) -> dict:
        r = self.reserva
        if not r.tiene_conversacion() and self.recientes:  # chat nuevo: se le cuenta lo último
            antes = "\n".join(f"Usuario: {q}\nJarvis: {a}" for q, a in self.recientes)
            pedir = f"[Lo último que se ha hablado:\n{antes}]\n\n{texto}"
        else:
            pedir = texto
        salida = r.preguntar(pedir)
        r.ultimo_uso = time.time()
        r.ultimo_intercambio = (texto, str(salida.get("respuesta", "")))
        self.sin_contar_al_principal.append((texto, str(salida.get("respuesta", ""))))
        self.ultima_ruta, self.ultimo_tipo = f"reserva {self.motor_reserva}", "reserva"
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
        except cerebros.Cancelado:
            raise  # le has dicho «para»: tampoco contesta la principal
        except cerebros.ErrorCerebro as e:
            print(f"(IA del PC: {e}; contesta la principal)")
            return None
        respuesta = str(salida.get("respuesta", "")).strip()
        if not respuesta or respuesta == "No te he entendido.":
            return None
        self.sin_contar_al_principal.append((texto, respuesta))
        self.ultima_ruta, self.ultimo_tipo = "local", "local"
        return salida

    def _puede_ligero(self, texto: str, info: dict) -> bool:
        return (self.motor == "claude_code" and self.config.get("respuestas_ligeras", True)
                and hasattr(self.principal, "preguntar_ligero") and basta_ligero(texto, info))

    def _preguntar_ligero(self, texto: str, info: dict) -> dict | None:
        """Claude sin Chrome, sin herramientas del PC y sin chat guardado: None si dice que hacen falta."""
        p = self.principal
        m, e = modelo_ligero(info["nivel"], self.modelo_base, self.esfuerzo_base, self.elegir_modelo)
        antes = "\n".join(f"Usuario: {q[-500:]}\nJarvis: {r[:500]}" for q, r in self.recientes[-4:])
        buscar = info.get("actualidad", False) or bool(_BUSCAR.search(normalizar(texto)))
        salida = dict(p.preguntar_ligero(texto, m, e, buscar, antes))
        if salida.pop("necesito_herramientas", False):
            print("(La respuesta ligera no basta: va a la completa)")
            return None
        respuesta = str(salida.get("respuesta", "")).strip()
        if not respuesta and not salida.get("acciones"):
            return None
        self.sin_contar_al_principal.append((texto, respuesta))
        self.agotadas.pop(self.motor, None)
        self.ultima_ruta, self.ultimo_tipo = f"ligero · {m} · {e}", "ligero"
        return salida

    def _preguntar_principal(self, texto: str, info: dict) -> dict:
        p = self.principal
        if self._puede_ligero(texto, info):
            salida = self._preguntar_ligero(texto, info)
            if salida is not None:
                return salida
        if self.elegir_modelo and hasattr(p, "esfuerzo"):
            m, e = modelo_para(self.motor, info["nivel"], self.modelo_base, self.esfuerzo_base,
                               info.get("herramientas", False), info.get("codigo", False))
            if self.en_este_chat and getattr(p, "sesion", None):
                # En el mismo chat no se baja de modelo: con otro modelo no sirve la caché y relee todo lo hablado
                # a precio completo, que gasta más que seguir con el de antes. Subir sí (si hace falta, hace falta)
                m0, e0 = self.en_este_chat
                if self.motor == "claude_code" and m0 in _COSTE_CLAUDE and m in _COSTE_CLAUDE \
                        and _COSTE_CLAUDE[m0] > _COSTE_CLAUDE[m]:
                    m = m0
                if m == m0 and e0 in _COSTE_ESFUERZO and e in _COSTE_ESFUERZO \
                        and _COSTE_ESFUERZO[e0] > _COSTE_ESFUERZO[e]:
                    e = e0
            p.modelo, p.esfuerzo = m, e
        if self.sin_contar_al_principal and p.tiene_conversacion():
            antes = "\n".join(f"Usuario: {q}\nJarvis: {r}" for q, r in self.sin_contar_al_principal)
            texto = f"[Mientras tanto, en esta conversación:\n{antes}]\n\n{texto}"
        elif self.sin_contar_al_principal:  # el chat de la principal es nuevo: se le cuenta lo reciente
            antes = "\n".join(f"Usuario: {q}\nJarvis: {r}" for q, r in self.recientes)
            texto = f"[Lo último que se ha hablado:\n{antes}]\n\n{texto}"
        salida = p.preguntar(texto)
        self.en_este_chat = (getattr(p, "modelo", ""), getattr(p, "esfuerzo", "")) if getattr(p, "sesion", None) else None
        self.agotadas.pop(self.motor, None)
        p.ultimo_uso = time.time()
        p.ultimo_intercambio = (texto, str(salida.get("respuesta", "")))
        self.sin_contar_al_principal = []
        self.ultima_ruta = " · ".join(x for x in (getattr(p, "modelo", ""), getattr(p, "esfuerzo", "")) if x) or self.motor
        usado = (getattr(p, "modelo", ""), getattr(p, "esfuerzo", ""))
        self.ultimo_tipo = "completo" if usado == (self.modelo_base, self.esfuerzo_base) else "ligero"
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
    reservas = reservas_posibles(config, claves)
    ligero = motor == "claude_code" and config.get("respuestas_ligeras", True)
    if local is None and not elegir_modelo and not reservas and not ligero:
        return principal
    return CerebroHibrido(config, principal, local, elegir_modelo, claves, reservas)
