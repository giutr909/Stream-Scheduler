; Instalador do Stream Scheduler (Inno Setup 6)
; Compilado por build\build.ps1 — espera o app em dist\StreamScheduler\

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

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos:"
Name: "autostart"; Description: "Iniciar com o Windows (minimizado na bandeja, para os agendamentos sempre rodarem)"; GroupDescription: "Inicialização:"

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

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir o {#AppName} agora"; Flags: nowait postinstall skipifsilent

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
    if MsgBox('O Microsoft Edge WebView2 Runtime não foi encontrado e é necessário para a janela do app.' + #13#10 +
              'Deseja abrir a página de download agora?', mbConfirmation, MB_YESNO) = IDYES then
      ShellExec('open', 'https://developer.microsoft.com/microsoft-edge/webview2/', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    if MsgBox('Remover também seus dados (login do YouTube, agendamentos e log)?' + #13#10 +
              ExpandConstant('{localappdata}\StreamScheduler'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\StreamScheduler'), True, True, True);
end;
