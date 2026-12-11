; Instalador de Jarvis (Inno Setup 6). Lo compila GitHub Actions (.github/workflows/instalador.yml) y deja
; Jarvis-Instalador.exe en Releases. El asistente pregunta lo mismo que instalar.bat y luego llama a
; instalar.ps1 paso a paso (-Paso python, librerias, ollama, ajustes, claude, codex, navegador, whisper, voz).

#ifndef Version
  #define Version "1.0"
#endif

[Setup]
AppId={{7C4D2A61-3B8E-4F0A-9E51-4A7B2C9D1E30}
AppName=Jarvis
AppVersion={#Version}
AppVerName=Jarvis {#Version}
AppPublisher=Jarvis (código abierto)
AppPublisherURL=https://github.com/Samuel1111111111/Jarvis
AppSupportURL=https://github.com/Samuel1111111111/Jarvis/issues
DefaultDirName={autopf}\Jarvis
DisableProgramGroupPage=yes
; Sin permisos de administrador: se instala para tu usuario (en AppData\Local\Programs)
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
WizardSizePercent=110
WizardImageFile=lateral.bmp,lateral@2x.bmp
WizardSmallImageFile=pequena.bmp,pequena@2x.bmp
SetupIconFile=jarvis.ico
UninstallDisplayIcon={app}\jarvis.ico
UninstallDisplayName=Jarvis
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=Jarvis-Instalador
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Messages]
WelcomeLabel1=Bienvenido a Jarvis
WelcomeLabel2=Tu asistente de voz para Windows: le hablas y hace cosas en tu PC.%n%nEste asistente te pregunta qué quieres hacer (usar tu plan de Claude o ChatGPT, o todo gratis), instala lo necesario y deja Jarvis listo.%n%nNecesitas internet: según lo que elijas, descarga desde unos cientos de MB hasta unos 10 GB.
FinishedHeadingLabel=Jarvis está listo

[Tasks]
Name: "escritorio"; Description: "Acceso directo en el escritorio"
Name: "inicio"; Description: "Abrir Jarvis al encender el PC (escondido junto al reloj)"

[Files]
Source: "..\*"; DestDir: "{app}"; Excludes: "\.git\*,\.github\*,\dist\*,\instalador\*,\docs\*,\config.json,\claves.json,\uso_ia.csv,\.venv\*,\.voz_local\*,__pycache__\*,*.pyc,\muestras_voz\*"; Flags: recursesubdirs ignoreversion
; Tus ajustes no se pisan al actualizar
Source: "..\config.json"; DestDir: "{app}"; Flags: onlyifdoesntexist
Source: "jarvis.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Jarvis"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\jarvis.py"""; WorkingDir: "{app}"; IconFilename: "{app}\jarvis.ico"; AppUserModelID: "Jarvis.Asistente"; Comment: "Jarvis, asistente de voz"
Name: "{autodesktop}\Jarvis"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\jarvis.py"""; WorkingDir: "{app}"; IconFilename: "{app}\jarvis.ico"; AppUserModelID: "Jarvis.Asistente"; Comment: "Jarvis, asistente de voz"; Tasks: escritorio
Name: "{userstartup}\Jarvis"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\jarvis.py"" --oculto"; WorkingDir: "{app}"; IconFilename: "{app}\jarvis.ico"; AppUserModelID: "Jarvis.Asistente"; Tasks: inicio

[Run]
Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\jarvis.py"""; WorkingDir: "{app}"; Description: "Abrir Jarvis ahora"; Flags: postinstall nowait skipifsilent; Check: PuedeAbrir
; Al actualizarse solo (desde Jarvis, en silencio): se vuelve a abrir
Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\jarvis.py"""; WorkingDir: "{app}"; Flags: nowait; Check: ReabrirTrasActualizar

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\.voz_local"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: filesandordirs; Name: "{app}\navegador"
Type: filesandordirs; Name: "{app}\.playwright-mcp"
Type: filesandordirs; Name: "{app}\.codex_jarvis"
Type: files; Name: "{app}\instalacion.log"
Type: files; Name: "{app}\jarvis.log"
Type: files; Name: "{app}\.jarvis_sistema.txt"

[Code]
var
  PagModo, PagPlan, PagLista, PagExtras: TInputOptionWizardPage;
  PagClaves: TInputQueryWizardPage;
  TextoModo, TextoExtras: TNewStaticText;
  BotonOpenAI: TNewButton;
  HayNvidia, FalloGrave: Boolean;
  ExtrasPara, Fallos: String;

const
  MODO_PAGO = 0; MODO_MIXTO = 1; MODO_GRATIS = 2; MODO_LISTA = 3;
  EXTRA_IA_PC = 0; EXTRA_WHISPER = 1; EXTRA_VOZ = 2; EXTRA_CHROME = 3;

{ ---------------------------------------------------------------- lo elegido }

{ Jarvis se actualiza solo con: Jarvis-Instalador.exe /SILENT /ACTUALIZAR. Así solo pone los archivos nuevos y
  las librerías (lo que ya elegiste, tus claves y tus ajustes no se tocan). }
function EsActualizacion: Boolean;
begin
  Result := Pos('/ACTUALIZAR', Uppercase(GetCmdTail)) > 0;
end;

function Modo: Integer;
begin
  Result := PagModo.SelectedValueIndex;
end;

function Motor: String;
begin
  case Modo of
    MODO_PAGO, MODO_MIXTO:
      if PagPlan.SelectedValueIndex = 1 then Result := 'codex' else Result := 'claude_code';
    MODO_GRATIS:
      if Trim(PagClaves.Values[0]) <> '' then Result := 'groq'
      else if Trim(PagClaves.Values[1]) <> '' then Result := 'gemini'
      else Result := 'ollama';
  else
    case PagLista.SelectedValueIndex of
      1: Result := 'codex';
      2: Result := 'openai';
      3: Result := 'groq';
      4: Result := 'gemini';
      5: Result := 'ollama';
    else
      Result := 'claude_code';
    end;
  end;
end;

function NombreMotor(M: String): String;
begin
  if M = 'claude_code' then Result := 'Claude (tu plan Pro o Max)'
  else if M = 'codex' then Result := 'ChatGPT (tu plan)'
  else if M = 'openai' then Result := 'ChatGPT (clave de API)'
  else if M = 'groq' then Result := 'Groq (gratis)'
  else if M = 'gemini' then Result := 'Gemini (gratis)'
  else Result := 'Ollama, la IA de tu PC (gratis)';
end;

function Extra(I: Integer): Boolean;
begin
  Result := PagExtras.Values[I] and PagExtras.CheckListBox.ItemEnabled[I];
end;

function IaDelPc: Boolean;
begin
  Result := Extra(EXTRA_IA_PC) or (Motor = 'ollama');
end;

{ ---------------------------------------------------------------- páginas }

procedure AlElegirModo(Sender: TObject);
begin
  case Modo of
    MODO_PAGO:
      TextoModo.Caption := 'Jarvis usa tu suscripción de Claude o ChatGPT, sin pagar nada más. Gasta lo justo: lo sencillo lo hace sin IA o con un modelo más ligero, y lo difícil con el mejor.';
    MODO_MIXTO:
      TextoModo.Caption := 'Tu plan de pago para lo difícil y, para lo fácil (chistes, datos, cuentas), una IA gratis que funciona en tu PC. Así el límite de tu plan dura mucho más. Va mejor con tarjeta gráfica.';
    MODO_GRATIS:
      TextoModo.Caption := 'Sin pagar nada: Groq (rápido y listo) como IA principal, Gemini de reserva y la IA de tu PC para lo fácil y para cuando se acabe el uso gratis del día. Te oye y te habla también en tu PC.';
  else
    TextoModo.Caption := 'Eliges tú la IA de la lista: Claude, ChatGPT (con tu plan o con clave de API), Groq, Gemini u Ollama.';
  end;
end;

procedure AbrirWeb(Sender: TObject);
var
  Codigo: Integer;
  Web: String;
begin
  case TNewButton(Sender).Tag of
    0: Web := 'https://console.groq.com/keys';
    1: Web := 'https://aistudio.google.com/apikey';
  else
    Web := 'https://platform.openai.com/api-keys';
  end;
  ShellExec('open', Web, '', '', SW_SHOWNORMAL, ewNoWait, Codigo);
end;

procedure BotonClave(I: Integer);
var
  Boton: TNewButton;
begin
  Boton := TNewButton.Create(PagClaves);
  Boton.Parent := PagClaves.Surface;
  Boton.Caption := 'Conseguir clave';
  Boton.Tag := I;
  Boton.Width := ScaleX(120);
  Boton.Height := PagClaves.Edits[I].Height + ScaleY(2);
  Boton.Left := PagClaves.SurfaceWidth - Boton.Width;
  Boton.Top := PagClaves.Edits[I].Top - ScaleY(1);
  Boton.OnClick := @AbrirWeb;
  PagClaves.Edits[I].Width := PagClaves.SurfaceWidth - Boton.Width - ScaleX(8);
  if I = 2 then BotonOpenAI := Boton;
end;

procedure InitializeWizard;
begin
  HayNvidia := FileExists(ExpandConstant('{sys}\nvidia-smi.exe'));

  PagModo := CreateInputOptionPage(wpLicense, '¿Qué quieres hacer?',
    'Elige cómo quieres usar Jarvis. Todo se puede cambiar luego en Ajustes.', '', True, False);
  PagModo.Add('Usar mi plan de pago (Claude o ChatGPT)');
  PagModo.Add('Mixto: mi plan de pago y una IA gratis en mi PC para lo fácil');
  PagModo.Add('Todo gratis');
  PagModo.Add('Elegir yo la IA de una lista');
  PagModo.SelectedValueIndex := MODO_PAGO;
  PagModo.CheckListBox.Height := ScaleY(104);
  PagModo.CheckListBox.OnClickCheck := @AlElegirModo;
  TextoModo := TNewStaticText.Create(PagModo);
  TextoModo.Parent := PagModo.Surface;
  TextoModo.AutoSize := False;
  TextoModo.WordWrap := True;
  TextoModo.Left := 0;
  TextoModo.Top := PagModo.CheckListBox.Top + PagModo.CheckListBox.Height + ScaleY(12);
  TextoModo.Width := PagModo.SurfaceWidth;
  TextoModo.Height := ScaleY(90);
  AlElegirModo(nil);

  PagPlan := CreateInputOptionPage(PagModo.ID, 'Tu plan de pago', '¿Qué plan tienes?',
    'Jarvis lo usa por detrás con tu cuenta: luego se abre el navegador para que inicies sesión.', True, False);
  PagPlan.Add('Claude Pro o Max (recomendado)');
  PagPlan.Add('ChatGPT Plus, Pro, Business, Edu o Enterprise');
  PagPlan.SelectedValueIndex := 0;

  PagLista := CreateInputOptionPage(PagPlan.ID, 'Elige la IA', '¿Qué inteligencia quieres que use Jarvis?', '', True, False);
  PagLista.Add('Claude con tu plan Pro o Max (de pago, recomendado)');
  PagLista.Add('ChatGPT con tu plan Plus, Pro, Business, Edu o Enterprise (de pago)');
  PagLista.Add('ChatGPT con clave de la API de OpenAI (pago por uso)');
  PagLista.Add('Groq (gratis; la opción gratis con más uso al día)');
  PagLista.Add('Gemini (gratis; pocas peticiones al día)');
  PagLista.Add('Ollama (en tu PC, sin límites; va mejor con un PC potente)');
  PagLista.SelectedValueIndex := 0;

  PagClaves := CreateInputQueryPage(PagLista.ID, 'Claves gratis', 'Groq y Gemini son gratis y no piden tarjeta.',
    'Pulsa «Conseguir clave», entra con tu cuenta (Google o correo), crea una clave y pégala aquí. Se guardan solo en este PC. Puedes dejarlas vacías y ponerlas luego en Ajustes.');
  PagClaves.Add('Clave de Groq:', True);
  PagClaves.Add('Clave de Gemini:', True);
  PagClaves.Add('Clave de la API de OpenAI:', True);
  BotonClave(0);
  BotonClave(1);
  BotonClave(2);

  PagExtras := CreateInputOptionPage(PagClaves.ID, 'Extras gratis', 'Elige qué más quieres instalar.', '', False, False);
  PagExtras.Add('La IA de tu PC para lo fácil (Ollama, unos 5 GB)');
  PagExtras.Add('Oírte con Whisper en tu PC: gratis, sin límite y privado (unos 500 MB)');
  PagExtras.Add('La voz de Jarvis en tu PC: ilimitada y sin internet (unos 5 GB)');
  PagExtras.Add('Usar mi Chrome con la extensión Claude in Chrome');
  PagExtras.CheckListBox.Height := ScaleY(110);
  TextoExtras := TNewStaticText.Create(PagExtras);
  TextoExtras.Parent := PagExtras.Surface;
  TextoExtras.AutoSize := False;
  TextoExtras.WordWrap := True;
  TextoExtras.Left := 0;
  TextoExtras.Top := PagExtras.CheckListBox.Top + PagExtras.CheckListBox.Height + ScaleY(12);
  TextoExtras.Width := PagExtras.SurfaceWidth;
  TextoExtras.Height := ScaleY(100);
  if HayNvidia then
    TextoExtras.Caption := 'Tienes tarjeta NVIDIA: la IA, Whisper y la voz de tu PC irán rápidas.'
  else
    TextoExtras.Caption := 'No veo tarjeta NVIDIA: la IA y la voz de tu PC funcionarán, pero más lentas (unos segundos por respuesta).';
  TextoExtras.Caption := TextoExtras.Caption + #13#10#13#10 +
    'La voz de Jarvis en tu PC necesita una vez tu clave gratis de ElevenLabs para copiar la voz (se pone en Ajustes). Sin ella, Jarvis habla con las voces de Microsoft, también gratis.';
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if PageID = PagPlan.ID then Result := (Modo <> MODO_PAGO) and (Modo <> MODO_MIXTO)
  else if PageID = PagLista.ID then Result := Modo <> MODO_LISTA
  else if PageID = PagClaves.ID then
    Result := (Modo = MODO_LISTA) and (PagLista.SelectedValueIndex = 5);
end;

procedure PonerExtras;
var
  Clave: String;
begin
  { Lo recomendado para lo elegido (solo al llegar con otra elección: si ya los has cambiado, se respetan) }
  Clave := IntToStr(Modo) + Motor;
  if ExtrasPara = Clave then Exit;
  ExtrasPara := Clave;
  PagExtras.Values[EXTRA_IA_PC] := (Modo = MODO_MIXTO) or (Modo = MODO_GRATIS);
  PagExtras.Values[EXTRA_WHISPER] := Modo = MODO_GRATIS;
  PagExtras.Values[EXTRA_VOZ] := (Modo = MODO_GRATIS) and HayNvidia;
  PagExtras.Values[EXTRA_CHROME] := False;
  PagExtras.CheckListBox.ItemEnabled[EXTRA_IA_PC] := Motor <> 'ollama';
  PagExtras.CheckListBox.ItemEnabled[EXTRA_CHROME] := Motor = 'claude_code';
end;

procedure CurPageChanged(CurPageID: Integer);
var
  ConOpenAI: Boolean;
begin
  if CurPageID = PagClaves.ID then begin
    ConOpenAI := (Modo = MODO_LISTA) and (PagLista.SelectedValueIndex = 2);
    PagClaves.Edits[2].Visible := ConOpenAI;
    PagClaves.PromptLabels[2].Visible := ConOpenAI;
    BotonOpenAI.Visible := ConOpenAI;
    if Modo = MODO_GRATIS then begin
      PagClaves.PromptLabels[0].Caption := 'Clave de Groq (tu IA principal, recomendada):';
      PagClaves.PromptLabels[1].Caption := 'Clave de Gemini (de reserva):';
    end else begin
      PagClaves.PromptLabels[0].Caption := 'Clave de Groq (de reserva, por si se acaba el uso de tu IA; opcional):';
      PagClaves.PromptLabels[1].Caption := 'Clave de Gemini (otra reserva; opcional):';
    end;
  end
  else if CurPageID = PagExtras.ID then PonerExtras
  else if CurPageID = wpFinished then begin
    if FalloGrave then
      WizardForm.FinishedLabel.Caption := 'No se ha podido terminar la instalación. Comprueba que tienes internet y vuelve a abrir el instalador: lo ya descargado no se repite. Los detalles están en instalacion.log, en la carpeta de Jarvis.'
    else begin
      WizardForm.FinishedLabel.Caption := 'Jarvis ya está instalado. Di «Jarvis» y lo que necesites, o escríbele en su ventana. Tus atajos (como el Moodle) se ponen en Ajustes.';
      if Extra(EXTRA_VOZ) then
        WizardForm.FinishedLabel.Caption := WizardForm.FinishedLabel.Caption + #13#10#13#10 + 'Para la voz de Jarvis en tu PC, pega una vez tu clave gratis de ElevenLabs en Ajustes → Voz de Jarvis.';
      if Fallos <> '' then
        WizardForm.FinishedLabel.Caption := WizardForm.FinishedLabel.Caption + #13#10#13#10 + 'No se ha podido: ' + Fallos + '. Jarvis funciona sin eso; puedes volver a abrir el instalador para reintentarlo (detalles en instalacion.log).';
    end;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = PagClaves.ID) and (Modo = MODO_GRATIS) and
     (Trim(PagClaves.Values[0]) = '') and (Trim(PagClaves.Values[1]) = '') then
    Result := MsgBox('Sin claves de Groq ni de Gemini, todo lo hará la IA de tu PC: funciona, pero es más lenta y se lía más con tareas largas.' + #13#10#13#10 + '¿Seguir así?', mbConfirmation, MB_YESNO) = IDYES;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  S: String;
begin
  S := 'Tu IA:' + NewLine + Space + NombreMotor(Motor) + NewLine;
  if (Motor <> 'groq') and (Trim(PagClaves.Values[0]) <> '') then S := S + Space + 'Groq de reserva' + NewLine;
  if (Motor <> 'gemini') and (Trim(PagClaves.Values[1]) <> '') then S := S + Space + 'Gemini de reserva' + NewLine;
  S := S + NewLine + 'Se instala:' + NewLine + Space + 'Jarvis y Python (si no lo tienes)' + NewLine;
  if Motor = 'claude_code' then S := S + Space + 'Claude Code (luego inicias sesión con tu cuenta)' + NewLine;
  if Motor = 'codex' then S := S + Space + 'Codex y Node.js (luego inicias sesión con tu cuenta de ChatGPT)' + NewLine;
  if IaDelPc then S := S + Space + 'Ollama, la IA de tu PC' + NewLine;
  if Extra(EXTRA_WHISPER) then S := S + Space + 'Whisper, para oírte en tu PC' + NewLine;
  if Extra(EXTRA_VOZ) then S := S + Space + 'La voz de Jarvis en tu PC' + NewLine;
  S := S + NewLine + MemoDirInfo + NewLine;
  if MemoTasksInfo <> '' then S := S + NewLine + MemoTasksInfo + NewLine;
  Result := S;
end;

{ ---------------------------------------------------------------- instalar }

procedure CerrarJarvis;
var
  Codigo: Integer;
begin
  { Si Jarvis está abierto, se cierra (si no, no se pueden actualizar ni borrar sus archivos) }
  Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -Command "Get-Process pythonw, python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like ''' +
    ExpandConstant('{app}') + '\*'' } | Stop-Process -Force"', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  CerrarJarvis;
  Result := '';
end;

function EjecutarPaso(Paso, Titulo, Parametros: String; Visible: Boolean): Boolean;
var
  Codigo: Integer;
  Orden: String;
begin
  WizardForm.StatusLabel.Caption := Titulo;
  WizardForm.FilenameLabel.Caption := 'Puede tardar unos minutos. Los detalles quedan en instalacion.log.';
  Orden := '-NoProfile -ExecutionPolicy Bypass -File instalar.ps1 -Paso ' + Paso + Parametros;
  if Visible then
    { Pasos en los que hay que iniciar sesión: se ve su ventana }
    Result := Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'), Orden, ExpandConstant('{app}'),
                   SW_SHOWNORMAL, ewWaitUntilTerminated, Codigo) and (Codigo = 0)
  else begin
    { Con rutas relativas a la carpeta de Jarvis: así no importa si tu usuario tiene acentos o espacios }
    SaveStringToFile(ExpandConstant('{app}\paso.cmd'),
      '@echo off' + #13#10 + 'chcp 65001 >nul' + #13#10 +
      'echo ===== ' + Paso + ' =====>> instalacion.log' + #13#10 +
      '"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" ' + Orden + ' >> instalacion.log 2>&1' + #13#10 +
      'exit /b %errorlevel%' + #13#10, False);
    Result := Exec(ExpandConstant('{cmd}'), '/c paso.cmd', ExpandConstant('{app}'), SW_HIDE,
                   ewWaitUntilTerminated, Codigo) and (Codigo = 0);
  end;
  if not Result then begin
    if Fallos <> '' then Fallos := Fallos + ', ';
    Fallos := Fallos + Lowercase(Copy(Titulo, 1, 1)) + Copy(Titulo, 2, Length(Titulo));
  end;
end;

procedure Instalar;
var
  Claves: TArrayOfString;
  Opciones, Parametros, M: String;
  N: Integer;
begin
  M := Motor;
  WizardForm.ProgressGauge.Style := npbstMarquee;

  if not EjecutarPaso('python', 'Preparando Python', '', False) or
     not EjecutarPaso('librerias', 'Instalando las librerías de Jarvis', '', False) then begin
    FalloGrave := True;
    if not EsActualizacion then
    MsgBox('No se ha podido instalar lo básico de Jarvis. Comprueba que tienes internet y vuelve a abrir el instalador.' + #13#10 +
           'Los detalles están en instalacion.log, en la carpeta de Jarvis.', mbError, MB_OK);
    Exit;
  end;
  if EsActualizacion then begin
    DeleteFile(ExpandConstant('{app}\paso.cmd'));
    Exit;
  end;

  Opciones := '';
  if IaDelPc then begin
    if EjecutarPaso('ollama', 'Instalando la IA de tu PC y descargando su modelo (varios GB)', '', False) then begin
      if Extra(EXTRA_IA_PC) then Opciones := 'ia_local';
    end;
  end;
  if (M = 'claude_code') and not Extra(EXTRA_CHROME) then begin
    if Opciones <> '' then Opciones := Opciones + ',';
    Opciones := Opciones + 'sin_chrome';
  end;

  { Las claves van en un archivo que instalar.ps1 borra nada más leerlo (no en la línea de órdenes) }
  N := 0;
  SetArrayLength(Claves, 3);
  if Trim(PagClaves.Values[0]) <> '' then begin Claves[N] := 'groq=' + Trim(PagClaves.Values[0]); N := N + 1; end;
  if Trim(PagClaves.Values[1]) <> '' then begin Claves[N] := 'gemini=' + Trim(PagClaves.Values[1]); N := N + 1; end;
  if (M = 'openai') and (Trim(PagClaves.Values[2]) <> '') then begin Claves[N] := 'openai=' + Trim(PagClaves.Values[2]); N := N + 1; end;
  SetArrayLength(Claves, N);
  Parametros := ' -Motor ' + M;
  if Opciones <> '' then Parametros := Parametros + ' -Opciones ' + Opciones;
  if N > 0 then begin
    SaveStringsToUTF8File(ExpandConstant('{app}\claves_nuevas.txt'), Claves, False);
    Parametros := Parametros + ' -ArchivoClaves claves_nuevas.txt';
  end;
  EjecutarPaso('ajustes', 'Guardando lo que has elegido', Parametros, False);
  DeleteFile(ExpandConstant('{app}\claves_nuevas.txt'));

  if M = 'claude_code' then begin
    if Extra(EXTRA_CHROME) then Parametros := ' -Opciones chrome_claude' else Parametros := '';
    EjecutarPaso('claude', 'Preparando Claude: inicia sesión en la ventana que se abre', Parametros, True);
  end
  else if M = 'codex' then
    EjecutarPaso('codex', 'Preparando ChatGPT: inicia sesión en la ventana que se abre', '', True);
  if (M <> 'claude_code') or (N > 0) then
    EjecutarPaso('navegador', 'Preparando Chrome para Jarvis (Node.js y Playwright)', '', False);
  if Extra(EXTRA_WHISPER) then
    EjecutarPaso('whisper', 'Instalando Whisper para oírte en tu PC', '', False);
  if Extra(EXTRA_VOZ) then
    EjecutarPaso('voz', 'Instalando la voz de Jarvis en tu PC (unos 5 GB: es lo que más tarda)', '', False);

  DeleteFile(ExpandConstant('{app}\paso.cmd'));
  WizardForm.ProgressGauge.Style := npbstNormal;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then Instalar;
end;

function PuedeAbrir: Boolean;
begin
  Result := not FalloGrave;
end;

function ReabrirTrasActualizar: Boolean;
begin
  Result := EsActualizacion and WizardSilent;
end;

{ ---------------------------------------------------------------- final y desinstalar }

function InitializeUninstall: Boolean;
begin
  CerrarJarvis;
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and DirExists(ExpandConstant('{app}')) then
    if MsgBox('¿Borrar también tus ajustes, tus claves y lo que Jarvis recuerda?' + #13#10 +
              'Si vas a volver a instalarlo, di que no y lo encontrarás todo igual.', mbConfirmation, MB_YESNO) = IDYES then
      DelTree(ExpandConstant('{app}'), True, True, True);
end;
