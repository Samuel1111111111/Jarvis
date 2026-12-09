# Instalador de Jarvis: deja todo listo y lo arranca.
$ErrorActionPreference = "Stop"
$carpeta = $PSScriptRoot
Set-Location $carpeta
Write-Host "=== Instalando Jarvis ===" -ForegroundColor Cyan

# 1. Python y librerías
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "Falta Python. Instala Python 3.12 marcando 'Add python.exe to PATH' y vuelve a abrir este instalador." -ForegroundColor Yellow
    Start-Process "https://www.python.org/downloads/"
    Read-Host "Pulsa Enter para salir"; exit 1
}
if (-not (Test-Path ".venv")) { py -3 -m venv .venv }
Write-Host "Instalando librerías (tarda un poco la primera vez)..."
& .venv\Scripts\python.exe -m pip install --upgrade pip --quiet
& .venv\Scripts\python.exe -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) { Read-Host "Error instalando librerías. Pulsa Enter para salir"; exit 1 }

# 2. Elegir la inteligencia
Write-Host ""
Write-Host "¿Qué inteligencia quieres que use Jarvis? (se puede cambiar luego en Ajustes)" -ForegroundColor Cyan
Write-Host "  De pago:"
Write-Host "    1) Claude con tu plan Pro o Max (recomendado)"
Write-Host "    2) ChatGPT con tu plan Plus, Pro, Business, Edu o Enterprise"
Write-Host "    3) ChatGPT con clave de la API de OpenAI (pago por uso)"
Write-Host "  Gratis:"
Write-Host "    4) Groq (clave gratis; la opción gratis con más uso al día)"
Write-Host "    5) Gemini (clave gratis de Google; pocas peticiones al día)"
Write-Host "    6) Ollama (en tu PC, sin límites; va mejor con un PC potente)"
$opcion = Read-Host "Escribe un número del 1 al 6"
$motor = @{ "1" = "claude_code"; "2" = "codex"; "3" = "openai"; "4" = "groq"; "5" = "gemini"; "6" = "ollama" }[$opcion]
if (-not $motor) { $motor = "claude_code" }
& .venv\Scripts\python.exe -c "import ajustes as a; c = a.cargar(); c['motor'] = '$motor'; a.guardar(c)"

if ($motor -eq "claude_code") {
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
    if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
        Write-Host "Instalando Claude Code (Jarvis lo usa por detrás con tu cuenta)..." -ForegroundColor Cyan
        Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
        $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
    }
    $estado = claude auth status --json | ConvertFrom-Json
    if (-not $estado.loggedIn) {
        Write-Host "Inicia sesión con tu cuenta de Claude en el navegador que se abre." -ForegroundColor Yellow
        claude auth login --claudeai
    }
    $usarChrome = Read-Host "¿Tienes la extensión Claude in Chrome y quieres que Jarvis la use? (s/n)"
    if ($usarChrome -like "s*") {
        Write-Host ""
        Write-Host "Se abre Claude conectado a Chrome para dar permisos a la extensión (solo esta vez):" -ForegroundColor Yellow
        Write-Host " - Ten Chrome abierto con la extensión (misma cuenta de Claude)."
        Write-Host " - Escribe:  abre google.com en Chrome   y acepta lo que te pida."
        Write-Host " - Cuando se abra Google, escribe  /exit"
        Read-Host "Pulsa Enter para empezar"
        claude --chrome
    } else {
        & .venv\Scripts\python.exe -c "import ajustes as a; c = a.cargar(); c['usar_chrome'] = False; a.guardar(c)"
    }
}
elseif ($motor -eq "codex") {
    # ChatGPT con tu plan: Jarvis usa Codex (el programa de OpenAI) por detrás, con tu cuenta. Necesita Node.js.
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
    }
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Write-Host "No he podido instalar Node.js. Instálalo desde https://nodejs.org y vuelve a abrir este instalador." -ForegroundColor Yellow
        Read-Host "Pulsa Enter para salir"; exit 1
    }
    Write-Host "Instalando Codex (Jarvis lo usa por detrás con tu cuenta de ChatGPT)..." -ForegroundColor Cyan
    npm install -g @openai/codex@latest
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
    # «Not logged in» sale por stderr: con Stop, PowerShell 5 lo tomaría como un error y pararía
    $ErrorActionPreference = "Continue"
    codex login status *> $null
    $sesion = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    if ($sesion -ne 0) {
        Write-Host "Inicia sesión con tu cuenta de ChatGPT en el navegador que se abre (Sign in with ChatGPT)." -ForegroundColor Yellow
        codex login
    }
}
elseif ($motor -eq "openai") {
    Write-Host "Crea una clave en la página que se abre y pégala en Jarvis > Ajustes." -ForegroundColor Yellow
    Start-Process "https://platform.openai.com/api-keys"
}
elseif ($motor -eq "groq") {
    Write-Host "Entra con tu cuenta (Google o correo), pulsa «Create API Key» y pega la clave en Jarvis > Ajustes." -ForegroundColor Yellow
    Write-Host "No pide tarjeta." -ForegroundColor Yellow
    Start-Process "https://console.groq.com/keys"
}
elseif ($motor -eq "gemini") {
    Write-Host "Crea una clave en la página que se abre y pégala en Jarvis > Ajustes." -ForegroundColor Yellow
    Start-Process "https://aistudio.google.com/apikey"
}
elseif ($motor -eq "ollama") {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Write-Host "Instala Ollama desde la página que se abre y luego vuelve a ejecutar este instalador." -ForegroundColor Yellow
        Start-Process "https://ollama.com/download"
        Read-Host "Pulsa Enter para salir"; exit 0
    }
    Write-Host "Elige un modelo de https://ollama.com/library que sepa usar herramientas (para que maneje el navegador y el PC)."
    Write-Host "Por ejemplo: qwen3:4b para PCs normales, o qwen3:14b si tienes buena tarjeta gráfica."
    $modelo = Read-Host "Nombre del modelo a descargar (Enter para qwen3:4b)"
    if (-not $modelo) { $modelo = "qwen3:4b" }
    ollama pull $modelo
}

