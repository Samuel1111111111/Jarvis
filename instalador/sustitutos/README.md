# Sustitutos (solo para la app de Mac y Linux)

Librerías vacías que ocupan el sitio de otras muy grandes que Jarvis no llega a usar. Así la app ocupa unos
220 MB menos. `jarvis.spec` las pone por delante de las de verdad.

- `av` (PyAV, 120 MB): faster-whisper la importa para leer archivos de audio, pero Jarvis le da el audio ya en
  números, así que nunca la usa.
- `scipy` y `sklearn` (90 MB): openWakeWord las importa para entrenar verificadores propios, algo que Jarvis no
  hace (solo usa el modelo «hey jarvis» que trae).
- `mouseinfo`: pyautogui la importa para una ventanita de ayuda; la de verdad necesita tkinter (que la app no
  lleva) y, sin él, cierra el programa.

Si algo las llegara a usar, dan un error claro en lugar de fallar en silencio.
