"""Sustituto vacío de scikit-learn (ver README.md de la carpeta de arriba)."""


class _NoDisponible:
    def __init__(self, *args, **kwargs):
        raise RuntimeError("Esta app de Jarvis no entrena modelos (no hace falta para «Hey Jarvis»).")
