# Instalador de Jarvis. Dos formas de usarlo:
#  - Jarvis-Instalador.exe (ver instalador/jarvis.iss): el asistente pregunta todo y llama a este script paso a
#    paso: -Paso python | librerias | ajustes | claude | codex | navegador | ollama | whisper | voz
#  - instalar.bat: sin parámetros, pregunta todo aquí en la consola.
param(
    [string]$Paso = "",
    [string]$Motor = "",
    [string]$ModeloPc = "",
    [string]$Opciones = "",       # separadas por comas: ia_local, sin_chrome, chrome_claude, ingles
    [string]$ArchivoClaves = ""   # archivo con «motor=clave» en cada línea; se borra nada más leerlo
)
$ErrorActionPreference = "Stop"
$carpeta = $PSScriptRoot
Set-Location $carpeta
$py = "$carpeta\.venv\Scripts\python.exe"
$conAsistente = [bool]$Paso

# ---------------------------------------------------------------- ayudas

function Avisar([string]$texto, [string]$color = "Gray") { Write-Host $texto -ForegroundColor $color }

function ActualizarPath {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User") + ";" +
                "$env:USERPROFILE\.local\bin;$env:LOCALAPPDATA\Programs\Ollama;$env:APPDATA\npm"
}

function Hay([string]$programa) { return [bool](Get-Command $programa -ErrorAction SilentlyContinue) }

function Winget([string]$id) {
    if (-not (Hay winget)) { return $false }
    $ErrorActionPreference = "Continue"
    winget install -e --id $id --scope user --silent --accept-source-agreements --accept-package-agreements | Out-Host
    if ($LASTEXITCODE -ne 0) {  # algunos paquetes no se instalan «solo para el usuario»
        winget install -e --id $id --silent --accept-source-agreements --accept-package-agreements | Out-Host
    }
    ActualizarPath
    return $true
}

function Descargar([string]$url, [string]$destino) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ProgressPreference = "SilentlyContinue"  # con la barra de progreso, Invoke-WebRequest va lentísimo
    Invoke-WebRequest -Uri $url -OutFile $destino -UseBasicParsing
}

function Guardar([string]$codigo) {
    & $py -c "import ajustes as a; c = a.cargar(); $codigo; a.guardar(c)"
}

function GuardarClave([string]$motor, [string]$clave) {
    $env:JARVIS_CLAVE = $clave.Trim()
    & $py -c "import json, os, ajustes as a; f = a.ARCHIVO_CLAVES; c = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}; c['$motor'] = os.environ['JARVIS_CLAVE']; a.guardar_claves(c)"
    Remove-Item Env:JARVIS_CLAVE
}

function PedirClave([string]$motor, [string]$nombre, [string]$web) {
    Avisar "Clave gratis de ${nombre}: entra con tu cuenta en la página que se abre, crea una clave y pégala aquí." Yellow
    Start-Process $web
    $clave = Read-Host "Clave de $nombre (Enter para saltar; puedes ponerla luego en Ajustes)"
    if (-not $clave.Trim()) { return $false }
    GuardarClave $motor $clave
    return $true
}

function MemoriaGrafica {
    # MB de memoria de la tarjeta NVIDIA (0 si no hay)
    if (-not (Hay nvidia-smi)) { return 0 }
    $mb = 0  # si nvidia-smi no puede hablar con la tarjeta, escribe un error en vez de un número
    $dice = "$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | Select-Object -First 1)"
    if ([int]::TryParse($dice.Trim(), [ref]$mb)) { return $mb } else { return 0 }
}

function ModeloSegunGrafica { if ((MemoriaGrafica) -ge 7000) { return "qwen3:8b" } else { return "qwen3:4b" } }

# ---------------------------------------------------------------- pasos

