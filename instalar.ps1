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

# Pequeñas ayudas para guardar los ajustes y las claves (las claves se guardan solo en este PC)
function Guardar([string]$codigo) {
    & .venv\Scripts\python.exe -c "import ajustes as a; c = a.cargar(); $codigo; a.guardar(c)"
}
function PedirClave([string]$motor, [string]$nombre, [string]$web) {
    Write-Host "Clave gratis de ${nombre}: entra con tu cuenta en la página que se abre, crea una clave y pégala aquí." -ForegroundColor Yellow
    Start-Process $web
    $clave = Read-Host "Clave de $nombre (Enter para saltar; puedes ponerla luego en Ajustes)"
    if (-not $clave.Trim()) { return $false }
    $env:JARVIS_CLAVE = $clave.Trim()
    & .venv\Scripts\python.exe -c "import json, os, ajustes as a; f = a.ARCHIVO_CLAVES; c = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}; c['$motor'] = os.environ['JARVIS_CLAVE']; a.guardar_claves(c)"
    Remove-Item Env:JARVIS_CLAVE
    return $true
}
function MemoriaGrafica {
    # MB de memoria de la tarjeta NVIDIA (0 si no hay)
    if (-not (Get-Command nvidia-smi -ErrorAction SilentlyContinue)) { return 0 }
    $mb = (nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | Select-Object -First 1)
    if ($mb) { return [int]$mb.Trim() } else { return 0 }
}
function InstalarOllama([string]$modelo) {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Write-Host "Instalando Ollama (la IA de tu PC)..." -ForegroundColor Cyan
        winget install -e --id Ollama.Ollama --accept-source-agreements --accept-package-agreements | Out-Host
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
        $env:Path = "$env:LOCALAPPDATA\Programs\Ollama;$env:Path"
    }
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Write-Host "No he podido instalar Ollama. Instálalo desde la página que se abre y vuelve a ejecutar este instalador." -ForegroundColor Yellow
        Start-Process "https://ollama.com/download"
        return $false
    }
    try { Invoke-RestMethod "http://localhost:11434/api/tags" -TimeoutSec 3 | Out-Null }
    catch {  # Ollama instalado pero cerrado: se abre (luego se abre solo al encender el PC)
        $app = "$env:LOCALAPPDATA\Programs\Ollama\ollama app.exe"
        if (Test-Path $app) { Start-Process $app } else { Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden }
        Start-Sleep -Seconds 5
    }
    Write-Host "Descargando el modelo $modelo (unos GB, solo esta vez)..."
    $ErrorActionPreference = "Continue"
    ollama pull $modelo | Out-Host
    $bien = $LASTEXITCODE -eq 0
    $ErrorActionPreference = "Stop"
    if (-not $bien) { Write-Host "No se ha podido descargar. Abre Ollama y escribe en una terminal: ollama pull $modelo" -ForegroundColor Yellow }
    return $bien
}

# 2. ¿Qué quieres hacer?
$vram = MemoriaGrafica
$modeloPc = if ($vram -ge 7000) { "qwen3:8b" } else { "qwen3:4b" }
Write-Host ""
Write-Host "¿Qué quieres hacer? (todo se puede cambiar luego en Ajustes)" -ForegroundColor Cyan
Write-Host "  1) Usar mi plan de pago (Claude o ChatGPT). Jarvis gasta lo justo: lo sencillo va con un modelo más ligero."
Write-Host "  2) Mixto: mi plan de pago y, para lo fácil, una IA gratis en mi PC (así el límite del plan dura mucho más)."
Write-Host "  3) Todo gratis: sin pagar nada (IA en tu PC + Groq o Gemini con claves gratis + oírte y hablar en tu PC)."
Write-Host "  4) Elegir yo la IA de una lista."
$modo = Read-Host "Escribe 1, 2, 3 o 4"
if ($modo -notin @("1", "2", "3", "4")) { $modo = "1" }

