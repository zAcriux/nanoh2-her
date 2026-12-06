$ErrorActionPreference = 'Stop'
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$taskPython = if ($pythonCommand) { $pythonCommand.Source } else { $null }
if (-not $taskPython -or $taskPython -like '*\Microsoft\WindowsApps\*') {
    $runtimeNode = Get-Command node -ErrorAction SilentlyContinue
    if ($runtimeNode -and $runtimeNode.Source -like '*OpenAI.CodexPrimaryRuntime*') {
        $dependencyDirectory = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $runtimeNode.Source))
        $candidatePython = Join-Path $dependencyDirectory 'python\python.exe'
        if (Test-Path -LiteralPath $candidatePython) { $taskPython = $candidatePython }
    }
}
if (-not $taskPython -or $taskPython -like '*\Microsoft\WindowsApps\*') {
    throw 'No se encontro Python. Instala Python con Tkinter y NumPy para abrir esta ventana.'
}
& $taskPython (Join-Path $PSScriptRoot 'ver_modelo.py')
exit $LASTEXITCODE