function PythonBueno {
    # Un python.exe con el que van todas las librerías. Con el más nuevo (3.14, 3.15…) aún faltan algunas ya
    # compiladas (PyAudio, la de la ventana…) y pip falla: se usa 3.12, 3.13 o 3.11, aunque tengas otro.
    foreach ($v in @("3.12", "3.13", "3.11")) {
        $sinPunto = $v.Replace(".", "")
        $rutas = @("$env:LOCALAPPDATA\Programs\Python\Python$sinPunto\python.exe",
                   "$env:ProgramFiles\Python$sinPunto\python.exe",
                   "$env:LOCALAPPDATA\Python\pythoncore-$v-64\python.exe")  # el «Python install manager»
        foreach ($raiz in @("HKCU:", "HKLM:")) {
            $r = Get-ItemProperty "$raiz\Software\Python\PythonCore\$v\InstallPath" -ErrorAction SilentlyContinue
            if ($r -and $r.ExecutablePath) { $rutas += $r.ExecutablePath }
            elseif ($r -and $r.'(default)') { $rutas += (Join-Path $r.'(default)' "python.exe") }
        }
        foreach ($ruta in $rutas) { if ($ruta -and (Test-Path $ruta)) { return $ruta } }
    }
    return $null
}

function PasoPython {
    if (PythonBueno) { Avisar "Python ya está instalado."; return }
    # Se instala al lado del que tengas (si tienes otro), sin cambiar cuál se abre al escribir «python»
    Avisar "Instalando Python 3.12..." Cyan
    Winget "Python.Python.3.12" | Out-Null
    if (-not (PythonBueno)) {
        Avisar "Descargando Python de python.org..."
        $instalador = "$env:TEMP\python-3.12.10-amd64.exe"
        Descargar "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe" $instalador
        Start-Process $instalador -ArgumentList "/quiet InstallAllUsers=0 PrependPath=0 Include_launcher=0 Include_test=0" -Wait
    }
    if (-not (PythonBueno)) { throw "No he podido instalar Python 3.12. Instálalo desde python.org y vuelve a intentarlo." }
}

function VersionDe([string]$python) {
    $ErrorActionPreference = "Continue"
    $v = & $python -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    return "$v".Trim()
}

function EntornoNuevo([string]$carpetaEntorno) {
    # Crea el entorno con un Python que sirva; si ya hay uno de una versión que no sirve, lo rehace
    $pyEntorno = "$carpeta\$carpetaEntorno\Scripts\python.exe"
    if ((Test-Path $pyEntorno) -and ((VersionDe $pyEntorno) -notin @("3.11", "3.12", "3.13"))) {
        Avisar "Rehaciendo $carpetaEntorno con Python 3.12..."
        Remove-Item "$carpeta\$carpetaEntorno" -Recurse -Force
    }
    if (-not (Test-Path $pyEntorno)) {
        $python = PythonBueno
        if (-not $python) { throw "Falta Python 3.12." }
        & $python -m venv $carpetaEntorno
        if (-not (Test-Path $pyEntorno)) { throw "No he podido preparar Python para Jarvis." }
    }
}

function PasoLibrerias {
    EntornoNuevo ".venv"
    Avisar "Instalando librerías (tarda un poco la primera vez)..."
    $ErrorActionPreference = "Continue"  # pip escribe avisos por stderr: no son errores
    & $py -m pip install --upgrade pip --quiet
    & $py -m pip install -r requirements.txt --quiet
    if ($LASTEXITCODE -ne 0) { throw "Error instalando librerías." }
    # Para que la bola se mueva al ritmo de la voz; si no se instala, se mueve igual (sin el ritmo exacto)
    & $py -m pip install "miniaudio>=1.59" --quiet
}

function PasoAjustes {
    # Lo elegido en el asistente: motor, IA del PC y claves
    $lista = $Opciones -split ","
    $codigo = "c['motor'] = '$Motor'"
    if ($lista -contains "ia_local" -or $Motor -eq "ollama") {
        $modelo = if ($ModeloPc) { $ModeloPc } else { ModeloSegunGrafica }
        if ($lista -contains "ia_local") { $codigo += "; c['ia_local'] = True; c['modelo_local'] = '$modelo'" }
        if ($Motor -eq "ollama") { $codigo += "; c['modelos']['ollama'] = '$modelo'" }
    }
    if ($lista -contains "sin_chrome") { $codigo += "; c['usar_chrome'] = False" }
    elseif ($lista -contains "chrome_claude") { $codigo += "; c['usar_chrome'] = True" }  # al reinstalar, vuelve
    if ($lista -contains "ingles") { $codigo += "; c['idioma'] = 'en-US'" }  # el instalador iba en inglés
    Guardar $codigo
    if ($ArchivoClaves -and (Test-Path $ArchivoClaves)) {
        foreach ($linea in Get-Content $ArchivoClaves -Encoding UTF8) {
            $motorClave, $clave = $linea -split "=", 2
            if ($motorClave -and $clave -and $clave.Trim()) { GuardarClave $motorClave.Trim() $clave }
        }
        Remove-Item $ArchivoClaves -Force
    }
}