if ($modo -eq "4") {
    Write-Host ""
    Write-Host "¿Qué inteligencia quieres que use Jarvis?" -ForegroundColor Cyan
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
}
elseif ($modo -eq "3") {
    Write-Host ""
    Write-Host "Modo gratis. Lo mejor es Groq (rápido y listo) como IA principal, Gemini de reserva y la IA de tu PC" -ForegroundColor Cyan
    Write-Host "para lo fácil y para cuando se acabe el uso gratis del día de las otras." -ForegroundColor Cyan
    $conGroq = PedirClave "groq" "Groq" "https://console.groq.com/keys"
    $conGemini = PedirClave "gemini" "Gemini" "https://aistudio.google.com/apikey"
    $motor = if ($conGroq) { "groq" } elseif ($conGemini) { "gemini" } else { "ollama" }
    if (InstalarOllama $modeloPc) {
        Guardar "c['ia_local'] = True; c['modelo_local'] = '$modeloPc'; c['modelos']['ollama'] = '$modeloPc'"
    }
}
else {
    $plan = Read-Host "¿Qué plan tienes? 1) Claude  2) ChatGPT"
    $motor = if ($plan -eq "2") { "codex" } else { "claude_code" }
    if ($modo -eq "2") {
        if ($vram -eq 0) {
            Write-Host "No veo tarjeta NVIDIA: la IA del PC irá lenta. Pruebo con un modelo pequeño ($modeloPc)." -ForegroundColor Yellow
        }
        if (InstalarOllama $modeloPc) { Guardar "c['ia_local'] = True; c['modelo_local'] = '$modeloPc'" }
    }
    $reserva = Read-Host "¿Quieres una IA gratis de reserva para cuando se acabe el límite de tu plan? (s/n)"
    if ($reserva -like "s*") { PedirClave "groq" "Groq" "https://console.groq.com/keys" | Out-Null }
}
Guardar "c['motor'] = '$motor'"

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
        Guardar "c['usar_chrome'] = False"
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
elseif ($motor -eq "groq" -and $modo -eq "4") {
    Write-Host "Groq no pide tarjeta: entra con Google o con tu correo y pulsa «Create API Key»." -ForegroundColor Yellow
    PedirClave "groq" "Groq" "https://console.groq.com/keys" | Out-Null
}
elseif ($motor -eq "gemini" -and $modo -eq "4") {
    PedirClave "gemini" "Gemini" "https://aistudio.google.com/apikey" | Out-Null
}
elseif ($motor -eq "ollama" -and $modo -eq "4") {
    Write-Host "Elige un modelo de https://ollama.com/library que sepa usar herramientas (para que maneje el navegador y el PC)."
    Write-Host "Por ejemplo: qwen3:4b para PCs normales, o qwen3:8b si tienes una tarjeta de 8 GB."
    $modelo = Read-Host "Nombre del modelo a descargar (Enter para $modeloPc)"
    if (-not $modelo) { $modelo = $modeloPc }
    if (-not (InstalarOllama $modelo)) { Read-Host "Pulsa Enter para salir"; exit 0 }
    Guardar "c['modelos']['ollama'] = '$modelo'"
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

# 3. Oírte en tu PC con Whisper (opcional): gratis, sin límite y sin enviar tu voz a Google
Write-Host ""
if ($modo -eq "3") { $oido = "s" }
else { $oido = Read-Host "¿Quieres que te oiga en tu PC con Whisper? Gratis, sin límite y privado (unos 500 MB) (s/n)" }
if ($oido -like "s*") {
    $ErrorActionPreference = "Continue"
    Write-Host "Instalando Whisper..."
    & .venv\Scripts\python.exe -m pip install faster-whisper --quiet
    if ($LASTEXITCODE -eq 0) {
        # «small» va bien incluso compartiendo la gráfica con la IA y la voz del PC; en Ajustes hay otros
        Guardar "c['oido_motor'] = 'whisper'; c['modelo_whisper'] = 'small'"
        Write-Host "Listo. La primera vez que arranques Jarvis descargará el modelo; mientras, te oye con Google." -ForegroundColor Green
    }
    else { Write-Host "No se ha podido instalar Whisper; Jarvis te oirá con Google." -ForegroundColor Yellow }
    $ErrorActionPreference = "Stop"
}

# 4. La voz de Jarvis en tu PC (opcional): ilimitada y sin internet, con Chatterbox. Va en su propio Python
#    (.voz_local) porque sus librerías son muy pesadas y piden versiones concretas.
$gpu = Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "NVIDIA" } | Select-Object -First 1
Write-Host ""
Write-Host "¿Instalar la voz de Jarvis en tu PC? Habla sin límite y sin internet (ocupa unos 5 GB)." -ForegroundColor Cyan
if ($gpu) { Write-Host "Tienes $($gpu.Name): irá rápida." }
else { Write-Host "No veo tarjeta NVIDIA: funcionará, pero tardará unos segundos en cada frase." -ForegroundColor Yellow }
if ($modo -eq "3") { Write-Host "En el modo gratis es lo recomendado (si no, habla con las voces de Microsoft, también gratis)." }
$vozLocal = Read-Host "Instalarla (s/n)"
if ($vozLocal -like "s*") {
    $ErrorActionPreference = "Continue"  # pip y la descarga escriben avisos por stderr: no son errores
    if (-not (Test-Path ".voz_local")) { py -3 -m venv .voz_local }
    $pyLocal = "$carpeta\.voz_local\Scripts\python.exe"
    & $pyLocal -m pip install --upgrade pip --quiet
    $menor = [int](& $pyLocal -c "import sys; print(sys.version_info[1])")
    if ($gpu) {
        Write-Host "Instalando PyTorch para tu tarjeta NVIDIA (unos 3 GB)..."
        if ($menor -ge 14) { & $pyLocal -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128 }
        else { & $pyLocal -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124 }
    }
    Write-Host "Instalando Chatterbox..."
    & $pyLocal -m pip install chatterbox-tts==0.1.7
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Descargando el modelo de voz (unos 3 GB, solo esta vez)..."
        & $pyLocal voz_local.py --preparar
    }
    if ($LASTEXITCODE -eq 0) {
        Guardar "c['voz_motor'] = 'local'"
        Write-Host "Voz instalada. Para copiar la voz de Jarvis, la primera vez necesita tu clave de ElevenLabs:" -ForegroundColor Green
        Write-Host "pégala en Jarvis > Ajustes > Voz de Jarvis. Después ya no gasta nada de ElevenLabs." -ForegroundColor Green
    }
    else {
        Write-Host "No se ha podido instalar la voz del PC; Jarvis hablará con las otras voces." -ForegroundColor Yellow
    }
    $ErrorActionPreference = "Stop"
}

# 5. Accesos directos: escritorio (abre la ventana) e inicio de Windows (arranca escondido junto al reloj)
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

# 6. Arrancar
Start-Process "$carpeta\.venv\Scripts\pythonw.exe" -ArgumentList "`"$carpeta\jarvis.py`"" -WorkingDirectory $carpeta
Write-Host ""
Write-Host "Listo. Jarvis está abierto y se iniciará solo al encender el PC (icono junto al reloj)." -ForegroundColor Green
Write-Host "Pon tus atajos (como el Moodle) en Jarvis > Ajustes."
Read-Host "Pulsa Enter para cerrar"
