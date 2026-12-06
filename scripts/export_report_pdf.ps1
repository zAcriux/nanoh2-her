param(
    [string]$DocumentPath = 'reports\posdoc\NanoH2_reporte_posdoctoral.docx'
)
$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $PSScriptRoot
$inputDocument = [IO.Path]::GetFullPath((Join-Path $projectDirectory $DocumentPath))
$outputPdf = [IO.Path]::ChangeExtension($inputDocument, '.pdf')
if (-not (Test-Path -LiteralPath $inputDocument)) { throw 'El DOCX no existe.' }
$wordApplication = $null
$ownedDocument = $null
try {
    $wordApplication = New-Object -ComObject Word.Application
    $wordApplication.Visible = $false
    $wordApplication.DisplayAlerts = 0
    $ownedDocument = $wordApplication.Documents.Open($inputDocument, $false, $true, $false)
    $ownedDocument.Fields.Update() | Out-Null
    $ownedDocument.Repaginate()
    $ownedDocument.ExportAsFixedFormat($outputPdf, 17)
    Write-Output ('PDF: ' + $outputPdf)
    Write-Output ('Paginas: ' + $ownedDocument.ComputeStatistics(2))
} finally {
    if ($null -ne $ownedDocument) {
        $ownedDocument.Close(0)
        [Runtime.InteropServices.Marshal]::ReleaseComObject($ownedDocument) | Out-Null
    }
    if ($null -ne $wordApplication) {
        if ($wordApplication.Documents.Count -eq 0) { $wordApplication.Quit() }
        [Runtime.InteropServices.Marshal]::ReleaseComObject($wordApplication) | Out-Null
    }
}