function PasoClaude([bool]$configurarChrome) {
    ActualizarPath
    if (-not (Hay claude)) {
        Avisar "Instalando Claude Code (Jarvis lo usa por detrás con tu cuenta)..." Cyan
        Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
        ActualizarPath
    }
    $estado = claude auth status --json | ConvertFrom-Json
    if (-not $estado.loggedIn) {
        Avisar "Inicia sesión con tu cuenta de Claude en el navegador que se abre." Yellow
        claude auth login --claudeai
    }
    if ($configurarChrome) {
        Avisar ""
        Avisar "Se abre Claude conectado a Chrome para dar permisos a la extensión (solo esta vez):" Yellow
        Avisar " - Ten Chrome abierto con la extensión Claude in Chrome (misma cuenta de Claude)."
        Avisar " - Escribe:  abre google.com en Chrome   y acepta lo que te pida."
        Avisar " - Cuando se abra Google, escribe  /exit"
        Read-Host "Pulsa Enter para empezar"
        claude --chrome
    }
}

function PasoNode {
    if (-not (Hay npm)) { Winget "OpenJS.NodeJS.LTS" | Out-Null }
    return (Hay npm)
}

function PasoCodex {
    # ChatGPT con tu plan: Jarvis usa Codex (el programa de OpenAI) por detrás, con tu cuenta. Necesita Node.js.
    if (-not (PasoNode)) { throw "No he podido instalar Node.js. Instálalo desde https://nodejs.org y vuelve a intentarlo." }
    Avisar "Instalando Codex (Jarvis lo usa por detrás con tu cuenta de ChatGPT)..." Cyan
    $ErrorActionPreference = "Continue"  # npm y «Not logged in» escriben por stderr
    npm install -g @openai/codex@latest
    ActualizarPath
    codex login status *> $null
    if ($LASTEXITCODE -ne 0) {
        Avisar "Inicia sesión con tu cuenta de ChatGPT en el navegador que se abre (Sign in with ChatGPT)." Yellow
        codex login
    }
}

function PasoNavegador {
    # Con ChatGPT, Gemini, Groq u Ollama, Jarvis maneja Chrome con Playwright MCP, que necesita Node.js
    Avisar "Preparando Chrome para Jarvis (Node.js y Playwright)..."
    if (-not (PasoNode) -or -not (Hay npx)) {
        throw "No he podido instalar Node.js: Jarvis funcionará, pero sin usar Chrome. Instálalo desde https://nodejs.org."
    }
    $ErrorActionPreference = "Continue"
    npx -y @playwright/mcp@latest --version | Out-Null  # se descarga ya, para que la primera orden vaya rápida
}

function PasoOllama([string]$modelo) {
    if (-not $modelo) { $modelo = ModeloSegunGrafica }
    ActualizarPath
    if (-not (Hay ollama)) {
        Avisar "Instalando Ollama (la IA de tu PC)..." Cyan
        Winget "Ollama.Ollama" | Out-Null
        if (-not (Hay ollama)) {
            $instalador = "$env:TEMP\OllamaSetup.exe"
            Descargar "https://ollama.com/download/OllamaSetup.exe" $instalador
            Start-Process $instalador -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait
            ActualizarPath
        }
    }
    if (-not (Hay ollama)) { throw "No he podido instalar Ollama. Instálalo desde https://ollama.com/download." }
    try { Invoke-RestMethod "http://localhost:11434/api/tags" -TimeoutSec 3 | Out-Null }
    catch {  # Ollama instalado pero cerrado: se abre (luego se abre solo al encender el PC)
        $app = "$env:LOCALAPPDATA\Programs\Ollama\ollama app.exe"
        if (Test-Path $app) { Start-Process $app } else { Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden }
        Start-Sleep -Seconds 5
    }
    Avisar "Descargando el modelo $modelo (unos GB, solo esta vez)..."
    $ErrorActionPreference = "Continue"
    ollama pull $modelo | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "No se ha podido descargar $modelo. Abre Ollama y escribe en una terminal: ollama pull $modelo" }
}

