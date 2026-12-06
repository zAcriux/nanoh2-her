param(
    [string]$PackageName = 'NanoH2_Windows_v0_2'
)
$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $PSScriptRoot
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $compiler)) {
    $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
}
if (-not (Test-Path -LiteralPath $compiler)) { throw 'No se encontro el compilador de .NET Framework.' }
if ([IO.Path]::GetFileName($PackageName) -ne $PackageName -or $PackageName -in @('.', '..')) {
    throw 'PackageName debe ser un nombre de carpeta simple.'
}
$packageDirectory = Join-Path (Join-Path $projectDirectory 'dist') $PackageName
if (Test-Path -LiteralPath $packageDirectory) { throw 'El paquete ya existe; usa otro PackageName.' }
$outputExe = Join-Path $projectDirectory 'NanoH2.exe'
& $compiler /nologo /target:winexe /platform:anycpu /optimize+ /reference:System.Windows.Forms.dll ("/out:" + $outputExe) (Join-Path $projectDirectory 'launcher\NanoH2Launcher.cs')
if ($LASTEXITCODE -ne 0) { throw 'No se pudo compilar NanoH2.exe.' }
$runtimeNode = Get-Command node -ErrorAction SilentlyContinue
if ($runtimeNode -and $runtimeNode.Source -like '*OpenAI.CodexPrimaryRuntime*') {
    $dependencies = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $runtimeNode.Source))
    $taskPython = Join-Path $dependencies 'python\python.exe'
    if (Test-Path -LiteralPath $taskPython) {
        [IO.File]::WriteAllText((Join-Path $projectDirectory 'python-runtime.txt'), $taskPython, [Text.UTF8Encoding]::new($false))
    }
}
New-Item -ItemType Directory -Path $packageDirectory | Out-Null
$files = @('NanoH2.exe','ver_modelo.py','ver_modelo.ps1','config.json','requirements.txt','README.md','ABRIR_NANOH2.txt','ejecutar.ps1')
foreach ($file in $files) {
    $source = Join-Path $projectDirectory $file
    if (Test-Path -LiteralPath $source) { Copy-Item -LiteralPath $source -Destination (Join-Path $packageDirectory $file) }
}
foreach ($directory in @('nanoh2','data','docs','tests','reports','launcher','scripts')) {
    $sourceDirectory = Join-Path $projectDirectory $directory
    foreach ($file in Get-ChildItem -LiteralPath $sourceDirectory -File -Recurse) {
        if ($file.FullName -match '[\\/]__pycache__[\\/]|[\\/]reports[\\/]posdoc[\\/]rendered[\\/]') { continue }
        $relative = $file.FullName.Substring($projectDirectory.Length + 1)
        $destination = Join-Path $packageDirectory $relative
        $destinationParent = Split-Path -Parent $destination
        if (-not (Test-Path -LiteralPath $destinationParent)) { New-Item -ItemType Directory -Path $destinationParent -Force | Out-Null }
        Copy-Item -LiteralPath $file.FullName -Destination $destination
    }
}
$zipPath = $packageDirectory + '.zip'
Compress-Archive -LiteralPath $packageDirectory -DestinationPath $zipPath -CompressionLevel Optimal
Write-Output ('Ejecutable: ' + $outputExe)
Write-Output ('Paquete: ' + $zipPath)
