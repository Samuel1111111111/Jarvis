"""
JARVIS - asistente de voz para Windows, macOS y Linux.

Di "Jarvis, abre Chrome y entra al Moodle de Xarxes Locals" y lo hace.
Funciona con Claude (plan Pro), ChatGPT, Gemini u Ollama (gratis, en tu PC).

Uso:
    pythonw jarvis.py            -> abre la ventana (y el icono junto al reloj)
    jarvis.py --servidor web_mcp -> (lo usa Jarvis) arranca las herramientas de la IA en la app empaquetada
    pythonw jarvis.py --oculto   -> arranca escondido en el icono (así se abre al encender el PC)
    python  jarvis.py --texto    -> sin ventana ni micrófono, escribiendo en la consola (para probar)
"""

import datetime
import inspect
import json
import os
import re
import socket
import sys
import threading
import time
import traceback
import urllib.parse
from pathlib import Path

if __name__ == "__main__" and sys.argv[1:2] == ["--servidor"]:
    # La app empaquetada (Mac, Linux) no tiene python aparte: las herramientas de la IA (escritorio_mcp, web_mcp)
    # se arrancan con la propia app. Va antes de todo lo demás: solo carga lo que usa esa herramienta.
    import runpy

    if sys.platform == "darwin":  # que no salga otro icono en el Dock
        try:
            from AppKit import NSApplication
            NSApplication.sharedApplication().setActivationPolicy_(2)
        except Exception:
            pass
    if sys.argv[2:3] in (["escritorio_mcp"], ["web_mcp"]):
        runpy.run_module(sys.argv[2], run_name="__main__")
    sys.exit(0)

import acciones
import actualizar
import despertar
import diccionario
import dictado
import enrutador
import extras
import idioma
import movil
import personal
import plataforma
import rapido
import teclas
import ajustes
import cerebros
import ingles
import voz
from ajustes import BASE, DATOS, normalizar

PUERTO = 47653  # para saber si ya hay un Jarvis abierto
IDIOMAS = ("es-ES", "es-ca", "ca-ES", "en-US")  # es-ca: castellano y catalán a la vez
MODO_TEXTO = "--texto" in sys.argv

# Sin consola (pythonw.exe, o la app de Mac y Linux) no hay dónde escribir: todo va a jarvis.log
if sys.stdout is None or sys.stderr is None or (plataforma.CONGELADO and not sys.stdout.isatty()):
    sys.stdout = sys.stderr = open(DATOS / "jarvis.log", "a", encoding="utf-8", buffering=1)

ID_WINDOWS = "Jarvis.Asistente"  # el mismo que los accesos directos del instalador (jarvis.iss)
COLORES_ICONO = {"esperando": (79, 216, 255), "escuchando": (61, 255, 176), "pensando": (255, 181, 71),
                 "hablando": (79, 216, 255), "pausado": (110, 130, 150), "error": (255, 93, 108),
                 "dictando": (190, 140, 255)}


# «Para» y compañía: para cortarle mientras habla sin decir «Jarvis» (en castellano y en catalán)
PARAR_VOZ = {"para", "parar", "pare", "calla", "callate", "callese", "silencio", "basta", "stop", "prou", "callat",
             "calla't", "atura", "aturat", "atura't", "espera", "dejalo", "deixa-ho", "deixa", "shh", "chis", "chiton"}
RELLENO_PARAR = {"ya", "ja", "esta", "vale", "por", "favor", "porfa", "eh", "oye", "un", "momento", "si", "jarvis",
                 "de", "hablar", "parlar", "ok"}


def es_eco(oido: str, dicho: str) -> bool:
    """¿Lo que ha oído el micrófono es su propia voz saliendo por los altavoces? (casi todo coincide)"""
    a, b = set(normalizar(oido).split()), set(normalizar(dicho).split())
    return bool(a) and len(a & b) / len(a) >= 0.6


# «Resumen del día, fin de la orden»: hay quien cierra así lo que dice. No es parte de la orden (y con eso
# pegado, «resumen del día», que Jarvis contesta solo, acababa en la IA, gastando)
FIN_DE_ORDEN = re.compile(r"[\s,.;:]*\b(?:(?:fin|final) de (?:la )?orden|fin del mensaje|fi de l'ordre|"
                          r"fi del missatge|cambio y corto|canvi i tanco|end of (?:the )?command)[\s.!]*$", re.I)


def es_parar(texto: str) -> bool:
    """«Para», «calla», «prou», «stop»… dicho solo (no «para abrir Chrome», que es otra cosa)."""
    palabras = normalizar(texto).replace(",", " ").replace(".", " ").replace("!", " ").replace("¡", " ").split()
    if not palabras or len(palabras) > 5:
        return False
    parar, relleno = PARAR_VOZ, RELLENO_PARAR
    if ingles.ACTIVO:  # «stop», «that's enough», «shut up», «hold on»…
        parar, relleno = parar | ingles.PARAR - {"up", "on", "shut", "hold"}, relleno | ingles.RELLENO_PARAR
        if " ".join(palabras) in ("shut up", "hold on", "be quiet", "that's enough", "thats enough", "never mind"):
            return True
    nucleo = {"ya esta", "ja esta"} & {" ".join(palabras)}  # «ya está» a secas también
    return (bool(nucleo) or any(p in parar for p in palabras)) and all(p in parar or p in relleno for p in palabras)


DESPEDIDAS = ("adios", "gracias jarvis", "eso es todo", "esto es todo", "nada mas", "hasta luego", "hasta manana",
              "hasta pronto", "fins ara", "fins despres", "fins dema", "adeu", "aixo es tot", "res mes")
RELLENO_DESPEDIDA = set("""jarvis muchas gracias ya vale bueno pues y ok por ahora hoy de momento no que senor venga hasta
luego buenas noches moltes gracies bona nit doncs i per avui res mes si us plau""".split())


def _palabras_de(texto: str) -> str:
    return " ".join(re.findall(r"[\w'’-]+", normalizar(texto or "")))


def _es_frase(dichas, texto: str) -> re.Match | None:
    return re.search(r"(?<![\w'-])(?:" + "|".join(re.escape(d) for d in sorted(dichas, key=len, reverse=True))
                     + r")(?![\w'-])", texto)


def es_despedida(texto: str) -> bool:
    """«Adiós», «no, nada más, gracias»… dicho solo: «escribe una carta de adiós a mi jefe» es una orden."""
    t = _palabras_de(texto)
    dichas = DESPEDIDAS + (ingles.DESPEDIDA if ingles.ACTIVO else ())
    relleno = RELLENO_DESPEDIDA | (ingles.RELLENO_DESPEDIDA if ingles.ACTIVO else set())
    m = _es_frase(dichas, t)
    if not m:
        return False
    while m:
        t = t[:m.start()] + " " + t[m.end():]
        m = _es_frase(dichas, t)
    return all(p in relleno for p in t.split())


DICE_SI = ("si", "sip", "vale", "claro", "adelante", "confirmo", "ok", "hazlo", "dale", "venga", "por supuesto",
           "correcto", "perfecto", "d'acord", "dacord", "endavant", "vinga", "fes-ho", "fes ho", "es clar", "i tant",
           "per descomptat")
DICE_NO = set("""no ni nada nunca jamas tampoco cancela cancelalo cancelar espera dejalo dejala luego despues gens mai res
tampoc cancel·la deixa-ho deixa despres not nope nah never don't dont cancel wait later stop""".split())


def es_si(texto: str) -> bool:
    """¿Ha dicho que sí? (en castellano, catalán o inglés). Ante la duda, no: «claro que no», «vale, espera»…
    y «siguiente» no es «sí»."""
    t = _palabras_de(texto).replace("’", "'")
    if not t or es_parar(t) or set(t.split()) & DICE_NO:
        return False
    t = re.sub(r"^(?:(?:jarvis|pues|bueno|que|eh|ah|oye|doncs|well|hombre) )+", "", t)
    m = _es_frase((*DICE_SI, *ingles.SI), t)
    return m is not None and m.start() == 0


def pitido() -> None:
    plataforma.pitido()


