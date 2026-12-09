@echo off
REM Abre Jarvis viendo lo que pasa (para probar o si algo falla)
cd /d "%~dp0"
.venv\Scripts\python jarvis.py %*
pause
