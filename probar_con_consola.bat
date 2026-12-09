@echo off
REM Abre Jarvis viendo en esta ventana todo lo que pasa (para probar o si algo falla).
REM Cierra antes el otro Jarvis (icono junto al reloj, Salir).
cd /d "%~dp0"
.venv\Scripts\python jarvis.py %*
pause