class App:
    def __init__(self):
        self.config = ajustes.cargar()
        ingles.activar(self.config)
        self.claves = ajustes.cargar_claves()
        acciones.config = self.config
        acciones.confirmar = self.confirmar
        acciones.ensenar = lambda texto: self.mensaje("sistema", texto)
        cerebros.al_usar_herramienta = self.al_usar_herramienta
        voz.avisar = lambda texto: self.mensaje("sistema", texto)
        voz.al_cambiar_voz_elevenlabs = self._voz_elevenlabs_nueva
        voz.al_sonar = lambda niveles, paso: self.emitir({"tipo": "voz", "niveles": niveles, "paso": paso})
        self.cerebro: cerebros.Cerebro | None = None
        self.error_cerebro: str | None = None
        self.crear_cerebro()

        self.ocupado = threading.Lock()  # una orden cada vez
        self.estado = "iniciando"
        self.pausado = False
        self.para_movil: list | None = None  # atendiendo una orden de la app del móvil (ver movil.py)
        self.movil: movil.Servidor | None = None
        self.sin_confirmar_movil = False
        self.ensenando = False  # grabando tu voz para aprender «Jarvis» (Ajustes): no escucha órdenes
        self.ensenando_hasta = 0.0  # por si se cierra la ventana a medias: vuelve a escuchar solo
        self.oido: voz.Oido | None = None
        self.mensajes: list[dict] = []  # para la ventana, si se abre más tarde
        self.escucha_manual_hasta = 0.0
        self.catalan = False  # la orden que se está atendiendo, ¿en catalán?
        self.dicho_espera = False  # ¿ya ha dicho «Un momento» en esta orden?
        self.n_orden = self.n_hablado = 0  # para no decir «Un momento» si ya ha contestado
        self.confirmacion = threading.Event()
        self.confirmando = False  # está preguntando «¿Lo hago?»: el micrófono es para la respuesta
        self._una_confirmacion = threading.Lock()
        self._esperando_actualizar = False
        self.tecla = teclas.TeclaGlobal(self.escuchar_ya, self._tecla_ocupada)
        self.tecla_dictado = teclas.TeclaGlobal(self.alternar_dictado, self._tecla_ocupada)
        self.dictando = False  # modo dictado: lo que dices se escribe donde está el cursor
        self.dictado_catalan = False
        self.ultimo_dictado = 0.0
        self.ultima_actividad = time.time()  # para actualizarse solo cuando no lo estás usando
        self.actualizacion: dict | None = None  # la versión nueva, si la hay (ver actualizar.py)
        self.actualizando = False
        self.interrumpido = False  # le has cortado mientras trabajaba o hablaba
        self.orden_interrupcion: str | None = None  # lo que le has pedido al cortarle («Jarvis, mejor abre…»)
        self.escritor = dictado.Escritor()
        self.respuesta_confirmacion = False
        self.ventana = None
        self.icono = None
        self.saliendo = False
        self._cerrando = threading.Event()

    # ---------------------------------------------------------------- cerebro
    def crear_cerebro(self) -> None:
        anterior = getattr(self, "cerebro", None)
        if anterior is not None:
            threading.Thread(target=anterior.cerrar, daemon=True).start()  # apaga su navegador y herramientas
        try:
            self.cerebro = cerebros.crear(self.config, self.claves)
            self.error_cerebro = None
        except cerebros.ErrorCerebro as e:
            self.cerebro, self.error_cerebro = None, str(e)
        except Exception as e:
            self.cerebro, self.error_cerebro = None, f"No se pudo preparar la IA: {e}"

    def resumen_motor(self) -> dict:
        motor = self.config["motor"]
        return {"motor": motor, "nombre": cerebros.MOTORES[motor]["nombre"],
                "modelo": getattr(self.cerebro, "modelo", "") or self.config["modelos"].get(motor, ""),
                "esfuerzo": self.config.get("esfuerzo", "high") if motor in cerebros.CON_PLAN else "",
                "error": self.error_cerebro, "atajos": list(self.config.get("atajos", {}))}

    # ------------------------------------------------------- avisar a la ventana
    def emitir(self, evento: dict) -> None:
        evento = ingles.traducir_datos(evento)
        if self.ventana is not None:
            try:
                self.ventana.evaluate_js(f"window.jarvis && jarvis.recibir({json.dumps(evento, ensure_ascii=False)})")
            except Exception:
                pass

    def poner_estado(self, estado: str) -> None:
        if self.pausado and estado == "esperando":
            estado = "pausado"
        self.estado = estado
        if estado not in ("esperando", "pausado"):
            self.ultima_actividad = time.time()
        self.emitir({"tipo": "estado", "valor": estado})
        if self.icono is not None:
            try:
                self.icono.icon = dibujar_icono(COLORES_ICONO.get(estado, COLORES_ICONO["esperando"]))
                self.icono.title = f"Jarvis: {ingles.ESTADOS.get(estado, estado) if ingles.ACTIVO else estado}"
            except Exception as e:  # la bandeja (el Explorador reiniciándose…) no puede cortar una orden
                print(f"(Icono: {e!r})")

    def mensaje(self, quien: str, texto: str) -> None:
        if quien != "tu":
            texto = ingles.traducir(texto)
        nombre = {"tu": "Tú", "jarvis": "JARVIS", "sistema": "Aviso"}[quien]
        print(f"[{time.strftime('%H:%M:%S')}] {nombre}: {texto}")
        m = {"quien": quien, "texto": texto, "hora": time.strftime("%H:%M")}
        self.mensajes = (self.mensajes + [m])[-60:]
        self.emitir({"tipo": "mensaje", **m})

    def hablar(self, texto: str, catalan: bool | None = None) -> None:
        """catalan: si la frase va en catalán (None: se mira la propia frase)."""
        self.n_hablado = self.n_orden  # si aún no ha sonado «Un momento», ya no hace falta
        texto = ingles.traducir(texto)  # en inglés, las frases hechas de Jarvis (ver ingles.py)
        self.mensaje("jarvis", texto)
        if self.para_movil is not None:  # lo ha pedido el móvil: lo dice el móvil
            self.para_movil.append(texto)
            return
        if MODO_TEXTO or self.interrumpido:  # cortado: lo que quedaba por decir solo se escribe
            return
        self.poner_estado("hablando")
        voz.decir(texto, self.config, self.claves, catalan)

    # ---------------------------------------------------------------- órdenes
    def nuevo_chat(self, motivo: str = "") -> None:
        """Lo siguiente que digas empieza un chat nuevo (sin lo de antes)."""
        if self.cerebro is not None and self.cerebro.nuevo_chat():
            print(f"  (chat nuevo{': ' + motivo if motivo else ''})")
            self.emitir({"tipo": "nuevo_chat", "motivo": motivo})

    def atender(self, orden: str, nueva_interaccion: bool = False, para_movil: list | None = None) -> None:
        """nueva_interaccion: la orden empieza con «Jarvis» o viene de la ventana (puede ser otro tema).
        para_movil: viene de la app del móvil; lo que contesta se apunta ahí en vez de decirlo en el PC."""
        orden = FIN_DE_ORDEN.sub("", orden).strip() or orden
        with self.ocupado:
            self.para_movil = para_movil
            self.sin_confirmar_movil = False
            try:
                self._atender(orden, nueva_interaccion)
            except Exception as e:  # pase lo que pase, Jarvis sigue escuchando
                self._ha_fallado(e)
            finally:
                if para_movil is not None:
                    if self.sin_confirmar_movil:  # algo delicado (apagar, un comando…): solo con el PC delante
                        para_movil[:] = ["Això només ho faig si m'ho confirmes a l'ordinador." if self.catalan
                                         else ingles.traducir("Eso solo lo hago si me lo confirmas en el PC.")]
                    self.poner_estado("esperando")
                self.para_movil = None

    def _ha_fallado(self, e: Exception) -> None:
        print(f"(Error inesperado: {e!r})")
        traceback.print_exception(e)
        try:
            self.poner_estado("error")
            self.hablar("Algo ha fallado. Mira el registro.")
        except Exception as otro:
            print(f"(Y al decirlo: {otro!r})")

    def atender_movil(self, orden: str, ca: bool = False) -> str:
        """Una orden de la app del móvil: se contesta igual que en el PC, pero la respuesta va al móvil."""
        dicho: list[str] = []
        self.ultima_actividad = time.time()
        self.atender(orden, nueva_interaccion=True, para_movil=dicho)
        return " ".join(dicho) or ("Fet." if ca else ingles.traducir("Hecho."))

    def _atender(self, orden: str, nueva_interaccion: bool) -> None:
        self.mensaje("tu", (ingles.traducir("Desde el móvil: {}").replace("{}", "") if self.para_movil is not None
                            else "") + orden)
        self.poner_estado("pensando")
        rutina = acciones.buscar_rutina(orden)
        ca = idioma.en_catalan(self.config, orden)  # ¿en catalán? (si hablas los dos, según cómo le hables)
        self.catalan, self.dicho_espera = ca, False
        self.n_orden += 1
        if self.config.get("idioma") == "es-ca":
            self.config["ultima_lengua"] = "ca" if ca else "es"  # para el resumen de la mañana
        local = ingles.a_castellano(orden)  # en inglés: «what time is it» -> «qué hora es», para lo que va sin IA
        pedido = None if rutina or self.para_movil is not None else dictado.entender(local)
        if pedido is not None:  # «dicta» o «dicta hola qué tal»: sin IA
            extras.contar(self.config, "sin_ia")
            if pedido["texto"]:
                self.escritor.reiniciar()
                escrito = self.escritor.escribir(dictado.limpiar(pedido["texto"], ca))
                self.mensaje("jarvis", ("He escrit: " if ca else "He escrito: ") + escrito.strip())
            else:
                self.empezar_dictado(ca)
            return
        directa = None if rutina else (rapido.orden_directa(local, ca) or extras.orden_sin_ia(self.config, local, ca))
        if directa:  # la hora, el volumen, abrir algo, recordatorios, el tiempo, notas…: al instante y sin IA
            extras.contar(self.config, "sin_ia")
            self.hablar(directa, ca)
            return
        if self.cerebro is None:
            self.crear_cerebro()  # quizá ya se ha arreglado (Ollama abierto, etc.)
        if self.cerebro is None and rutina is None:  # una rutina puede no necesitar la IA
            self.poner_estado("error")
            self.hablar(self.error_cerebro or "No tengo ninguna IA configurada.")
            return
        if rutina is None and (nueva_interaccion and self.config.get("nuevo_chat_al_cambiar_tema", True)
                               and self.cerebro.tiene_conversacion() and not self.cerebro.mismo_tema(orden)):
            self.nuevo_chat("otro tema")
        try:
            if rutina:
                self.hablar(self.hacer_rutina(rutina))
            else:
                respuesta = self.cerebro.pensar(orden)
                extras.contar(self.config, getattr(self.cerebro, "ultimo_tipo", "completo"))
                self.hablar(respuesta)
                extras.aprender_en_segundo_plano(self.config, orden, self._apuntado)
        except cerebros.ErrorCerebro as e:
            self.poner_estado("error")
            self.hablar(str(e))

    # ---------------------------------------------------------------- dictado
    def empezar_dictado(self, ca: bool | None = None) -> None:
        if self.oido is None:
            self.hablar("No encuentro ningún micrófono para dictar.")
            return
        if ca is None:
            ca = idioma.lengua_habitual(self.config) == "ca"
        self.dictado_catalan = ca
        self.escritor.reiniciar()
        self.hablar("Dicto. Digues «fi del dictat» quan acabis." if ca else
                    "Dicto. Di «fin del dictado» cuando acabes.", ca)
        self.dictando, self.ultimo_dictado = True, time.time()
        self.poner_estado("dictando")

    def terminar_dictado(self, decirlo: bool = True) -> None:
        if not self.dictando:
            return
        self.dictando = False
        if decirlo:
            pitido()
            self.hablar("Fi del dictat." if self.dictado_catalan else "Fin del dictado.", self.dictado_catalan)
        self.poner_estado("esperando")

    def alternar_dictado(self) -> None:
        """La tecla del dictado: empieza o acaba."""
        if self.dictando:
            self.terminar_dictado()
        else:
            if self.pausado:
                self.alternar_pausa()
            pitido()

            def empezar():
                with self.ocupado:  # si está contestando, empieza cuando acabe
                    self.empezar_dictado()
            threading.Thread(target=empezar, daemon=True).start()

    def dictar(self, texto: str | None) -> None:
        """Lo que se oye mientras dicta: se escribe donde está el cursor (o es una orden del dictado)."""
        if not texto:
            if time.time() - self.ultimo_dictado > self.config.get("segundos_fin_dictado", 90):
                self.terminar_dictado()  # mucho rato callado: se acaba solo
            return
        self.ultimo_dictado = time.time()
        self.emitir({"tipo": "oido", "texto": texto})
        orden = despertar.quitar_palabra_clave(texto, self.config["palabras_clave"], "estricta")
        if orden is not None:  # «Jarvis, …»: acaba el dictado y atiende la orden, como siempre
            if not orden or dictado.es_fin(orden):
                self.terminar_dictado()
            else:
                self.terminar_dictado(decirlo=False)
                self.atender(orden, nueva_interaccion=True)
                self.poner_estado("esperando")
            return
        if dictado.es_fin(texto):
            self.terminar_dictado()
        elif dictado.es_borrar(texto):
            self.escritor.borrar_ultimo()
        else:
            ca = idioma.en_catalan(self.config, texto) if self.config.get("idioma") == "es-ca" else self.dictado_catalan
            try:
                self.escritor.escribir(dictado.limpiar(texto, ca, inicio=self.escritor.empieza_frase()))
            except Exception as e:
                print(f"(Dictado: {e!r})")
                self.terminar_dictado(decirlo=False)
                self.hablar("No he podido escribir. ¿Tienes el cursor en algún sitio donde se pueda escribir?")

    def escuchar_ya(self) -> bool:
        """El botón del micrófono o la tecla para hablar: escucha la orden sin esperar a «Jarvis»."""
        if self.oido is None:
            return False
        if self.pausado:
            self.alternar_pausa()
        self.escucha_manual_hasta = time.time() + 8
        pitido()
        self.poner_estado("escuchando")
        return True

    def _tecla_ocupada(self, combinacion: str, motivo: str = "ocupada") -> None:
        nombre = teclas.NOMBRES.get(combinacion, combinacion)
        texto = {
            "ocupada": f"La tecla {nombre} ya la usa otro programa: elige otra en Ajustes.",
            "wayland": f"La tecla {nombre} no funciona con Wayland. Para usarla, al iniciar sesión elige "
                       "«Ubuntu en Xorg» (la rueda de abajo a la derecha). Decir «Jarvis» funciona igual.",
            "permiso": f"Para usar la tecla {nombre}, dale permiso a Jarvis en Ajustes del Sistema → Privacidad y "
                       "seguridad → Monitorización de entrada, y vuelve a abrirlo.",
        }.get(motivo, f"No he podido activar la tecla {nombre}. Decir «Jarvis» funciona igual.")
        self.mensaje("sistema", texto)
        self.emitir({"tipo": "aviso_tecla", "texto": texto})

    def al_usar_herramienta(self, nombre: str) -> None:
        """La IA se pone a trabajar (buscar, mirar la pantalla…): se ve qué hace y, la primera vez, dice
        «Un momento» para que no parezca colgado. Lo dice por detrás: la IA sigue trabajando mientras."""
        self.emitir({"tipo": "trabajando", "texto": idioma.que_hace(nombre, self.catalan)})
        if (self.dicho_espera or MODO_TEXTO or not self.config.get("frase_espera", True)
                or self.para_movil is not None):
            return
        self.dicho_espera = True
        threading.Thread(target=self._decir_espera, args=(idioma.frase_espera(self.catalan), self.catalan,
                                                          self.n_orden), daemon=True).start()

    def _decir_espera(self, frase: str, catalan: bool, orden: int) -> None:
        voz.preparar_hilo()
        with voz._turno:
            if self.n_hablado != orden:  # si ya ha contestado, sobra
                voz.decir(frase, self.config, self.claves, catalan)

    def _apuntado(self, datos: list[str]) -> None:
        """La memoria automática ha apuntado algo: se ve en la ventana (y se puede borrar en los ajustes)."""
        self.mensaje("sistema", "He apuntado en la memoria: " + "; ".join(datos))

    def bucle_recordatorios(self) -> None:
        """Avisa de los recordatorios y temporizadores cuando toca (aunque Jarvis esté esperando)."""
        vueltas = 0
        while not self.saliendo:
            try:
                self._mirar_recordatorios(con_rutinas=vueltas % 10 == 0)
            except Exception as e:  # uno que falle no puede dejarte sin los demás
                print(f"(Recordatorios: {e!r})")
            vueltas += 1
            time.sleep(2)

    def _mirar_recordatorios(self, con_rutinas: bool) -> None:
        for r, tarde in extras.recordatorios_vencidos(self.config):
            with self.ocupado:  # si está contestando otra cosa, espera a que acabe
                try:
                    self.hablar(extras.aviso_de(r, tarde))
                except Exception as e:
                    print(f"(Recordatorio: {e!r})")
                self.poner_estado("esperando")
        if con_rutinas:  # cada 20 s: las rutinas con hora («todos los días a las 8:00»)
            for nombre in extras.rutinas_que_tocan(self.config):
                if not self.pausado and not self.ensenando:
                    threading.Thread(target=self.rutina_programada, args=(nombre,), daemon=True).start()

    def rutina_programada(self, nombre: str) -> None:
        self.mensaje("sistema", f"Toca la rutina «{nombre}» (programada a las "
                                f"{self.config.get('horarios', {}).get(nombre, {}).get('hora', '?')}).")
        self.atender(nombre)
        self.poner_estado("esperando")

    def hacer_rutina(self, nombre: str) -> str:
        """Los pasos simples los hace Jarvis solo (rápido y sin gastar IA); el resto, la IA de una vez."""
        texto = self.config.get("rutinas", {}).get(nombre, "")
        pasos = [p.strip(" -•*\t") for p in texto.splitlines() if p.strip(" -•*\t")]
        resto, errores = [], []
        for paso in pasos:
            accion = acciones.accion_directa(ingles.a_castellano(paso))
            if accion:
                errores += acciones.ejecutar([accion])
            else:
                resto.append(paso)
        if resto and self.cerebro is None:
            raise cerebros.ErrorCerebro(self.error_cerebro or "No tengo ninguna IA configurada.")
        if resto:
            lista = "\n".join(f"- {p}" for p in resto)
            respuesta = self.cerebro.pensar(f"Rutina «{nombre}». Haz esto, en orden:\n{lista}")
            return respuesta if not errores else f"{respuesta} Pero: {' '.join(errores)}"
        if errores:
            return "Ha habido un problema: " + " ".join(errores)
        return f"Listo: {nombre}."

    def rutina_al_encender(self) -> None:
        """Por la mañana, el resumen del día; y si hay una rutina llamada «al encender», se hace al arrancar."""
        if extras.toca_resumen_al_encender(self.config):
            time.sleep(3)
            with self.ocupado:
                ca = idioma.lengua_habitual(self.config) == "ca"
                try:
                    self.hablar(extras.resumen(self.config, ca=ca), ca)
                except Exception as e:
                    print(f"(Resumen de la mañana: {e!r})")
                self.poner_estado("esperando")
        nombre = next((n for n in self.config.get("rutinas", {}) if normalizar(n) in ("al encender", "al iniciar")), None)
        if nombre:
            time.sleep(5)  # que le dé tiempo a Windows a terminar de arrancar
            self.atender(nombre)
            self.poner_estado("esperando")

    # ---------- Interrumpirle mientras trabaja o habla ----------

    def vigilar_interrupciones_activo(self) -> bool:
        return (self.config.get("interrumpir_hablando", True) and self.oido is not None and not MODO_TEXTO
                and hasattr(self.oido, "vigilar"))

    def vigilar_interrupciones(self):
        """Escucha en paralelo mientras atiende una orden. Devuelve la función que deja de escuchar."""
        self.interrumpido, self.orden_interrupcion = False, None
        if not self.vigilar_interrupciones_activo():
            return lambda: None
        fin = threading.Event()

        def vigilar():
            try:
                self.oido.vigilar(lambda: not (fin.is_set() or self.saliendo or self.interrumpido or self.pausado),
                                  self.interrupcion)
            except Exception as e:
                print(f"(Escuchar mientras habla: {e!r})")

        hilo = threading.Thread(target=vigilar, daemon=True)
        hilo.start()

        def acabar():
            fin.set()
            hilo.join(timeout=3)  # que suelte el micrófono antes de volver a escuchar

        return acabar

    def interrupcion(self, texto: str) -> bool:
        """Lo que se oye mientras trabaja o habla. True si le estás cortando."""
        dicho = voz.diciendo
        if dicho and es_eco(texto, dicho):
            return False  # es su propia voz por los altavoces
        orden = despertar.quitar_palabra_clave(texto, self.config["palabras_clave"], "normal")
        if orden is None and not es_parar(texto):
            return False  # hablas con otra persona, o es ruido
        if orden is not None and (not orden.strip() or es_parar(orden)):
            orden = ""  # «Jarvis», «Jarvis, para»: solo parar
        print(f"  (interrumpido: «{texto}»)")
        self.interrumpido, self.orden_interrupcion = True, orden or None
        self.emitir({"tipo": "oido", "texto": texto})
        voz.callar()
        self.parar()  # lo que estuviera haciendo la IA también
        return True

    def _voz_elevenlabs_nueva(self, anterior: str, nueva: str, nombre: str) -> None:
        """La voz elegida no estaba en tu cuenta de ElevenLabs y se usa otra (tu «Jarvis»): se guarda, para no
        tener que buscarla ni crearla cada vez que abres Jarvis."""
        if (self.config.get("voz_elevenlabs") or voz.VOZ_JARVIS) != anterior:
            return
        self.config["voz_elevenlabs"], self.config["voz_elevenlabs_nombre"] = nueva, nombre or "Jarvis"
        ajustes.guardar(self.config)

    def quitar_jarvis(self, texto: str) -> str | None:
        """Lo que va después de «Jarvis» (aunque Google lo haya escrito mal), o None si no lo ha dicho."""
        return despertar.quitar_palabra_clave(texto, self.config["palabras_clave"], self.nivel_jarvis())

    def _es_para_jarvis(self, texto: str):
        """False si no dice «Jarvis»; "solo" si es solo «Jarvis» (o «hola Jarvis»): la orden puede venir en la
        frase siguiente; True si lleva la orden."""
        orden = self.quitar_jarvis(texto)
        if orden is None:
            return False
        return "solo" if not orden or normalizar(orden) in ("hola", "hey", "oye") else True

    def nivel_jarvis(self) -> str:
        nivel = self.config.get("sensibilidad_jarvis", "alta")
        return nivel if nivel in despertar.NIVELES else "alta"

    def preparar_oido(self) -> None:
        """Que el oído sepa elegir entre las frases que duda Google, tus palabras y lo fácil que salta «Hey Jarvis»."""
        self.oido.elegir = lambda frases: despertar.elegir_alternativa(frases, self.config["palabras_clave"],
                                                                       self.nivel_jarvis())
        if hasattr(self.oido, "umbral_detector"):
            self.oido.umbral_detector(self.nivel_jarvis())
        # Las palabras que más le dices (tus atajos, rutinas y programas): las reconoce y corrige hacia ellas
        self.oido.vocabulario = diccionario.vocabulario_de(
            ["jarvis", *diccionario.PROGRAMAS, *self.config.get("atajos", {}), *self.config.get("rutinas", {})])

    def atender_desde_ventana(self, texto: str) -> None:
        texto = texto.strip()
        orden = self.quitar_jarvis(texto) or texto
        self.atender(orden, nueva_interaccion=True)
        self.poner_estado("esperando")

    def confirmar(self, pregunta: str) -> bool:
        """Antes de algo delicado: pregunta por voz o, sin micrófono, con botones en la ventana."""
        pregunta = ingles.traducir(pregunta)
        if self.para_movil is not None:  # desde el móvil no se confirma nada delicado
            self.mensaje("sistema", f"Desde el móvil no se hace sin confirmar: {pregunta}")
            self.sin_confirmar_movil = True
            return False
        if MODO_TEXTO:
            return input(f"{pregunta} (s/n): ").strip().lower()[:1] in ("s", "y")
        with self._una_confirmacion:
            if self.interrumpido:  # le acabas de decir «para»
                return False
            self.confirmacion.clear()
            self.emitir({"tipo": "confirmar", "pregunta": pregunta})
            try:
                if self.oido is not None:
                    return self._confirmar_hablando(pregunta)
                self.mensaje("jarvis", pregunta)
                return self.confirmacion.wait(timeout=60) and self.respuesta_confirmacion
            finally:
                self.emitir({"tipo": "confirmado"})

    def _confirmar_hablando(self, pregunta: str) -> bool:
        """Pregunta y escucha la respuesta; también valen los botones de la ventana."""
        self.confirmando = True  # si estaba esperando «Jarvis» (lo has pedido escribiendo), que suelte el micrófono
        try:
            self.hablar(pregunta)
            respuesta = ""
            if not self.confirmacion.is_set() and not self.interrumpido:
                self.poner_estado("escuchando")
                try:
                    respuesta = self.oido.escuchar(espera=6, limite=4) or ""
                except Exception as e:
                    print(f"(Al escuchar la respuesta: {e!r})")
                    self.confirmacion.wait(timeout=30)  # sin micrófono: con los botones
        finally:
            self.confirmando = False
        self.poner_estado("pensando")
        if self.confirmacion.is_set():
            return self.respuesta_confirmacion
        if respuesta:
            self.mensaje("tu", respuesta)
        return es_si(respuesta) and not self.interrumpido

    # ------------------------------------------------------------------- voz
    def _avisar_whisper(self) -> None:
        """Cuando Whisper acabe de cargar, avisa si no ha podido (y se sigue con Google)."""
        w = self.oido.whisper if self.oido is not None else None
        if w is None:
            return

        def esperar():
            w.listo.wait()
            if w.error and self.oido is not None and self.oido.whisper is w:
                self.mensaje("sistema", w.error)

        threading.Thread(target=esperar, daemon=True).start()

    def bucle_voz(self) -> None:
        """Escucha siempre. Si el micrófono falla (se desenchufa, el PC se suspende, los auriculares Bluetooth se
        van…), lo vuelve a abrir en cuanto puede: antes se quedaba sordo hasta reiniciar Jarvis."""
        if not self._abrir_oido():
            return
        fallos, avisado = 0, False
        while not self.saliendo:
            try:
                if fallos:
                    self.oido.reabrir()
                    print("(Micrófono: otra vez en marcha)")
                    if avisado:
                        self.mensaje("sistema", "Ya vuelvo a tener micrófono: te escucho.")
                        avisado = False
                self._escuchar_una_vez()
                fallos = 0
            except Exception as e:
                fallos += 1
                print(f"(Micrófono: {e!r})")
                if self.dictando:
                    self.terminar_dictado(decirlo=False)
                if fallos == 3:
                    avisado = True
                    self.mensaje("sistema", "He perdido el micrófono. En cuanto vuelva, sigo escuchando.")
                if self.estado not in ("esperando", "pausado") and not self.ocupado.locked():
                    self.poner_estado("esperando")
                self._cerrando.wait(min(fallos, 10))

    def _abrir_oido(self) -> bool:
        voz.preparar_hilo()
        try:
            self.oido = voz.Oido(self.config.get("idioma", "es-ES"), self.config.get("detector_local", False),
                                 self.config.get("oido_motor", "google"), self.config.get("modelo_whisper", "small"))
            self.preparar_oido()
            self._avisar_whisper()
        except Exception as e:
            print(f"Micrófono no disponible: {e!r}")
            self.poner_estado("esperando")
            self.mensaje("sistema", "No encuentro ningún micrófono. Puedes escribirme las órdenes aquí abajo.")
            return False
        self.poner_estado("esperando")
        if self.error_cerebro:
            self.mensaje("sistema", self.error_cerebro)
        if self.oido.error_detector:
            self.mensaje("sistema", self.oido.error_detector)
        return True

    def _otra_cosa(self) -> bool:
        """¿Hay que dejar de esperar «Jarvis»? (en pausa, dictando, el botón del micrófono, una pregunta…)"""
        return (self.pausado or self.saliendo or self.dictando or self.ensenando or self.confirmando
                or time.time() < self.escucha_manual_hasta)

    def _escuchar_una_vez(self) -> None:
        """Espera a que le hables, hace lo que le pides y sigue la conversación hasta que te callas."""
        if self.ensenando and time.time() > self.ensenando_hasta:
            self.ensenando = False
        if self.pausado or self.ensenando or self.confirmando:
            time.sleep(0.3)
            return
        if self.dictando:  # dictando: todo lo que dices se escribe, sin decir «Jarvis»
            self.dictar(self.oido.escuchar(espera=10, limite=30))
            return
        pulsado = self.escucha_manual_hasta  # el botón del micrófono (o su tecla)
        manual = time.time() < pulsado
        if manual:
            texto = self.oido.escuchar(espera=8)
            if self.escucha_manual_hasta == pulsado:  # si no lo ha vuelto a pulsar mientras tanto
                self.escucha_manual_hasta = 0
        elif self.oido.local:
            # «Hey Jarvis» se detecta en el PC: no sale nada a internet hasta oírlo
            texto = self.oido.esperar_jarvis(lambda: self._otra_cosa() or not self.oido.local)
        elif hasattr(self.oido, "esperar_frase_para_jarvis"):
            # Sin parar de escuchar mientras pasa a texto lo anterior: así no se pierde el «Jarvis»
            texto = self.oido.esperar_frase_para_jarvis(
                lambda: self._otra_cosa() or self.oido.local,
                self._es_para_jarvis, lambda t: self.emitir({"tipo": "oido", "texto": t}))
        else:
            texto = self.oido.escuchar()
        if not texto or self.pausado or self.ensenando:
            if manual and self.estado == "escuchando" and not self.ocupado.locked():
                self.poner_estado("esperando")  # ha pulsado el botón y no ha dicho nada
            return
        if self.dictando:  # ha empezado a dictar (con la tecla) mientras escuchaba
            self.dictar(texto)
            return
        self.emitir({"tipo": "oido", "texto": texto})
        orden = self.quitar_jarvis(texto)
        if orden is None and manual:
            orden = texto  # ha pulsado el botón del micrófono: no hace falta decir "Jarvis"
        if orden is None:
            return
        self.escucha_manual_hasta = 0
        pitido()
        self.poner_estado("escuchando")
        if not orden or normalizar(orden) in ("hola", "hey", "oye"):
            self.hablar("¿Sí?")
            self.poner_estado("escuchando")
            orden = self.oido.escuchar(espera=6)
        # Conversación: tras responder, sigue escuchando unos segundos sin necesidad de decir "Jarvis"
        nueva = True
        while orden and not self.pausado:
            if es_despedida(orden):
                self.mensaje("tu", orden)
                self.hablar("Hasta luego.")
                self.nuevo_chat("despedida")
                break
            acabar_vigilancia = self.vigilar_interrupciones()
            try:
                self.atender(orden, nueva_interaccion=nueva)
            finally:
                acabar_vigilancia()
            nueva = False
            interrumpido, self.interrumpido = self.interrumpido, False
            if self.dictando:  # «Jarvis, dicta»: sigue el bucle del dictado
                break
            if interrumpido and self.orden_interrupcion:  # «Jarvis, mejor abre YouTube»: se hace ya
                orden, nueva = self.orden_interrupcion, True
                continue
            self.poner_estado("escuchando")
            orden = self.oido.escuchar(espera=self.config.get("segundos_conversacion", 8))
            if orden:
                self.emitir({"tipo": "oido", "texto": orden})
        if not self.dictando:
            self.poner_estado("esperando")

    # ------------------------------------------------------- ventana y bandeja
    def mostrar(self) -> None:
        if self.ventana is not None:
            self.ventana.show()
            self.ventana.restore()

    def ocultar(self) -> None:
        if self.ventana is None:
            return
        if self.icono is None:
            self.ventana.minimize()  # sin icono junto al reloj (Mac, o Linux sin bandeja): al Dock / la barra
        else:
            self.ventana.hide()  # esconder o minimizar no cierra el chat

    # ---------- Actualizarse solo ----------

    def bucle_actualizaciones(self) -> None:
        """Al minuto de abrirse y luego cada 12 horas, mira si hay una versión nueva."""
        time.sleep(60)
        while not self.saliendo:
            if not self.actualizando:
                self.buscar_actualizacion()
            time.sleep(12 * 3600)

    def buscar_actualizacion(self, a_mano: bool = False) -> dict:
        """Mira en GitHub. Si hay versión nueva lo avisa y, si se puede y está puesto, la instala sola."""
        try:
            info = actualizar.buscar()
        except Exception as e:
            print(f"(Actualizaciones: {e!r})")
            return {"ok": False, "texto": "No he podido mirar si hay versión nueva (¿sin internet?)."}
        if info is None:
            return {"ok": True, "texto": f"Tienes la última versión ({actualizar.version_actual()})."}
        nueva = self.actualizacion is None or self.actualizacion["version"] != info["version"]
        self.actualizacion = info
        self.emitir({"tipo": "actualizacion", "version": info["version"], "estado": "disponible"})
        if not info["archivo"]:  # ejecutándose desde el código: solo se avisa
            if nueva:
                self.mensaje("sistema", f"Hay una versión nueva de Jarvis ({info['version']}). Descárgala en "
                                        f"{info['pagina']}")
        elif self.config.get("actualizar_solo", True) and actualizar.puede_sola() and not a_mano:
            threading.Thread(target=self.actualizar_cuando_no_lo_uses, daemon=True).start()
        elif nueva:
            extra = " (te pedirá tu contraseña)" if plataforma.ES_LINUX else ""
            self.mensaje("sistema", f"Hay una versión nueva de Jarvis ({info['version']}). Pulsa «Actualizar», "
                                    f"arriba, para instalarla{extra}.")
        return {"ok": True, "texto": f"Hay una versión nueva: {info['version']}.", "version": info["version"]}

    def actualizar_cuando_no_lo_uses(self) -> None:
        """Descarga ya y la instala cuando lleves un rato sin usar Jarvis (para no cortarte nada)."""
        if self._esperando_actualizar:
            return  # ya hay una descargada esperando su momento (se mira cada 12 horas)
        self._esperando_actualizar = True
        try:
            ruta = self._descargar_actualizacion()
            while ruta is not None and not self.saliendo:
                libre = (self.estado in ("esperando", "pausado") and not self.dictando and not self.ensenando
                         and time.time() - self.ultima_actividad > 5 * 60)
                if libre:
                    self._instalar_actualizacion(ruta)
                    return
                time.sleep(30)
        finally:
            self._esperando_actualizar = False

    def actualizar_ahora(self) -> None:
        """El botón «Actualizar»."""
        if self.actualizacion is None or self.actualizando:
            return
        if not self.actualizacion["archivo"]:
            plataforma.abrir(self.actualizacion["pagina"])
            return
        ruta = self._descargar_actualizacion()
        if ruta is not None:
            self._instalar_actualizacion(ruta)

    def _descargar_actualizacion(self) -> Path | None:
        info = self.actualizacion
        destino = actualizar.CARPETA / info["archivo"]
        if self.actualizando:
            return None
        self.actualizando = True
        try:
            if getattr(self, "_descargada", None) == info["version"] and destino.exists():
                return destino
            ultimo = [-1]

            def progreso(hecho, total):
                pct = int(hecho * 100 / total) if total else 0
                if pct != ultimo[0]:
                    ultimo[0] = pct
                    self.emitir({"tipo": "actualizacion", "version": info["version"], "estado": "descargando",
                                 "progreso": pct})

            ruta = actualizar.descargar(info, progreso)
            self._descargada = info["version"]
            self.emitir({"tipo": "actualizacion", "version": info["version"], "estado": "lista"})
            return ruta
        except Exception as e:
            print(f"(Actualización: {e!r})")
            self.emitir({"tipo": "actualizacion", "version": info["version"], "estado": "disponible"})
            self.mensaje("sistema", f"No he podido descargar la versión {info['version']}: "
                                    f"{e if isinstance(e, actualizar.ErrorActualizar) else 'sin conexión'}. "
                                    "Lo vuelvo a intentar más tarde.")
            return None
        finally:
            self.actualizando = False

    def _instalar_actualizacion(self, ruta: Path) -> None:
        version = self.actualizacion["version"]
        self.actualizando = True
        self.emitir({"tipo": "actualizacion", "version": version, "estado": "instalando"})
        self.mensaje("sistema", f"Actualizando Jarvis a la versión {version}. Se vuelve a abrir solo en un momento.")
        try:
            if actualizar.instalar(ruta) == "cerrar":
                time.sleep(1.5)  # que se vea el aviso
                self.salir()
        except Exception as e:
            print(f"(Actualización: {e!r})")
            self.mensaje("sistema", str(e) if isinstance(e, actualizar.ErrorActualizar)
                         else f"No he podido instalar la versión {version}.")
            self.emitir({"tipo": "actualizacion", "version": version, "estado": "lista"})
        finally:
            self.actualizando = False

    def salir(self) -> None:
        """Cierra Jarvis del todo (desde el icono junto al reloj, el botón de Ajustes o al actualizar).
        Antes esperaba a que acabara lo que estaba haciendo (la IA a medias, el micrófono…) y a veces se quedaba
        abierto por detrás: ahora se esconde al momento, apaga lo suyo y, pase lo que pase, a los 5 s se cierra."""
        if self._cerrando.is_set():
            return
        self._cerrando.set()
        self.saliendo = True
        for paso in (lambda: self.icono.stop() if self.icono is not None else None,
                     lambda: self.ventana.hide() if self.ventana is not None else None):
            try:
                paso()
            except Exception as e:
                print(f"(Al cerrar: {e!r})")

        def apagar():
            for paso in (lambda: self.nuevo_chat("Jarvis cerrado"),
                         lambda: self.cerebro.cancelar() if self.cerebro is not None else None,
                         lambda: self.cerebro.cerrar() if self.cerebro is not None else None,
                         voz.servidor_local.parar,
                         lambda: self.movil.parar() if self.movil is not None else None):
                try:
                    paso()
                except Exception as e:
                    print(f"(Al cerrar: {e!r})")

        hilo = threading.Thread(target=apagar, daemon=True)
        hilo.start()
        hilo.join(3)  # la IA a medias o sus herramientas no pueden dejarlo abierto
        cerrar_proceso_en(2)
        try:
            if self.ventana is not None:
                self.ventana.destroy()
        except Exception as e:
            print(f"(Al cerrar la ventana: {e!r})")

    def alternar_pausa(self) -> bool:
        self.dictando = False  # en pausa no se dicta
        self.pausado = not self.pausado
        self.poner_estado("pausado" if self.pausado else "esperando")
        return self.pausado

    def iniciar_bandeja(self) -> None:
        if plataforma.ES_MAC:
            return  # en Mac, Jarvis vive en el Dock: la X lo minimiza y Cmd + Q lo cierra
        import pystray

        if pystray.Icon.__module__.endswith("_xorg") and not plataforma.hay_bandeja_x11():
            # Sin bandeja (GNOME sin la extensión de iconos, por ejemplo): la X minimizará en vez de esconder
            raise RuntimeError("el escritorio no tiene bandeja de iconos")

        menu = pystray.Menu(
            pystray.MenuItem(lambda _: ingles.traducir("Mostrar Jarvis"), lambda: self.mostrar(), default=True),
            pystray.MenuItem(lambda _: ingles.traducir("Reanudar" if self.pausado else "Pausar (no escuchar)"),
                             lambda: self.alternar_pausa()),
            pystray.MenuItem(lambda _: ingles.traducir("Parar lo que está haciendo"), lambda: self.parar()),
            # En otro hilo: si no, el menú del icono se queda esperando a que acabe de cerrarse
            pystray.MenuItem(lambda _: ingles.traducir("Salir"),
                             lambda: threading.Thread(target=self.salir, daemon=True).start()),
        )
        self.icono = pystray.Icon("jarvis", dibujar_icono(COLORES_ICONO["esperando"]), "Jarvis", menu)
        self.icono.run_detached()

    def escuchar_otras_instancias(self, servidor: socket.socket) -> None:
        """
        Mensajes de otros procesos en este PC:
        - «mostrar»: has abierto Jarvis otra vez, así que el que ya estaba abierto enseña su ventana.
        - «confirmar:{...}»: las herramientas del PC piden permiso antes de algo delicado.
        """
        while not self.saliendo:
            try:
                conexion, _ = servidor.accept()
            except OSError:
                return
            threading.Thread(target=self._atender_conexion, args=(conexion,), daemon=True).start()

    def _atender_conexion(self, conexion: socket.socket) -> None:
        with conexion:
            try:
                datos = conexion.recv(8192)
                if datos == b"mostrar":
                    self.mostrar()
                elif datos.startswith(b"confirmar:"):
                    pedido = json.loads(datos[len(b"confirmar:"):].decode("utf-8"))
                    pregunta = pedido.get("pregunta", "¿Lo hago?")
                    if pedido.get("detalle"):  # la pregunta la escribe la IA: que se vea lo que va a hacer de verdad
                        self.mensaje("sistema", f"Lo que quiere ejecutar: {pedido['detalle']}")
                    conexion.sendall(b"si" if self.confirmar(pregunta) else b"no")
            except Exception as e:
                print(f"(Mensaje local no válido: {e!r})")

    def parar(self) -> None:
        """Para la tarea que esté haciendo la IA."""
        if self.cerebro is not None and self.cerebro.cancelar():
            print("  (parado por el usuario)")

    def al_arrancar(self) -> None:
        threading.Thread(target=self.bucle_voz, daemon=True).start()
        threading.Thread(target=self.rutina_al_encender, daemon=True).start()
        threading.Thread(target=self.bucle_recordatorios, daemon=True).start()
        self.poner_movil()
        if not MODO_TEXTO:
            threading.Thread(target=self.bucle_actualizaciones, daemon=True).start()
        if not MODO_TEXTO:
            self.tecla.cambiar(self.config.get("tecla_hablar", "ctrl+alt+j"))
            self.tecla_dictado.cambiar(self.config.get("tecla_dictado", "ctrl+alt+d"))
        # La voz del PC tarda unos segundos en cargarse: se carga ya, por detrás
        threading.Thread(target=voz.preparar_voz_local, args=(self.config, self.claves), daemon=True).start()
        try:
            self.iniciar_bandeja()
        except Exception as e:
            print(f"(Sin icono en la bandeja: {e!r})")
        if plataforma.arranque_automatico() is False and "abrir_al_encender" not in self.config:
            # La primera vez que se abre la app de Mac o Linux: que se abra sola al encender, como en Windows
            self.config["abrir_al_encender"] = plataforma.poner_arranque_automatico(True)
            ajustes.guardar(self.config)
        elif plataforma.arranque_automatico():
            plataforma.poner_arranque_automatico(True)  # por si Jarvis se ha movido o actualizado: que apunte aquí
        if plataforma.wayland() and not self.config.get("avisado_wayland"):
            self.config["avisado_wayland"] = True  # se avisa una vez
            ajustes.guardar(self.config)
            self.mensaje("sistema", "Estás en Wayland: Jarvis te oye y te contesta, pero dictar, usar el ratón y "
                                    "el teclado por ti y las teclas rápidas no funcionan en todas las ventanas. Para "
                                    "que funcione todo, al iniciar sesión elige «Ubuntu en Xorg» (la rueda de abajo "
                                    "a la derecha).")

    def poner_movil(self) -> None:
        """Enciende o apaga el enlace con la app del móvil, según Ajustes (ver movil.py)."""
        if self.movil is not None:
            self.movil.parar()
            self.movil = None
        if MODO_TEXTO or not self.config.get("movil_activo"):
            return
        if not movil.limpiar_codigo(self.claves.get("movil", "")):
            self.claves["movil"] = movil.codigo_nuevo()
            ajustes.guardar_claves(self.claves)
        try:
            servidor = movil.Servidor(self.claves["movil"], self.atender_movil)
            servidor.empezar()
            self.movil = servidor
        except OSError as e:
            self.mensaje("sistema", f"No he podido abrir el enlace con el móvil (puerto {movil.PUERTO}): {e}")

    def al_cerrar(self) -> bool:
        if self.saliendo or self.icono is None:
            self.saliendo = True
            return True
        self.ocultar()  # la X esconde la ventana; Jarvis sigue escuchando
        return False