# Con ChatGPT, Gemini u Ollama, Jarvis maneja Chrome con Playwright MCP, que necesita Node.js
if ($motor -ne "claude_code") {
    Write-Host "Preparando Chrome para Jarvis (Node.js y Playwright)..."
    if (-not (Get-Command npx -ErrorAction SilentlyContinue)) {
        winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
    }
    if (Get-Command npx -ErrorAction SilentlyContinue) {
        npx -y @playwright/mcp@latest --version | Out-Null  # se descarga ya, para que la primera orden vaya rápida
        Write-Host "Opcional: para que Jarvis use TU Chrome con tus sesiones iniciadas, instala la extensión Playwright"
        Write-Host "(se abre la página), pulsa su icono y pega el token en Jarvis > Ajustes. Si no, Jarvis abre su propio Chrome."
        Start-Process "https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm"
    }
    else {
        Write-Host "No he podido instalar Node.js: Jarvis funcionará, pero sin usar Chrome." -ForegroundColor Yellow
        Write-Host "Instálalo desde https://nodejs.org y vuelve a ejecutar este instalador." -ForegroundColor Yellow
    }
}

# 3. Accesos directos: escritorio (abre la ventana) e inicio de Windows (arranca escondido junto al reloj)
$shell = New-Object -ComObject WScript.Shell
$accesos = @(
    @{ ruta = "$([Environment]::GetFolderPath('Desktop'))\Jarvis.lnk"; args = "`"$carpeta\jarvis.py`"" },
    @{ ruta = "$([Environment]::GetFolderPath('Startup'))\Jarvis.lnk"; args = "`"$carpeta\jarvis.py`" --oculto" }
)
foreach ($a in $accesos) {
    $acceso = $shell.CreateShortcut($a.ruta)
    $acceso.TargetPath = "$carpeta\.venv\Scripts\pythonw.exe"
    $acceso.Arguments = $a.args
    $acceso.WorkingDirectory = $carpeta
    $acceso.Description = "Jarvis, asistente de voz"
    $acceso.Save()
}

# 4. Arrancar
Start-Process "$carpeta\.venv\Scripts\pythonw.exe" -ArgumentList "`"$carpeta\jarvis.py`"" -WorkingDirectory $carpeta
Write-Host ""
Write-Host "Listo. Jarvis está abierto y se iniciará solo al encender el PC (icono junto al reloj)." -ForegroundColor Green
Write-Host "Pon tus atajos (como el Moodle) en Jarvis > Ajustes."
Read-Host "Pulsa Enter para cerrar"