function PasoWhisper {
    Avisar "Instalando Whisper..."
    $ErrorActionPreference = "Continue"
    & $py -m pip install faster-whisper --quiet
    if ($LASTEXITCODE -ne 0) { throw "No se ha podido instalar Whisper; Jarvis te oirá con Google." }
    # «small» va bien incluso compartiendo la gráfica con la IA y la voz del PC; en Ajustes hay otros
    Guardar "c['oido_motor'] = 'whisper'; c['modelo_whisper'] = 'small'"
}

function UsaNvidia([string]$python) {
    # Si PyTorch de verdad calcula en la tarjeta (no basta con que la vea: una tarjeta muy nueva puede fallar)
    $r = & $python -c "import torch; print(torch.cuda.is_available() and float((torch.ones(1, device='cuda') * 2).item()) == 2.0)" 2>$null
    return ($r | Select-Object -Last 1) -eq "True"
}

function TorchParaNvidia([string]$python) {
    # Va después de Chatterbox, para que nada lo cambie por el PyTorch de solo procesador.
    # Las RTX 50 (capacidad 12) piden CUDA 12.8 y PyTorch 2.7; las demás, el 2.6 que pide Chatterbox.
    if (UsaNvidia $python) { Avisar "La voz ya usa tu tarjeta NVIDIA."; return }
    $capacidad = (nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>$null | Select-Object -First 1)
    $numero = 0.0  # los drivers antiguos no saben decirla: entonces no es una RTX 50
    $muyNueva = $capacidad -and [double]::TryParse("$capacidad".Trim(), [Globalization.NumberStyles]::Float,
        [Globalization.CultureInfo]::InvariantCulture, [ref]$numero) -and $numero -ge 12
    Avisar "Instalando PyTorch para tu tarjeta NVIDIA (unos 3 GB)..."
    if ($muyNueva) {
        & $python -m pip install --upgrade torch==2.7.1 torchaudio==2.7.1 --index-url https://download.pytorch.org/whl/cu128
    } else {
        & $python -m pip install --force-reinstall --no-deps torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124
    }
    if (UsaNvidia $python) { Avisar "La voz usará tu tarjeta NVIDIA." Green }
    else { Avisar "La voz no puede usar tu tarjeta NVIDIA: irá con el procesador, más lenta. Actualiza el driver de NVIDIA (nvidia.com/drivers) y repite." Yellow }
}

function PasoVoz {
    # La voz de Jarvis en tu PC, con Chatterbox. Va en su propio Python (.voz_local) porque sus librerías son
    # muy pesadas y piden versiones concretas.
    $ErrorActionPreference = "Continue"  # pip y la descarga escriben avisos por stderr: no son errores
    EntornoNuevo ".voz_local"
    $pyLocal = "$carpeta\.voz_local\Scripts\python.exe"
    & $pyLocal -m pip install --upgrade pip --quiet
    Avisar "Instalando Chatterbox..."
    & $pyLocal -m pip install chatterbox-tts==0.1.7
    if ($LASTEXITCODE -ne 0) { throw "No se ha podido instalar la voz del PC; Jarvis hablará con las otras voces." }
    if ((MemoriaGrafica) -gt 0) { TorchParaNvidia $pyLocal }
    Avisar "Descargando el modelo de voz (unos 3 GB, solo esta vez)..."
    & $pyLocal voz_local.py --preparar
    if ($LASTEXITCODE -ne 0) { throw "No se ha podido descargar el modelo de voz; Jarvis hablará con las otras voces." }
    Guardar "c['voz_motor'] = 'local'"
}

function AccesosDirectos {
    # Escritorio (abre la ventana) e inicio de Windows (arranca escondido junto al reloj)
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
}

# ---------------------------------------------------------------- con el asistente (.exe): un paso y fuera