class Api:
    """Funciones que la ventana (ui/app.js) puede llamar."""

    def __init__(self, app: App):
        self._app = app
        self._grabaciones: dict = {}  # al enseñarle tu voz: número de frase -> audio

    def estado_inicial(self):
        a = self._app
        return {"estado": a.estado, "pausado": a.pausado, "mensajes": a.mensajes, "motor": a.resumen_motor(),
                "tema": a.config.get("tema", "azul"), "efectos_3d": a.config.get("efectos_3d", True),
                "pantalla_completa": getattr(a, "en_pantalla_completa", False),
                "detector_local": a.config.get("detector_local", False),
                "sistema": plataforma.SISTEMA, "ingles": ingles.ACTIVO,
                "actualizacion": a.actualizacion and {"version": a.actualizacion["version"], "estado": "disponible"}}

    def traducciones(self):
        """Las frases de Jarvis en castellano e inglés, para que la ventana traduzca también lo que le llega."""
        return list(ingles.TEXTOS.items())

    def enviar(self, texto):
        if texto and texto.strip():
            threading.Thread(target=self._app.atender_desde_ventana, args=(texto,), daemon=True).start()

    def escuchar(self):
        return self._app.escuchar_ya()

    def alternar_pausa(self):
        return self._app.alternar_pausa()

    def parar(self):
        voz.callar()  # el botón Parar también le corta la voz
        threading.Thread(target=self._app.parar, daemon=True).start()

    def nuevo_chat(self):
        if self._app.cerebro is not None and self._app.cerebro.tiene_conversacion():
            self._app.nuevo_chat("botón")
        else:
            self._app.emitir({"tipo": "nuevo_chat", "motivo": "botón"})

    def responder_confirmacion(self, si):
        self._app.respuesta_confirmacion = bool(si)
        self._app.confirmacion.set()

    def sistema(self):
        import psutil

        datos = {"cpu": psutil.cpu_percent(interval=None), "ram": psutil.virtual_memory().percent}
        try:
            datos["disco"] = psutil.disk_usage(str(Path.home())).percent
        except Exception:
            pass
        try:  # lo que se baja y se sube ahora mismo, en KB/s
            red, ahora = psutil.net_io_counters(), time.time()
            antes = getattr(self, "_red_antes", None)
            self._red_antes = (red.bytes_recv, red.bytes_sent, ahora)
            if antes and ahora > antes[2]:
                datos["bajada"] = round((red.bytes_recv - antes[0]) / 1024 / (ahora - antes[2]), 1)
                datos["subida"] = round((red.bytes_sent - antes[1]) / 1024 / (ahora - antes[2]), 1)
        except Exception:
            pass
        bateria = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
        if bateria is not None:
            datos["bateria"] = round(bateria.percent)
            datos["cargando"] = bool(bateria.power_plugged)
        return datos

    def paneles(self):
        """Lo que enseñan los paneles de la ventana: el tiempo, lo pendiente y las órdenes de hoy."""
        c = self._app.config
        hoy = extras.ahorro_de_hoy(c)["hoy"]
        return {"tiempo": extras.tiempo_para_panel(c), "tiene_ciudad": bool(c.get("ciudad", "").strip()),
                "pendientes": extras.pendientes_para_panel(c), "hoy": hoy,
                "rutinas": list(c.get("rutinas", {}))[:6], "recuerdos": len(c.get("memoria", []))}

    def pantalla_completa(self):
        ventana = self._app.ventana
        if ventana is None:
            return False
        ventana.toggle_fullscreen()
        self._app.en_pantalla_completa = not getattr(self._app, "en_pantalla_completa", False)
        return self._app.en_pantalla_completa

    def abrir_atajo(self, nombre):
        resultado = acciones.abrir_atajo(nombre)
        if resultado.startswith("Error"):
            self._app.mensaje("sistema", resultado.removeprefix("Error: "))

    def abrir_web(self, url):
        if urllib.parse.urlparse(url).scheme in ("http", "https"):
            acciones.abrir_web(url)

    def obtener_ajustes(self):
        c, claves = self._app.config, self._app.claves
        return {
            "motor": c["motor"], "modelos": c["modelos"], "usar_chrome": c.get("usar_chrome", True),
            "idioma": c.get("idioma", "es-ES"), "atajos": c.get("atajos", {}),
            "esfuerzo": c.get("esfuerzo", "high"), "esfuerzos": cerebros.ESFUERZOS,
            "control_pc": c.get("control_pc", True),
            "nuevo_chat_al_cambiar_tema": c.get("nuevo_chat_al_cambiar_tema", True),
            "frase_espera": c.get("frase_espera", True), "tecla_hablar": c.get("tecla_hablar", "ctrl+alt+j"),
            "tecla_dictado": c.get("tecla_dictado", "ctrl+alt+d"),
            "detector_local": c.get("detector_local", False),
            "sensibilidad_jarvis": self._app.nivel_jarvis(),
            "actualizar_solo": c.get("actualizar_solo", True), "version": actualizar.version_actual(),
            "interrumpir_hablando": c.get("interrumpir_hablando", True),
            "actualizar_pide_clave": plataforma.ES_LINUX,
            "modelo_segun_dificultad": c.get("modelo_segun_dificultad", True), "ia_local": c.get("ia_local", False),
            "modelo_local": c.get("modelo_local", "qwen3:8b"), "ollama": self._estado_ollama(),
            "reservas_automaticas": c.get("reservas_automaticas", True),
            "oido_motor": c.get("oido_motor", "google"), "modelo_whisper": c.get("modelo_whisper", "small"),
            "whisper_instalado": voz.whisper_instalado(),
            "ciudad": c.get("ciudad", ""), "resumen_al_encender": c.get("resumen_al_encender", True),
            "noticias_resumen": c.get("noticias_resumen", True), "noticias_url": c.get("noticias_url", ""),
            "tratamiento": c.get("tratamiento", ""), "horarios": c.get("horarios", {}),
            "memoria_automatica": c.get("memoria_automatica", True), "wikipedia": c.get("wikipedia", True),
            "ahorro": extras.ahorro_de_hoy(c),
            "ultimo_gasto": cerebros.gasto_dicho(cerebros.ULTIMO_GASTO) if cerebros.ULTIMO_GASTO else "",
            "rutinas": c.get("rutinas", {}), "memoria": c.get("memoria", []), "tema": c.get("tema", "azul"),
            "efectos_3d": c.get("efectos_3d", True),
            "pantalla_completa": c.get("pantalla_completa", False),
            "voz_motor": c.get("voz_motor", "elevenlabs"), "voz_microsoft": c.get("voz_microsoft", voz.VOZ_POR_DEFECTO),
            "voz_grave": c.get("voz_grave", False), "voz_elevenlabs": c.get("voz_elevenlabs") or voz.VOZ_JARVIS,
            "voz_elevenlabs_nombre": c.get("voz_elevenlabs_nombre") or "Jarvis", "voces_microsoft": voz.VOCES_MICROSOFT,
            "voz_local_instalada": voz.voz_local_instalada(), "nvidia": voz.hay_nvidia(),
            "perfiles_chrome": plataforma.perfiles_chrome(), "perfil_chrome": c.get("perfil_chrome", ""),
            "movil": self._estado_movil(),
            "voz_aprendida": personal.info(),
            "tiene_clave": {m: bool(claves.get(m)) for m in self.CLAVES},
            # Cómo acaba cada clave guardada, para saber cuál es sin enseñarla entera
            "final_clave": {m: claves[m].strip()[-4:] for m in self.CLAVES if len((claves.get(m) or "").strip()) > 8},
            "motores": cerebros.MOTORES,
            "sistema": plataforma.SISTEMA, "abrir_al_encender": plataforma.arranque_automatico(),
            "programas": {"claude": bool(plataforma.buscar_claude()), "codex": bool(cerebros._buscar_codex()),
                          "ollama": plataforma.ollama_instalado()},
        }

    def _estado_movil(self) -> dict:
        a = self._app
        servidor = getattr(a, "movil", None)
        return {"activo": bool(a.config.get("movil_activo")), "funcionando": servidor is not None,
                "codigo": movil.codigo_bonito(a.claves.get("movil", "")), "ip": movil.ip_local(),
                "puerto": movil.PUERTO, "ultimo": servidor.ultimo_movil if servidor else ""}

    def movil_otro_codigo(self):
        """Código nuevo: los móviles emparejados con el anterior dejan de funcionar."""
        a = self._app
        a.claves["movil"] = movil.codigo_nuevo()
        ajustes.guardar_claves(a.claves)
        if a.config.get("movil_activo"):
            a.poner_movil()
        return self._estado_movil()

    def instalar_programa(self, nombre):
        """Mac y Linux: abre una terminal con el instalador oficial de Claude Code, Codex u Ollama."""
        if nombre not in plataforma.INSTALAR:
            return {"ok": False, "error": "no sé instalar eso"}
        if nombre == "codex" and not plataforma.buscar_programa("npm"):
            self.abrir_web("https://nodejs.org/es/download")
            return {"ok": False, "error": "antes instala Node.js (te abro su web)"}
        if not plataforma.instalar(nombre):
            return {"ok": False, "error": "no encuentro ninguna terminal para instalarlo"}
        return {"ok": True}

    @staticmethod
    def _estado_ollama() -> dict:
        modelos = enrutador.ollama_modelos(tiempo=1)
        return {"abierto": modelos is not None, "modelos": modelos or []}

    @staticmethod
    def _ajustes_voz(datos: dict) -> dict:
        motor = datos.get("voz_motor")
        return {
            "voz_motor": motor if motor in ("local", "microsoft", "elevenlabs", "windows") else "elevenlabs",
            "voz_microsoft": datos.get("voz_microsoft") if datos.get("voz_microsoft") in voz.VOCES_MICROSOFT
            else voz.VOZ_POR_DEFECTO,
            "voz_grave": bool(datos.get("voz_grave")),
            "voz_elevenlabs": (datos.get("voz_elevenlabs") or "").strip() or voz.VOZ_JARVIS,
            "voz_elevenlabs_nombre": (datos.get("voz_elevenlabs_nombre") or "").strip() or "Jarvis",
        }

    def listar_voces(self, clave):
        """Las voces de tu cuenta de ElevenLabs (con la clave que acabas de pegar o la guardada)."""
        clave = (clave or "").strip() or self._app.claves.get("elevenlabs")
        if not clave:
            return {"ok": False, "error": "Pega primero tu clave de ElevenLabs."}
        try:
            voces, recomendada = voz.voces_elevenlabs(clave)
            return {"ok": True, "voces": voces, "recomendada": recomendada}
        except voz.ErrorVoz as e:
            return {"ok": False, "error": str(e)}
        except Exception as e:
            return {"ok": False, "error": f"No he podido consultar las voces: {e}"}

    def probar_voz(self, datos):
        """Dice una frase con la voz elegida en los ajustes (aunque aún no se haya guardado)."""
        a = self._app
        config = {**a.config, **self._ajustes_voz(datos or {})}
        claves = dict(a.claves)
        if (datos or {}).get("clave_elevenlabs", "").strip():
            claves["elevenlabs"] = datos["clave_elevenlabs"].strip()
        voz.preparar_hilo()
        try:
            voz.decir_con(config["voz_motor"], ingles.traducir(voz.FRASE_PRUEBA), config, claves)
            return {"ok": True}
        except voz.ErrorVoz as e:
            return {"ok": False, "error": str(e)}
        except Exception as e:
            return {"ok": False, "error": f"No he podido probar la voz: {e}"}

    def estado_voz_local(self):
        """Para Ajustes: si la voz del PC está cargada y si usa la tarjeta NVIDIA o el procesador."""
        return voz.servidor_local.estado()

    def arreglar_voz_local(self):
        """La reinstala con PyTorch para tu tarjeta NVIDIA (en una ventana) y la vuelve a cargar."""
        if not plataforma.ES_WINDOWS:
            return {"ok": False, "error": "La voz de Jarvis en tu PC, por ahora, solo está en Windows."}
        a = self._app

        def al_acabar(bien, texto):
            a.mensaje("sistema", texto)
            a.emitir({"tipo": "voz_local_arreglada", "ok": bien, "texto": texto})

        try:
            voz.servidor_local.arreglar(al_acabar)
        except Exception as e:
            return {"ok": False, "error": f"No he podido abrir el instalador: {e}"}
        return {"ok": True}

    # ---- Enseñarle tu voz: dices «Jarvis» unas veces y aprende a reconocerte (personal.py)

    def ensenar_empezar(self):
        a = self._app
        a.ensenando, a.ensenando_hasta = True, time.time() + 180
        self._grabaciones = {}
        frases = personal.que_decir(a.config.get("idioma", "es-ES"))
        return {"frases": frases, "con_jarvis": ["jarvis" in f.lower() for f in frases],
                "segundos": personal.SEGUNDOS, "segundos_frase": personal.SEGUNDOS_FRASE}

    def ensenar_grabar(self, n):
        """Graba la frase n (unos segundos) y dice si vale."""
        frases = personal.que_decir(self._app.config.get("idioma", "es-ES"))
        if not self._app.ensenando or not 0 <= int(n) < len(frases):
            return {"ok": False, "problema": "Vuelve a empezar."}
        n = int(n)
        self._app.ensenando_hasta = time.time() + 180
        jarvis = "jarvis" in frases[n].lower()
        try:
            audio = personal.grabar(personal.SEGUNDOS if jarvis else personal.SEGUNDOS_FRASE)
        except Exception as e:
            return {"ok": False, "problema": f"No puedo usar el micrófono: {e}"}
        problema = personal.revisar(audio, jarvis)
        if not problema:
            self._grabaciones[n] = audio
        return {"ok": not problema, "problema": problema}

    def ensenar_terminar(self):
        """Aprende con lo grabado (en segundo plano: avisa con «ensenar_avance» y «ensenar_hecho»)."""
        a = self._app
        frases = personal.que_decir(a.config.get("idioma", "es-ES"))
        if len(self._grabaciones) < len(frases):
            return {"ok": False, "error": "Faltan grabaciones."}
        orden = sorted(self._grabaciones)
        grabaciones = [self._grabaciones[i] for i in orden]
        con_jarvis = ["jarvis" in frases[i].lower() for i in orden]
        a.ensenando_hasta = time.time() + 900

        def aprender():
            try:
                r = personal.entrenar(grabaciones, con_jarvis, a.config.get("sensibilidad_jarvis", "alta"),
                                      lambda t: a.emitir({"tipo": "ensenar_avance", "texto": t}))
                a.config["detector_local"] = True  # lo aprendido lo usa el detector en el PC
                ajustes.guardar(a.config)
                if a.oido is not None:
                    a.oido.detector = None
                    a.oido.usar_detector(True)
                a.emitir({"tipo": "ensenar_hecho", "ok": True, **{k: r[k] for k in ("antes", "despues", "pruebas")},
                          "info": personal.info()})
            except Exception as e:
                print(f"(Enseñar la voz: {e!r})")
                a.emitir({"tipo": "ensenar_hecho", "ok": False, "error": f"No he podido aprender tu voz: {e}"})
            finally:
                a.ensenando = False
                self._grabaciones = {}

        threading.Thread(target=aprender, daemon=True).start()
        return {"ok": True}

    def ensenar_cancelar(self):
        self._app.ensenando = False
        self._grabaciones = {}

    def borrar_voz_aprendida(self):
        personal.borrar()
        a = self._app
        if a.oido is not None and a.oido.detector is not None:
            a.oido.detector = None
            a.oido.usar_detector(a.config.get("detector_local", False))
        return {"ok": True}

    def listar_modelos(self, motor, clave):
        clave = (clave or "").strip() or self._app.claves.get(motor)
        try:
            modelos = cerebros.listar_modelos(motor, clave)
            return {"ok": True, "modelos": modelos, "recomendado": cerebros.modelo_recomendado(motor, modelos)}
        except cerebros.ErrorCerebro as e:
            return {"ok": False, "error": str(e)}
        except Exception as e:
            return {"ok": False, "error": f"No he podido consultar los modelos: {e}"}

    CLAVES = [*cerebros.MOTORES, "playwright", "brave", "elevenlabs"]

    def borrar_clave(self, nombre):
        """Quita una clave guardada (la de ElevenLabs, la de la IA…), por si se puso mal."""
        a = self._app
        if nombre not in self.CLAVES:
            return {"ok": False, "error": "No conozco esa clave."}
        a.claves.pop(nombre, None)
        ajustes.guardar_claves({k: v for k, v in a.claves.items() if v})
        if nombre == "elevenlabs":
            voz._avisado.discard("elevenlabs")
            voz._descanso.pop("elevenlabs", None)
        return {"ok": True}

    def guardar_ajustes(self, datos):
        a = self._app
        motor = datos.get("motor", "claude_code")
        if motor not in cerebros.MOTORES:
            return {"ok": False, "error": "Motor desconocido."}
        nueva_elevenlabs = (datos.get("clave_elevenlabs") or "").strip()
        if nueva_elevenlabs and nueva_elevenlabs != a.claves.get("elevenlabs"):
            mala = voz.clave_elevenlabs_mala(nueva_elevenlabs)
            if mala:  # no se guarda nada: así no se queda una clave que no vale
                return {"ok": False, "error": mala, "campo": "clave-elevenlabs"}
        nuevas = {motor: datos.get("clave"), "playwright": datos.get("clave_playwright"), "brave": datos.get("clave_brave"),
                  "elevenlabs": datos.get("clave_elevenlabs")}
        for reserva in ("groq", "gemini"):  # claves gratis para la reserva (ver enrutador.py)
            if (datos.get(f"clave_reserva_{reserva}") or "").strip() and not (nuevas.get(reserva) or "").strip():
                nuevas[reserva] = datos[f"clave_reserva_{reserva}"]
        nuevas = {k: v.strip() for k, v in nuevas.items() if (v or "").strip()}
        if nuevas:
            a.claves.update(nuevas)
            ajustes.guardar_claves({k: v for k, v in a.claves.items() if v})
        a.config["motor"] = motor
        a.config["modelos"][motor] = (datos.get("modelo") or "").strip()
        a.config["usar_chrome"] = bool(datos.get("usar_chrome", True))
        movil_antes = bool(a.config.get("movil_activo"))
        a.config["movil_activo"] = bool(datos.get("movil_activo", movil_antes))
        if a.config["movil_activo"] != movil_antes:
            a.poner_movil()
        perfil = datos.get("perfil_chrome", a.config.get("perfil_chrome", ""))
        if perfil == "" or any(p["carpeta"] == perfil for p in plataforma.perfiles_chrome()):
            a.config["perfil_chrome"] = perfil
        a.config["control_pc"] = bool(datos.get("control_pc", True))
        a.config["idioma"] = datos.get("idioma") if datos.get("idioma") in IDIOMAS else "es-ES"
        ingles.activar(a.config)
        if datos.get("esfuerzo") in cerebros.ESFUERZOS:
            a.config["esfuerzo"] = datos["esfuerzo"]
        a.config["nuevo_chat_al_cambiar_tema"] = bool(datos.get("nuevo_chat_al_cambiar_tema", True))
        a.config["frase_espera"] = bool(datos.get("frase_espera", True))
        if datos.get("tecla_hablar") in teclas.TECLAS:
            a.config["tecla_hablar"] = datos["tecla_hablar"]
            a.tecla.cambiar(a.config["tecla_hablar"])
        if plataforma.arranque_automatico() is not None and "abrir_al_encender" in datos:
            a.config["abrir_al_encender"] = bool(datos["abrir_al_encender"])
            plataforma.poner_arranque_automatico(a.config["abrir_al_encender"])
        if datos.get("tecla_dictado") in teclas.TECLAS and (not datos["tecla_dictado"]
                                                           or datos["tecla_dictado"] != a.config.get("tecla_hablar")):
            a.config["tecla_dictado"] = datos["tecla_dictado"]
            a.tecla_dictado.cambiar(a.config["tecla_dictado"])
        a.config["detector_local"] = bool(datos.get("detector_local", False))
        a.config["actualizar_solo"] = bool(datos.get("actualizar_solo", True))
        a.config["interrumpir_hablando"] = bool(datos.get("interrumpir_hablando", True))
        a.config["efectos_3d"] = bool(datos.get("efectos_3d", True))
        a.config["pantalla_completa"] = bool(datos.get("pantalla_completa", False))
        if datos.get("sensibilidad_jarvis") in despertar.NIVELES:
            a.config["sensibilidad_jarvis"] = datos["sensibilidad_jarvis"]
            if a.oido is not None:
                a.preparar_oido()
        a.config["modelo_segun_dificultad"] = bool(datos.get("modelo_segun_dificultad", True))
        a.config["ia_local"] = bool(datos.get("ia_local", False))
        a.config["modelo_local"] = (datos.get("modelo_local") or "").strip() or "qwen3:8b"
        a.config["reservas_automaticas"] = bool(datos.get("reservas_automaticas", True))
        ciudad = " ".join((datos.get("ciudad") or "").split())
        if normalizar(ciudad) != normalizar(a.config.get("ciudad", "")):
            a.config["ciudad"], a.config["ciudad_coordenadas"] = ciudad, {}
        a.config["resumen_al_encender"] = bool(datos.get("resumen_al_encender", True))
        a.config["noticias_resumen"] = bool(datos.get("noticias_resumen", True))
        url = (datos.get("noticias_url") or "").strip()
        a.config["noticias_url"] = url if url.startswith(("https://", "http://")) else ""
        a.config["tratamiento"] = " ".join(str(datos.get("tratamiento") or "").split())[:40]
        a.config["memoria_automatica"] = bool(datos.get("memoria_automatica", True))
        a.config["wikipedia"] = bool(datos.get("wikipedia", True))
        a.config["oido_motor"] = "whisper" if datos.get("oido_motor") == "whisper" else "google"
        if datos.get("modelo_whisper") in voz.MODELOS_WHISPER:
            a.config["modelo_whisper"] = datos["modelo_whisper"]
        if datos.get("tema") in ("azul", "rojo"):
            a.config["tema"] = datos["tema"]
        a.config.update(self._ajustes_voz(datos))
        voz._avisado.clear()  # con la voz nueva, que vuelva a avisar y a intentarlo
        voz._descanso.clear()
        a.config["rutinas"] = {k.strip(): v.strip() for k, v in (datos.get("rutinas") or {}).items()
                               if k.strip() and v.strip()}
        horarios = {}
        for nombre, h in (datos.get("horarios") or {}).items():
            limpio = extras.horario_valido(h)
            if limpio and nombre.strip() in a.config["rutinas"]:
                horarios[nombre.strip()] = limpio
        ahora = datetime.datetime.now()
        hechos = a.config.setdefault("horarios_hechos", {})
        for nombre, h in horarios.items():  # hora nueva o cambiada: hoy toca solo si aún no ha pasado
            if a.config.get("horarios", {}).get(nombre) != h:
                if h["hora"] <= f"{ahora:%H:%M}":
                    hechos[nombre] = ahora.date().isoformat()
                else:
                    hechos.pop(nombre, None)
        a.config["horarios"] = horarios
        if isinstance(datos.get("memoria"), list):
            a.config["memoria"] = [m.strip() for m in datos["memoria"] if isinstance(m, str) and m.strip()]
        a.config["atajos"] = {k.strip(): v.strip() for k, v in (datos.get("atajos") or {}).items()
                              if k.strip() and v.strip()}
        ajustes.guardar(a.config)
        threading.Thread(target=voz.preparar_voz_local, args=(a.config, a.claves), daemon=True).start()
        if a.oido is not None:
            a.oido.idioma = a.config["idioma"]
            diccionario.precargar(a.config["idioma"])
            a.preparar_oido()  # tus atajos y rutinas nuevos, a su vocabulario
            a.oido.usar_detector(a.config["detector_local"])
            anterior = a.oido.whisper
            a.oido.usar_whisper(a.config["oido_motor"] == "whisper", a.config.get("modelo_whisper", "small"))
            if a.oido.whisper is not anterior:
                a._avisar_whisper()
            if a.oido.error_detector:
                a.mensaje("sistema", a.oido.error_detector)
        with a.ocupado:
            habia_chat = a.cerebro is not None and a.cerebro.tiene_conversacion()
            a.crear_cerebro()
        if habia_chat:
            a.emitir({"tipo": "nuevo_chat", "motivo": "ajustes cambiados"})
        a.emitir({"tipo": "motor", "valor": a.resumen_motor()})
        return {"ok": True, "aviso": ingles.traducir(a.error_cerebro), "movil": self._estado_movil(),
                "ingles": ingles.ACTIVO}

    def minimizar(self):
        if self._app.ventana is not None:
            self._app.ventana.minimize()

    def ocultar(self):
        self._app.ocultar()

    def salir(self):
        threading.Thread(target=self._app.salir, daemon=True).start()

    def actualizar_ahora(self):
        threading.Thread(target=self._app.actualizar_ahora, daemon=True).start()

    def buscar_actualizacion(self):
        return self._app.buscar_actualizacion(a_mano=True)


