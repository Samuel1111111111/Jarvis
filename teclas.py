"""Una tecla para hablarle a Jarvis sin decir «Jarvis»: funciona aunque la ventana esté escondida.

Usa RegisterHotKey de Windows (sin instalar nada). Si otro programa ya usa esa combinación, se avisa.
"""

import ctypes
import sys
import threading

MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x1, 0x2, 0x4000
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012

# Ctrl+Espacio no: lo usan VS Code y el cambio de idioma del teclado
TECLAS = {"ctrl+alt+j": (MOD_CONTROL | MOD_ALT, 0x4A), "ctrl+alt+space": (MOD_CONTROL | MOD_ALT, 0x20),
          "f9": (0, 0x78), "ctrl+alt+d": (MOD_CONTROL | MOD_ALT, 0x44), "f8": (0, 0x77), "": None}
NOMBRES = {"ctrl+alt+j": "Ctrl + Alt + J", "ctrl+alt+space": "Ctrl + Alt + Espacio", "f9": "F9",
           "ctrl+alt+d": "Ctrl + Alt + D", "f8": "F8"}


class TeclaGlobal:
    def __init__(self, al_pulsar, al_fallar=lambda combinacion: None):
        self.al_pulsar = al_pulsar
        self.al_fallar = al_fallar
        self.hilo: threading.Thread | None = None
        self.id_hilo: int | None = None

    def cambiar(self, combinacion: str) -> None:
        """Deja de escuchar la tecla de antes y escucha esta («» para ninguna)."""
        self.parar()
        if sys.platform != "win32" or not TECLAS.get(combinacion):
            return
        listo = threading.Event()
        self.hilo = threading.Thread(target=self._bucle, args=(combinacion, listo), daemon=True)
        self.hilo.start()
        listo.wait(2)

    def parar(self) -> None:
        if self.id_hilo is not None:
            ctypes.windll.user32.PostThreadMessageW(self.id_hilo, WM_QUIT, 0, 0)
            if self.hilo is not None:
                self.hilo.join(2)
        self.id_hilo = self.hilo = None

    def _bucle(self, combinacion: str, listo: threading.Event) -> None:
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        modificadores, tecla = TECLAS[combinacion]
        if not user32.RegisterHotKey(None, 1, modificadores | MOD_NOREPEAT, tecla):
            listo.set()
            self.al_fallar(combinacion)
            return
        self.id_hilo = ctypes.windll.kernel32.GetCurrentThreadId()
        listo.set()
        mensaje = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(mensaje), None, 0, 0) > 0:
                if mensaje.message == WM_HOTKEY:
                    threading.Thread(target=self.al_pulsar, daemon=True).start()
        finally:
            user32.UnregisterHotKey(None, 1)
