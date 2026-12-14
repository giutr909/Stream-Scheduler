; Instalador do Stream Scheduler (Inno Setup 6)
; Compilado por build/build.py — espera o app em dist\StreamScheduler\

#define AppName "Stream Scheduler"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppExe "StreamScheduler.exe"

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
OutputBaseFilename=StreamScheduler-Setup-{#AppVersion}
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
es.RemoveData=¿Eliminar también tus datos (inicio de sesión de YouTube, programaciones, registro y preferencias)?

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:Shortcuts}"
Name: "autostart"; Description: "{cm:AutoStart}"; GroupDescription: "{cm:Startup}"

[Files]
Source: "..\dist\StreamScheduler\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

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

procedure CurStepChanged(CurStep: TSetupStep);
var ErrorCode: Integer;
begin
  if (CurStep = ssPostInstall) and (not WebView2Installed()) then
    if MsgBox(CustomMessage('NoWebView2'), mbConfirmation, MB_YESNO) = IDYES then
      ShellExecAsOriginalUser('open', 'https://developer.microsoft.com/microsoft-edge/webview2/', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    if MsgBox(CustomMessage('RemoveData') + #13#10 +
              ExpandConstant('{localappdata}\StreamScheduler'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\StreamScheduler'), True, True, True);
end;