def cerrar_proceso_en(segundos: float) -> None:
    """Por si algo se queda colgado al salir: el proceso se cierra solo pasado ese tiempo."""
    def cerrar():
        time.sleep(segundos)
        print("(Cerrando a la fuerza: algo no acababa)")
        sys.stdout.flush()
        os._exit(0)

    threading.Thread(target=cerrar, daemon=True).start()


def dibujar_icono(color):
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, 62, 62), outline=color, width=5)
    d.ellipse((18, 18, 46, 46), fill=color)
    return img


def modo_texto() -> None:
    app = App()
    # Para que las herramientas del PC puedan pedir permiso también en modo texto
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        servidor.bind(("127.0.0.1", PUERTO))
        servidor.listen()
        threading.Thread(target=app.escuchar_otras_instancias, args=(servidor,), daemon=True).start()
    except OSError:
        print("Aviso: hay otro Jarvis abierto; las herramientas le pedirán permiso a ese.")
    print(f"Modo texto con {app.resumen_motor()['nombre']}. Escribe una orden (o 'salir').")
    if app.error_cerebro:
        print("Aviso:", app.error_cerebro)
    while True:
        try:
            orden = input("Tú: ").strip()
        except EOFError:
            orden = "salir"
        if orden.lower() in ("salir", "exit", "quit"):
            if app.cerebro is not None:
                app.cerebro.cerrar()
            break
        if orden:
            if orden.lower() == "nuevo":
                app.nuevo_chat("a mano")
                continue
            app.atender(app.quitar_jarvis(orden) or orden, nueva_interaccion=True)


