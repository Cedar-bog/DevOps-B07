# Export only the generated report, using an isolated hidden Word instance.
$ErrorActionPreference = 'Stop'
$reportRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$reportDocxPath = Join-Path $reportRoot 'output\docx\DevOps课程期末项目报告_初稿.docx'
$reportPdfDirectory = Join-Path $reportRoot 'output\pdf'
[void][IO.Directory]::CreateDirectory($reportPdfDirectory)
$reportPdfPath = Join-Path $reportPdfDirectory 'DevOps课程期末项目报告_初稿.pdf'
$reportWord = New-Object -ComObject Word.Application
$reportDocument = $null
try {
    $reportWord.Visible = $false
    $reportWord.DisplayAlerts = 0
    $reportDocument = $reportWord.Documents.Open($reportDocxPath, $false, $true, $false)
    $reportDocument.Repaginate()
    $reportDocument.ExportAsFixedFormat($reportPdfPath, 17)
    Write-Output ('Rendered pages: ' + $reportDocument.ComputeStatistics(2))
    Write-Output $reportPdfPath
} finally {
    if ($null -ne $reportDocument) {
        $reportDocument.Close(0)
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($reportDocument)
    }
    $reportWord.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($reportWord)
}