if ($conAsistente) {
    try {
        switch ($Paso) {
            "python"    { PasoPython }
            "librerias" { PasoLibrerias }
            "ajustes"   { PasoAjustes }
            "claude"    { PasoClaude (($Opciones -split ",") -contains "chrome_claude") }
            "codex"     { PasoCodex }
            "navegador" { PasoNavegador }
            "ollama"    { PasoOllama $ModeloPc }
            "whisper"   { PasoWhisper }
            "voz"       { PasoVoz }
            default     { throw "Paso desconocido: $Paso" }
        }
        Avisar "Hecho: $Paso" Green
        exit 0
    }
    catch {
        Avisar "ERROR en el paso ${Paso}: $($_.Exception.Message)" Red
        if ($Paso -in @("claude", "codex")) { Read-Host "Pulsa Enter para seguir" }
        exit 1
    }
}

# ---------------------------------------------------------------- sin asistente (instalar.bat): preguntando aquí

Avisar "=== Instalando Jarvis ===" Cyan
try { PasoPython; PasoLibrerias }
catch { Avisar $_.Exception.Message Yellow; Read-Host "Pulsa Enter para salir"; exit 1 }

$vram = MemoriaGrafica
$modeloPc = ModeloSegunGrafica
Avisar ""
Avisar "¿Qué quieres hacer? (todo se puede cambiar luego en Ajustes)" Cyan
Avisar "  1) Usar mi plan de pago (Claude o ChatGPT). Jarvis gasta lo justo: lo sencillo va con un modelo más ligero."
Avisar "  2) Mixto: mi plan de pago y, para lo fácil, una IA gratis en mi PC (así el límite del plan dura mucho más)."
Avisar "  3) Todo gratis: sin pagar nada (IA en tu PC + Groq o Gemini con claves gratis + oírte y hablar en tu PC)."
Avisar "  4) Elegir yo la IA de una lista."
$modo = Read-Host "Escribe 1, 2, 3 o 4"
if ($modo -notin @("1", "2", "3", "4")) { $modo = "1" }
$iaLocal = $false

if ($modo -eq "4") {
    Avisar ""
    Avisar "¿Qué inteligencia quieres que use Jarvis?" Cyan
    Avisar "  De pago:"
    Avisar "    1) Claude con tu plan Pro o Max (recomendado)"
    Avisar "    2) ChatGPT con tu plan Plus, Pro, Business, Edu o Enterprise"
    Avisar "    3) ChatGPT con clave de la API de OpenAI (pago por uso)"
    Avisar "  Gratis:"
    Avisar "    4) Groq (clave gratis; la opción gratis con más uso al día)"
    Avisar "    5) Gemini (clave gratis de Google; pocas peticiones al día)"
    Avisar "    6) Ollama (en tu PC, sin límites; va mejor con un PC potente)"
    $opcion = Read-Host "Escribe un número del 1 al 6"
    $motor = @{ "1" = "claude_code"; "2" = "codex"; "3" = "openai"; "4" = "groq"; "5" = "gemini"; "6" = "ollama" }[$opcion]
    if (-not $motor) { $motor = "claude_code" }
    if ($motor -eq "groq") { PedirClave "groq" "Groq" "https://console.groq.com/keys" | Out-Null }
    elseif ($motor -eq "gemini") { PedirClave "gemini" "Gemini" "https://aistudio.google.com/apikey" | Out-Null }
    elseif ($motor -eq "openai") {
        Avisar "Crea una clave en la página que se abre y pégala en Jarvis > Ajustes." Yellow
        Start-Process "https://platform.openai.com/api-keys"
    }
    elseif ($motor -eq "ollama") {
        Avisar "Elige un modelo de https://ollama.com/library que sepa usar herramientas (para que maneje el navegador y el PC)."
        Avisar "Por ejemplo: qwen3:4b para PCs normales, o qwen3:8b si tienes una tarjeta de 8 GB."
        $elegido = Read-Host "Nombre del modelo a descargar (Enter para $modeloPc)"
        if ($elegido) { $modeloPc = $elegido }
    }
}
elseif ($modo -eq "3") {
    Avisar ""
    Avisar "Modo gratis. Lo mejor es Groq (rápido y listo) como IA principal, Gemini de reserva y la IA de tu PC" Cyan
    Avisar "para lo fácil y para cuando se acabe el uso gratis del día de las otras." Cyan
    $conGroq = PedirClave "groq" "Groq" "https://console.groq.com/keys"
    $conGemini = PedirClave "gemini" "Gemini" "https://aistudio.google.com/apikey"
    $motor = if ($conGroq) { "groq" } elseif ($conGemini) { "gemini" } else { "ollama" }
    $iaLocal = $true
}
else {
    $plan = Read-Host "¿Qué plan tienes? 1) Claude  2) ChatGPT"
    $motor = if ($plan -eq "2") { "codex" } else { "claude_code" }
    if ($modo -eq "2") {
        if ($vram -eq 0) { Avisar "No veo tarjeta NVIDIA: la IA del PC irá lenta. Pruebo con un modelo pequeño ($modeloPc)." Yellow }
        $iaLocal = $true
    }
    $reserva = Read-Host "¿Quieres una IA gratis de reserva para cuando se acabe el límite de tu plan? (s/n)"
    if ($reserva -like "s*") { PedirClave "groq" "Groq" "https://console.groq.com/keys" | Out-Null }
}

