"""Sustituto de mouseinfo: pyautogui la importa para una ventanita de ayuda que Jarvis no usa.

La de verdad necesita tkinter y, si no lo encuentra, cierra el programa entero.
"""


def MouseInfoWindow(*args, **kwargs):
    raise RuntimeError("mouseinfo no está incluida en esta app")
