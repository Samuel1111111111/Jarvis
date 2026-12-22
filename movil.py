"""Jarvis en el móvil: la app de Android le pregunta a este PC por la wifi de casa (si lo activas en Ajustes).

Así el móvil usa la misma IA que el PC (tu plan de Claude, tus atajos, tu memoria) y puede pedirle cosas al PC
(«pon música en el PC», «apaga la pantalla»).

Seguridad:
- Está apagado hasta que lo activas, y solo escucha en tu red (no se abre nada hacia internet).
- Se empareja con un código de 12 letras que se ve en Ajustes (60 bits). El código no viaja nunca: con él, el
  móvil y el PC sacan dos claves, una para cifrar y otra para firmar.
- Cada mensaje va cifrado (HMAC-SHA256 en modo contador) y firmado (HMAC-SHA256), con la hora y un número que
  no se repite: no se puede leer, cambiar ni volver a enviar. Si alguien prueba códigos, se le ignora un rato.
- Cambiar el código (botón «Otro código») desempareja los móviles que hubiera.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PUERTO = 47823  # el mismo para TCP (las órdenes) y UDP (para que el móvil encuentre el PC)
VERSION = "1"
LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin I, O, 0 ni 1, que se confunden
MAXIMO = 64 * 1024
MARGEN = 120  # segundos de diferencia de hora que se aceptan entre el móvil y el PC


def codigo_nuevo() -> str:
    return "".join(secrets.choice(LETRAS) for _ in range(12))


def limpiar_codigo(codigo: str) -> str:
    return "".join(c for c in (codigo or "").upper() if c in LETRAS)


def codigo_bonito(codigo: str) -> str:
    c = limpiar_codigo(codigo)
    return "-".join(c[i:i + 4] for i in range(0, len(c), 4))


def claves_de(codigo: str) -> tuple[bytes, bytes]:
    base = hashlib.sha256(("jarvis-movil-1:" + limpiar_codigo(codigo)).encode()).digest()
    return (hmac.new(base, b"cifrar", hashlib.sha256).digest(),
            hmac.new(base, b"firmar", hashlib.sha256).digest())


def _flujo(clave: bytes, nonce: bytes, largo: int) -> bytes:
    trozos, i = [], 0
    while sum(map(len, trozos)) < largo:
        trozos.append(hmac.new(clave, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest())
        i += 1
    return b"".join(trozos)[:largo]


def _xor(datos: bytes, flujo: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(datos, flujo))


def _firma(clave: bytes, *partes: str) -> str:
    return hmac.new(clave, "|".join(partes).encode(), hashlib.sha256).hexdigest()


def sellar(claves: tuple[bytes, bytes], datos: dict, en_respuesta_a: str = "") -> dict:
    """Cifra y firma un mensaje. en_respuesta_a: el nonce de la pregunta (para las respuestas del PC)."""
    cifrar, firmar = claves
    nonce = os.urandom(16)
    texto = json.dumps(datos, ensure_ascii=False).encode()
    c = base64.b64encode(_xor(texto, _flujo(cifrar, nonce, len(texto)))).decode()
    t, n = str(int(time.time() * 1000)), nonce.hex()
    tipo = "v1r" if en_respuesta_a else "v1"
    partes = (tipo, en_respuesta_a, t, n, c) if en_respuesta_a else (tipo, t, n, c)
    return {"v": 1, "t": t, "n": n, "c": c, "m": _firma(firmar, *partes)}


class MensajeMalo(Exception):
    pass


def abrir(claves: tuple[bytes, bytes], sobre: dict, en_respuesta_a: str = "", ahora: float | None = None) -> dict:
    """Comprueba la firma y la hora, y descifra. MensajeMalo si algo no cuadra."""
    cifrar, firmar = claves
    try:
        t, n, c, m = (str(sobre[k]) for k in ("t", "n", "c", "m"))
        nonce = bytes.fromhex(n)
    except (KeyError, TypeError, ValueError):
        raise MensajeMalo("formato")
    tipo = "v1r" if en_respuesta_a else "v1"
    partes = (tipo, en_respuesta_a, t, n, c) if en_respuesta_a else (tipo, t, n, c)
    if len(nonce) != 16 or not hmac.compare_digest(_firma(firmar, *partes), m):
        raise MensajeMalo("firma")
    ahora = time.time() if ahora is None else ahora
    if not t.isdigit() or abs(int(t) / 1000 - ahora) > MARGEN:
        raise MensajeMalo("hora")
    cifrado = base64.b64decode(c)
    return json.loads(_xor(cifrado, _flujo(cifrar, nonce, len(cifrado))).decode())


def ip_local() -> str:
    """La IP del PC en la wifi o el cable de casa (la que el móvil tiene que buscar)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no envía nada: solo elige la tarjeta de red
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Servidor:
    """atender(orden: str, ca: bool) -> str: lo que contesta Jarvis (sin hablar en el PC)."""

    def __init__(self, codigo: str, atender, nombre: str = "", puerto: int | None = None):
        self.claves = claves_de(codigo)
        self.atender = atender
        self.nombre = nombre or socket.gethostname()
        self.puerto = puerto or PUERTO
        self.vistos: dict[str, float] = {}  # nonces ya usados (5 min)
        self.fallos: list[float] = []
        self.bloqueado_hasta = 0.0
        self.cerrojo = threading.Lock()
        self.http: ThreadingHTTPServer | None = None
        self.udp: socket.socket | None = None
        self.ultimo_movil = ""  # para Ajustes: «Último móvil: Pixel 7, a las 18:02»

    # ---- comprobaciones
    def _nonce_nuevo(self, n: str) -> bool:
        ahora = time.time()
        with self.cerrojo:
            for k in [k for k, v in self.vistos.items() if ahora - v > MARGEN * 2 + 60]:
                del self.vistos[k]
            if n in self.vistos:
                return False
            self.vistos[n] = ahora
            return True

    def _fallo(self) -> None:
        ahora = time.time()
        with self.cerrojo:
            self.fallos = [f for f in self.fallos if ahora - f < 60] + [ahora]
            if len(self.fallos) >= 20:  # alguien probando códigos: un rato sin hacer caso a nadie
                self.bloqueado_hasta = ahora + 60

    def responder(self, cuerpo: bytes) -> tuple[int, dict]:
        if time.time() < self.bloqueado_hasta:
            return 429, {"error": "espera"}
        try:
            sobre = json.loads(cuerpo)
            datos = abrir(self.claves, sobre)
            if not isinstance(datos, dict):
                raise MensajeMalo("formato")
        except (MensajeMalo, ValueError, TypeError) as e:
            if str(e) == "hora":  # el código es bueno, pero el reloj del móvil o del PC va mal: que lo diga
                return 403, {"error": "hora"}
            self._fallo()
            return 403, {"error": "código"}
        if not self._nonce_nuevo(sobre["n"]):
            return 403, {"error": "repetido"}
        tipo = datos.get("tipo", "orden")
        movil = str(datos.get("movil") or "el móvil")[:40]
        self.ultimo_movil = f"{movil}, a las {time.strftime('%H:%M')}"
        if tipo == "hola":
            respuesta = {"ok": True, "nombre": self.nombre}
        elif tipo == "orden" and isinstance(datos.get("orden"), str) and datos["orden"].strip():
            try:
                texto = self.atender(datos["orden"].strip()[:2000], datos.get("lengua") == "ca")
                respuesta = {"ok": True, "respuesta": texto}
            except Exception as e:
                respuesta = {"ok": False, "respuesta": f"Algo ha fallado en el PC: {e}"}
        else:
            respuesta = {"ok": False, "respuesta": "No te he entendido."}
        return 200, sellar(self.claves, respuesta, en_respuesta_a=sobre["n"])

    # ---- red
    def empezar(self) -> None:
        servidor = self

        class Manejador(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            timeout = 60  # una conexión abierta sin decir nada no se queda para siempre

            def log_message(self, *a):
                pass

            def _enviar(self, codigo: int, datos: dict) -> None:
                cuerpo = json.dumps(datos).encode()
                self.send_response(codigo)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)

            def do_GET(self):
                if self.path == "/jarvis":  # para ver que hay un Jarvis (sin nada privado)
                    self._enviar(200, {"jarvis": True, "v": VERSION})
                else:
                    self._enviar(404, {})

            def do_POST(self):
                largo = self.headers.get("Content-Length") or "0"
                largo = int(largo) if largo.isascii() and largo.isdigit() else 0
                if self.path != "/jarvis" or not 0 < largo <= MAXIMO:
                    self._enviar(400, {})
                    return
                self._enviar(*servidor.responder(self.rfile.read(largo)))

        self.http = ThreadingHTTPServer(("0.0.0.0", self.puerto), Manejador)
        self.http.daemon_threads = True
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        try:
            self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.udp.bind(("0.0.0.0", self.puerto))
            threading.Thread(target=self._bucle_udp, daemon=True).start()
        except OSError:
            self.udp = None  # sin búsqueda automática: se pone la IP a mano en el móvil

    def _bucle_udp(self) -> None:
        while self.udp is not None:
            try:
                datos, quien = self.udp.recvfrom(256)
            except AttributeError:  # apagado justo ahora
                return
            except OSError:  # Windows da error si el móvil al que se contestó ya no estaba: se sigue escuchando
                if self.udp is None:
                    return
                time.sleep(0.2)
                continue
            if datos.strip() == b"jarvis-busca":
                nombre = self.nombre.replace("\n", " ")[:40]
                try:
                    self.udp.sendto(f"jarvis-aqui {self.puerto} {nombre}".encode(), quien)
                except OSError:
                    pass

    def parar(self) -> None:
        if self.http is not None:
            self.http.shutdown()
            self.http.server_close()
            self.http = None
        if self.udp is not None:
            u, self.udp = self.udp, None
            u.close()
