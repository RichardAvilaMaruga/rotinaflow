param([ValidateSet('run','google')][string]$Mode = 'run')
# Procura Python instalado ou o runtime já disponível no Codex deste computador.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonExecutables = @()
if (Test-Path -LiteralPath (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')) {
    $pythonExecutables += (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')
}
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCommand -and $pythonCommand.Source -notmatch 'Microsoft\\WindowsApps') {
    $pythonExecutables += $pythonCommand.Source
}
$runtimeRoot = Join-Path $env:ProgramFiles 'WindowsApps'
$runtimeFolders = Get-ChildItem -LiteralPath $runtimeRoot -Directory -Filter 'OpenAI.CodexPrimaryRuntime*' -ErrorAction SilentlyContinue
foreach ($folder in ($runtimeFolders | Sort-Object Name -Descending)) {
    $candidate = Join-Path $folder.FullName 'dependencies\python\python.exe'
    if (Test-Path -LiteralPath $candidate) { $pythonExecutables += $candidate }
}
if ($pythonExecutables.Count -gt 0) {
    $selectedPython = $pythonExecutables[0]
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $selectedPython = & py -3 -c 'import sys; print(sys.executable)'
} else {
    Write-Host 'Python não encontrado. Instale Python 3.10 ou superior e execute python app.py.'
    Read-Host 'Pressione Enter para fechar'
    exit 1
}
if ($Mode -eq 'google') {
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'credentials.json'))) {
        Write-Host 'Primeiro salve credentials.json nesta pasta. Consulte GOOGLE_CALENDAR.md.'
    } else {
        $venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
        if (-not (Test-Path -LiteralPath $venvPython)) {
            & $selectedPython -m venv .venv
            if ($LASTEXITCODE -ne 0) { throw 'Não foi possível criar o ambiente virtual.' }
        }
        & $venvPython -m pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw 'Instalação falhou. Confira conexão e Python instalado.' }
        & $venvPython app.py --google-connect
    }
} else {
    & $selectedPython app.py
}
Read-Host 'Pressione Enter para fechar'
