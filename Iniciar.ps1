# Procura Python instalado ou o runtime já disponível no Codex deste computador.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonExecutables = @()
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
    & $pythonExecutables[0] app.py
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 app.py
} else {
    Write-Host 'Python não encontrado. Instale Python 3.10 ou superior e execute python app.py.'
}
Read-Host 'Pressione Enter para fechar'
