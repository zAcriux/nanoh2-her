param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ModelArguments
)
$ErrorActionPreference = 'Stop'
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$pythonExecutable = if ($pythonCommand) { $pythonCommand.Source } else { $null }
if (-not $pythonExecutable -or $pythonExecutable -like '*\Microsoft\WindowsApps\*') {
    # El entorno de Codex incluye Python aunque el alias de Windows no esté instalado.
    $runtimeNode = Get-Command node -ErrorAction SilentlyContinue
    if ($runtimeNode -and $runtimeNode.Source -like '*OpenAI.CodexPrimaryRuntime*') {
        $dependencyDirectory = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $runtimeNode.Source))
        $bundledPython = Join-Path $dependencyDirectory 'python\python.exe'
        if (Test-Path -LiteralPath $bundledPython) { $pythonExecutable = $bundledPython }
    }
}
if (-not $pythonExecutable -or -not (Test-Path -LiteralPath $pythonExecutable) -or $pythonExecutable -like '*\Microsoft\WindowsApps\*') {
    throw 'Instala Python 3.10 o posterior y ejecuta: python -m pip install -r requirements.txt'
}
Push-Location -LiteralPath $PSScriptRoot
try {
    & $pythonExecutable -m nanoh2 @ModelArguments
    $modelExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $modelExitCode
