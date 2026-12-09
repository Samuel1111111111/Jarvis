# Instalador de Jarvis: deja todo listo y lo arranca en segundo plano.
$ErrorActionPreference = "Stop"
$carpeta = $PSScriptRoot
Set-Location $carpeta
Write-Host "=== Instalando Jarvis ===" -ForegroundColor Cyan

# 1. Python
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "Falta Python. Instala Python 3.12 marcando 'Add python.exe to PATH' y vuelve a abrir este instalador." -ForegroundColor Yellow
    Start-Process "https://www.python.org/downloads/"
    Read-Host "Pulsa Enter para salir"; exit 1
}
if (-not (Test-Path ".venv")) { py -3 -m venv .venv }
& .venv\Scripts\python.exe -m pip install --upgrade pip --quiet
& .venv\Scripts\python.exe -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) { Read-Host "Error instalando librerías. Pulsa Enter para salir"; exit 1 }

# 2. Claude Code (usa tu cuenta Pro; Jarvis lo usa por detrás)
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Host "Instalando Claude Code..." -ForegroundColor Cyan
    Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}
$estado = claude auth status --json | ConvertFrom-Json
if (-not $estado.loggedIn) {
    Write-Host "Inicia sesión con tu cuenta de Claude (la del plan Pro) en el navegador que se abre." -ForegroundColor Yellow
    claude auth login --claudeai
}

# 3. Conectar la extensión Claude in Chrome (solo la primera vez)
Write-Host ""
Write-Host "Ahora se abre Claude Code conectado a Chrome, para dar permisos a la extensión." -ForegroundColor Yellow
Write-Host " - Ten Chrome abierto con la extensión Claude in Chrome (misma cuenta)."
Write-Host " - Escribe:  abre google.com en Chrome   y acepta lo que te pida."
Write-Host " - Cuando se abra Google, escribe  /exit"
Read-Host "Pulsa Enter para empezar"
claude --chrome

# 4. Accesos directos: escritorio + arrancar con Windows (sin ventana)
$shell = New-Object -ComObject WScript.Shell
$destinos = @(
    "$([Environment]::GetFolderPath('Desktop'))\Jarvis.lnk",
    "$([Environment]::GetFolderPath('Startup'))\Jarvis.lnk"
)
foreach ($d in $destinos) {
    $acceso = $shell.CreateShortcut($d)
    $acceso.TargetPath = "$carpeta\.venv\Scripts\pythonw.exe"
    $acceso.Arguments = "`"$carpeta\jarvis.py`""
    $acceso.WorkingDirectory = $carpeta
    $acceso.Description = "Jarvis, asistente de voz con Claude"
    $acceso.Save()
}

# 5. Arrancar
Start-Process "$carpeta\.venv\Scripts\pythonw.exe" -ArgumentList "`"$carpeta\jarvis.py`"" -WorkingDirectory $carpeta
Write-Host ""
Write-Host "Listo. Jarvis está en marcha (icono junto al reloj) y se abrirá solo al encender el PC." -ForegroundColor Green
Write-Host "Recuerda poner la dirección de tu Moodle en config.json (clic derecho en el icono > Editar atajos)."
Read-Host "Pulsa Enter para cerrar"
