# Gera o executável (PyInstaller) e o instalador (Inno Setup).
# Uso:  powershell -ExecutionPolicy Bypass -File build\build.ps1 [-SkipInstaller]
param([switch]$SkipInstaller)

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root

$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Host "Criando ambiente virtual..."
    python -m venv .venv
}

Write-Host "Instalando dependências..."
& $Py -m pip install -q --disable-pip-version-check --upgrade pip setuptools
& $Py -m pip install -q --disable-pip-version-check --upgrade -r requirements.txt pyinstaller pip-audit
if ($LASTEXITCODE) { throw "pip falhou" }

Write-Host "Verificando vulnerabilidades conhecidas nas dependências (pip-audit)..."
# Audita o ambiente instalado inteiro (o que vai para o pacote, inclusive o PyInstaller).
& $Py -m pip_audit --progress-spinner off
if ($LASTEXITCODE) { throw "pip-audit encontrou vulnerabilidades: atualize as dependências antes de gerar o instalador" }

$Version = (& $Py -c "from stream_scheduler.config import APP_VERSION; print(APP_VERSION)").Trim()
Write-Host "Versão $Version"

& $Py build\make_icon.py
if ($LASTEXITCODE) { throw "geração do ícone falhou" }

Write-Host "Empacotando com PyInstaller..."
& $Py -m PyInstaller --noconfirm --clean --log-level WARN --distpath dist --workpath build\work build\StreamScheduler.spec
if ($LASTEXITCODE) { throw "PyInstaller falhou" }
Write-Host "Copiando licença, política de privacidade e avisos de terceiros..."
Copy-Item LICENSE, PRIVACY.md dist\StreamScheduler\ -Force
& $Py build\collect_licenses.py dist\StreamScheduler\THIRD-PARTY-NOTICES.txt
if ($LASTEXITCODE) { throw "coleta das licenças falhou" }
Write-Host "Executável: dist\StreamScheduler\StreamScheduler.exe"

if ($SkipInstaller) { return }

$Iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) {
    throw "Inno Setup 6 não encontrado. Instale com: winget install JRSoftware.InnoSetup"
}

Write-Host "Gerando instalador..."
& $Iscc /Q "/DAppVersion=$Version" build\installer.iss
if ($LASTEXITCODE) { throw "Inno Setup falhou" }
Write-Host "Instalador: dist\StreamScheduler-Setup-$Version.exe"