$Motor = $motor; $ModeloPc = $modeloPc
$Opciones = if ($iaLocal) { "ia_local" } else { "" }
if ($iaLocal -or $motor -eq "ollama") {
    try { PasoOllama $modeloPc } catch { Avisar $_.Exception.Message Yellow; $Opciones = "" }
}
PasoAjustes

try {
    if ($motor -eq "claude_code") {
        $usarChrome = Read-Host "¿Tienes la extensión Claude in Chrome y quieres que Jarvis la use? (s/n)"
        if ($usarChrome -like "s*") { Guardar "c['usar_chrome'] = True" } else { Guardar "c['usar_chrome'] = False" }
        PasoClaude ($usarChrome -like "s*")
    }
    elseif ($motor -eq "codex") { PasoCodex }
    if ($motor -ne "claude_code") {
        PasoNavegador
        Avisar "Opcional: para que Jarvis use TU Chrome con tus sesiones iniciadas, instala la extensión Playwright"
        Avisar "(se abre la página), pulsa su icono y pega el token en Jarvis > Ajustes. Si no, Jarvis abre su propio Chrome."
        Start-Process "https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm"
    }
}
catch { Avisar $_.Exception.Message Yellow }

# Oírte en tu PC con Whisper (opcional): gratis, sin límite y sin enviar tu voz a Google
Avisar ""
$oido = if ($modo -eq "3") { "s" } else { Read-Host "¿Quieres que te oiga en tu PC con Whisper? Gratis, sin límite y privado (unos 500 MB) (s/n)" }
if ($oido -like "s*") {
    try { PasoWhisper; Avisar "Listo. La primera vez que arranques Jarvis descargará el modelo; mientras, te oye con Google." Green }
    catch { Avisar $_.Exception.Message Yellow }
}

# La voz de Jarvis en tu PC (opcional): ilimitada y sin internet
Avisar ""
Avisar "¿Instalar la voz de Jarvis en tu PC? Habla sin límite y sin internet (ocupa unos 5 GB)." Cyan
if ($vram -gt 0) { Avisar "Tienes tarjeta NVIDIA: irá rápida." }
else { Avisar "No veo tarjeta NVIDIA: funcionará, pero tardará unos segundos en cada frase." Yellow }
if ($modo -eq "3") { Avisar "En el modo gratis es lo recomendado (si no, habla con las voces de Microsoft, también gratis)." }
$vozLocal = Read-Host "Instalarla (s/n)"
if ($vozLocal -like "s*") {
    try {
        PasoVoz
        Avisar "Voz instalada. Para copiar la voz de Jarvis, la primera vez necesita tu clave de ElevenLabs:" Green
        Avisar "pégala en Jarvis > Ajustes > Voz de Jarvis. Después ya no gasta nada de ElevenLabs." Green
    }
    catch { Avisar $_.Exception.Message Yellow }
}

AccesosDirectos
Start-Process "$carpeta\.venv\Scripts\pythonw.exe" -ArgumentList "`"$carpeta\jarvis.py`"" -WorkingDirectory $carpeta
Avisar ""
Avisar "Listo. Jarvis está abierto y se iniciará solo al encender el PC (icono junto al reloj)." Green
Avisar "Pon tus atajos (como el Moodle) en Jarvis > Ajustes."
Read-Host "Pulsa Enter para cerrar"
