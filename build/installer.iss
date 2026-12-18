; Instalador do Stream Scheduler (Inno Setup 6)
; Compilado por build/build.py — espera o app em dist\StreamScheduler\

#define AppName "Stream Scheduler"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppExe "StreamScheduler.exe"
; /DLegacy (build/build.py --legacy): Windows 8.1 / Server 2012 / 2012 R2 / 2016.
#ifdef Legacy
  #define SrcDir "..\dist\legacy\StreamScheduler"
  #define Suffix "-legacy"
#else
  #define SrcDir "..\dist\StreamScheduler"
  #define Suffix ""
#endif

[Setup]
AppId={{6C1B7F4E-3A2D-4E8B-9F61-2D5C8A7E4B13}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Stream Scheduler
AppPublisherURL=https://github.com/giutr909/Stream-Scheduler
AppSupportURL=https://github.com/giutr909/Stream-Scheduler/issues
AppUpdatesURL=https://github.com/giutr909/Stream-Scheduler/releases
; Mostra a GPL v3 no assistente de instalação.
LicenseFile=..\LICENSE
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Instala por usuário, sem pedir administrador (pode escolher "para todos" no diálogo).
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=StreamScheduler-Setup-{#AppVersion}{#Suffix}
#ifdef Legacy
; Server 2012 (NT 6.2) em diante; o Windows 8 cliente é recusado em InitializeSetup.
MinVersion=6.2
#endif
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Pede para fechar o app aberto antes de instalar/desinstalar (mutex criado pelo app).
AppMutex=StreamSchedulerSingleInstance
CloseApplications=yes

; O idioma escolhido aqui também vira o idioma do app (ver [Registry]); depois dá para trocar em
; Configurações. Os termos de uso (work\TERMS.*.txt) são gerados por build/build.py.
ShowLanguageDialog=yes

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"; InfoBeforeFile: "work\TERMS.pt-BR.txt"
Name: "en"; MessagesFile: "compiler:Default.isl"; InfoBeforeFile: "work\TERMS.en.txt"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"; InfoBeforeFile: "work\TERMS.es.txt"

[CustomMessages]
ptbr.AppLanguage=pt-BR
en.AppLanguage=en
es.AppLanguage=es
ptbr.DesktopIcon=Criar atalho na Área de Trabalho
en.DesktopIcon=Create a desktop shortcut
es.DesktopIcon=Crear un acceso directo en el escritorio
ptbr.Shortcuts=Atalhos:
en.Shortcuts=Shortcuts:
es.Shortcuts=Accesos directos:
ptbr.AutoStart=Iniciar com o Windows (minimizado na bandeja, para os agendamentos sempre rodarem)
en.AutoStart=Start with Windows (minimized to the tray, so schedules always run)
es.AutoStart=Iniciar con Windows (minimizado en la bandeja, para que las programaciones siempre se ejecuten)
ptbr.Startup=Inicialização:
en.Startup=Startup:
es.Startup=Inicio:
ptbr.OpenNow=Abrir o %1 agora
en.OpenNow=Open %1 now
es.OpenNow=Abrir %1 ahora
ptbr.NoWebView2=O Microsoft Edge WebView2 Runtime não foi encontrado e é necessário para a janela do app.%nDeseja abrir a página de download agora?
en.NoWebView2=Microsoft Edge WebView2 Runtime was not found, and the app window needs it.%nDo you want to open the download page now?
es.NoWebView2=No se encontró Microsoft Edge WebView2 Runtime, que la ventana de la app necesita.%n¿Quieres abrir la página de descarga ahora?
ptbr.RemoveData=Remover também seus dados (login do YouTube, agendamentos, log e preferências)?
en.RemoveData=Also remove your data (YouTube sign-in, schedules, log and preferences)?
ptbr.Components=Componentes:
en.Components=Components:
es.Components=Componentes:
ptbr.InstallDeps=Instalar o que falta para a janela do app: %1 (precisa de internet)
en.InstallDeps=Install what the app window needs: %1 (requires internet)
es.InstallDeps=Instalar lo que necesita la ventana de la app: %1 (requiere internet)
ptbr.InstallingDotNet=Instalando o .NET Framework 4.8 (pode levar vários minutos)...
en.InstallingDotNet=Installing .NET Framework 4.8 (this can take several minutes)...
es.InstallingDotNet=Instalando .NET Framework 4.8 (puede tardar varios minutos)...
ptbr.InstallingWebView2=Instalando o Microsoft Edge WebView2 Runtime...
en.InstallingWebView2=Installing Microsoft Edge WebView2 Runtime...
es.InstallingWebView2=Instalando Microsoft Edge WebView2 Runtime...
ptbr.LegacyNoNative=Ainda faltam: %1.%n%nSem eles a janela do Stream Scheduler não abre. Deseja abrir a página de download agora?
en.LegacyNoNative=Still missing: %1.%n%nWithout them the Stream Scheduler window cannot open. Do you want to open the download page now?
es.LegacyNoNative=Todavía faltan: %1.%n%nSin ellos la ventana de Stream Scheduler no puede abrirse. ¿Desea abrir la página de descarga ahora?
ptbr.Win8NoNative=O Windows 8 (sem o .1) não suporta o .NET Framework 4.6.2 nem o Microsoft Edge WebView2, necessários para o Stream Scheduler. Atualize para o Windows 8.1 (gratuito) e instale de novo.
en.Win8NoNative=Windows 8 (not 8.1) does not support .NET Framework 4.6.2 or Microsoft Edge WebView2, which Stream Scheduler needs. Upgrade to Windows 8.1 (free) and install again.
es.Win8NoNative=Windows 8 (sin el .1) no admite .NET Framework 4.6.2 ni Microsoft Edge WebView2, necesarios para Stream Scheduler. Actualice a Windows 8.1 (gratis) e instale de nuevo.
es.RemoveData=¿Eliminar también tus datos (inicio de sesión de YouTube, programaciones, registro y preferencias)?

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:Shortcuts}"
Name: "autostart"; Description: "{cm:AutoStart}"; GroupDescription: "{cm:Startup}"
#ifdef Legacy
; Só aparece se faltar .NET 4.6.2+ ou WebView2; marcada por padrão (em modo silencioso também).
Name: "deps"; Description: "{cm:InstallDeps,{code:MissingList}}"; GroupDescription: "{cm:Components}"; Check: NeedsDeps
#endif

[Files]
#ifdef Legacy
; Instaladores oficiais da Microsoft (assinatura conferida por build/build.py); extraídos só se usados.
Source: "legacy\redist\MicrosoftEdgeWebview2Setup.exe"; Flags: dontcopy
Source: "legacy\redist\ndp48-web.exe"; Flags: dontcopy
#endif
Source: "{#SrcDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "StreamScheduler"; \
  ValueData: """{app}\{#AppExe}"" --minimized"; Tasks: autostart; Flags: uninsdeletevalue
; Remove a entrada de inicialização mesmo que tenha sido ativada pelo app.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "StreamScheduler"; \
  Flags: uninsdeletevalue dontcreatekey
; Idioma do app: o escolhido no instalador (o app lê no primeiro uso; Configurações tem prioridade).
Root: HKCU; Subkey: "Software\StreamScheduler"; ValueType: string; ValueName: "Language"; \
  ValueData: "{cm:AppLanguage}"; Flags: uninsdeletekey

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:OpenNow,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{localappdata}\StreamScheduler\instance.json"

[Code]
// O app usa o WebView2 (já incluso no Windows 11). Avisa se estiver faltando.
function WebView2Installed(): Boolean;
var V: String;
begin
  Result :=
    RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', V) or
    RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', V) or
    RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', V);
  Result := Result and (V <> '') and (V <> '0.0.0.0');
end;

#ifdef Legacy
var
  RestartNeeded: Boolean;

// Mesmo limite do pywebview: .NET Framework 4.6.2 (Release 394802).
function DotNet462Installed(): Boolean;
var R: Cardinal;
begin
  Result := RegQueryDWordValue(HKLM, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full', 'Release', R) and (R >= 394802);
end;

// Windows 8 (6.2) cliente: não aceita .NET 4.6.2+ nem WebView2. Server 2012 (também 6.2) aceita.
function IsWindows8Client(): Boolean;
var V: TWindowsVersion;
begin
  GetWindowsVersionEx(V);
  Result := (V.Major = 6) and (V.Minor = 2) and (V.ProductType = VER_NT_WORKSTATION);
end;

function MissingList(Param: String): String;
begin
  Result := '';
  if not DotNet462Installed() then
    Result := '.NET Framework 4.8';
  if not WebView2Installed() then begin
    if Result <> '' then
      Result := Result + ', ';
    Result := Result + 'Microsoft Edge WebView2 Runtime';
  end;
end;

function NeedsDeps(): Boolean;
begin
  Result := MissingList('') <> '';
end;

procedure SetStatus(const Msg: String);
begin
  WizardForm.StatusLabel.Caption := Msg;
  WizardForm.ProgressGauge.Style := npbstMarquee;
end;

// .NET 4.8 exige administrador: pede elevação (UAC) se o instalador estiver rodando sem ela.
procedure InstallDotNet();
var RC: Integer; Ok: Boolean; F: String;
begin
  SetStatus(CustomMessage('InstallingDotNet'));
  ExtractTemporaryFile('ndp48-web.exe');
  F := ExpandConstant('{tmp}\ndp48-web.exe');
  if IsAdmin() then
    Ok := Exec(F, '/q /norestart', '', SW_SHOW, ewWaitUntilTerminated, RC)
  else
    Ok := ShellExec('runas', F, '/q /norestart', '', SW_SHOW, ewWaitUntilTerminated, RC);
  Log(Format('.NET Framework 4.8: iniciado=%d código=%d', [Ord(Ok), RC]));
  if Ok and ((RC = 3010) or (RC = 1641)) then
    RestartNeeded := True;
end;

// Sem administrador o bootstrapper instala para o usuário atual; com ele, para todo o computador.
procedure InstallWebView2();
var RC: Integer; Ok: Boolean;
begin
  SetStatus(CustomMessage('InstallingWebView2'));
  ExtractTemporaryFile('MicrosoftEdgeWebview2Setup.exe');
  Ok := Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe'), '/silent /install', '', SW_HIDE,
             ewWaitUntilTerminated, RC);
  Log(Format('WebView2 Runtime: iniciado=%d código=%d', [Ord(Ok), RC]));
end;

// Windows 8 (cliente, sem o .1): o app não tem como abrir a janela; recusa a instalação.
function InitializeSetup(): Boolean;
begin
  Result := True;
  if IsWindows8Client() then begin
    SuppressibleMsgBox(CustomMessage('Win8NoNative'), mbCriticalError, MB_OK, IDOK);
    Result := False;
  end;
end;

function NeedRestart(): Boolean;
begin
  Result := RestartNeeded;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var ErrorCode: Integer; Missing: String;
begin
  if CurStep <> ssPostInstall then
    Exit;
  if WizardIsTaskSelected('deps') then begin
    if not DotNet462Installed() then
      InstallDotNet();
    if not WebView2Installed() then
      InstallWebView2();
  end;
  // .NET recém-instalado que pede reinício já conta como presente no registro.
  Missing := MissingList('');
  if Missing = '' then
    Exit;
  if SuppressibleMsgBox(FmtMessage(CustomMessage('LegacyNoNative'), [Missing]), mbConfirmation, MB_YESNO, IDNO) = IDYES then begin
    if not DotNet462Installed() then
      ShellExecAsOriginalUser('open', 'https://dotnet.microsoft.com/download/dotnet-framework/net48', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
    if not WebView2Installed() then
      ShellExecAsOriginalUser('open', 'https://go.microsoft.com/fwlink/p/?LinkId=2124703', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
  end;
end;
#else
procedure CurStepChanged(CurStep: TSetupStep);
var ErrorCode: Integer;
begin
  if (CurStep = ssPostInstall) and (not WebView2Installed()) then
    if MsgBox(CustomMessage('NoWebView2'), mbConfirmation, MB_YESNO) = IDYES then
      ShellExecAsOriginalUser('open', 'https://developer.microsoft.com/microsoft-edge/webview2/', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
end;
#endif

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    if MsgBox(CustomMessage('RemoveData') + #13#10 +
              ExpandConstant('{localappdata}\StreamScheduler'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\StreamScheduler'), True, True, True);
end;
