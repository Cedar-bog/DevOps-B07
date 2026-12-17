# Render only the newly authored speech, without using the open report document.
$ErrorActionPreference = 'Stop'
$talkRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$talkDocxPath = Join-Path $talkRoot 'output\docx\DevOps课堂汇报讲稿_B07_初稿.docx'
$talkPdfDirectory = Join-Path $talkRoot 'output\pdf'
[void][IO.Directory]::CreateDirectory($talkPdfDirectory)
$talkPdfPath = Join-Path $talkPdfDirectory 'DevOps课堂汇报讲稿_B07_初稿.pdf'
$talkWord = New-Object -ComObject Word.Application
$talkDocument = $null
try {
    $talkWord.Visible = $false
    $talkWord.DisplayAlerts = 0
    $talkDocument = $talkWord.Documents.Open($talkDocxPath, $false, $true, $false)
    $talkDocument.Repaginate()
    $talkDocument.ExportAsFixedFormat($talkPdfPath, 17)
    Write-Output ('Rendered pages: ' + $talkDocument.ComputeStatistics(2))
    Write-Output $talkPdfPath
} finally {
    if ($null -ne $talkDocument) {
        $talkDocument.Close(0)
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($talkDocument)
    }
    $talkWord.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($talkWord)
}