def main() -> None:
    if MODO_TEXTO:
        modo_texto()
        return

    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        servidor.bind(("127.0.0.1", PUERTO))
        servidor.listen()
    except OSError:
        # Ya hay un Jarvis abierto: que enseñe su ventana y este se cierra
        try:
            with socket.create_connection(("127.0.0.1", PUERTO), timeout=2) as s:
                s.sendall(b"mostrar")
        except OSError:
            pass
        return

    import webview

    if plataforma.ES_WINDOWS:
        # Que la barra de tareas muestre Jarvis con su logo y no «Python» (Jarvis va con pythonw.exe)
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ID_WINDOWS)
        except Exception as e:
            print(f"(Icono de la barra de tareas: {e!r})")
    app = App()
    threading.Thread(target=app.escuchar_otras_instancias, args=(servidor,), daemon=True).start()
    app.ventana = webview.create_window(
        "Jarvis", url=str(BASE / "ui" / "index.html"), js_api=Api(app),
        width=1280, height=780, min_size=(1000, 660), frameless=True, easy_drag=False,
        fullscreen=bool(app.config.get("pantalla_completa", False)),
        background_color="#030a12",
        # Al encender el PC arranca escondido junto al reloj; en Mac y Linux, minimizado (puede no haber bandeja)
        hidden="--oculto" in sys.argv and plataforma.ES_WINDOWS,
        minimized="--oculto" in sys.argv and not plataforma.ES_WINDOWS,
    )
    app.en_pantalla_completa = bool(app.config.get("pantalla_completa", False))
    app.ventana.events.closing += app.al_cerrar
    # En Linux la app lleva Qt (no GTK): así no intenta antes GTK y no ensucia el registro
    opciones = {"debug": "--debug" in sys.argv, "gui": "qt" if plataforma.ES_LINUX and plataforma.CONGELADO else None}
    logo = next((r for r in (BASE / "jarvis.ico", BASE / "instalador" / "jarvis.ico") if r.exists()), None)
    if logo and plataforma.ES_WINDOWS and "icon" in inspect.signature(webview.start).parameters:
        opciones["icon"] = str(logo)  # el logo de la ventana y de la barra de tareas
    webview.start(app.al_arrancar, **opciones)
    app.saliendo = True
    cerrar_proceso_en(4)
    voz.servidor_local.parar()
    if app.cerebro is not None:  # la IA, si estaba a medias (en Mac se cierra con Cmd + Q, sin pasar por salir)
        try:
            app.cerebro.cancelar()
        except Exception:
            pass
    if app.icono is not None:
        app.icono.stop()
    print("Jarvis apagado.")
    # Que no se quede nada abierto por detrás (el micrófono, algún hilo que no acaba)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
