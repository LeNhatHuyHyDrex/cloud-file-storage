# Refresh every field (TOC, list of figures, list of tables, SEQ numbers), save the .docx and export a PDF.
# Usage: powershell -File finalize_docx.ps1 <in.docx> <out.docx> <out.pdf>
param([string]$In, [string]$Out, [string]$Pdf)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open((Resolve-Path $In).Path, $false, $false)
    $doc.Fields.Update() | Out-Null
    foreach ($t in $doc.TablesOfContents) { $t.Update() | Out-Null }
    foreach ($t in $doc.TablesOfFigures) { $t.Update() | Out-Null }
    $doc.Repaginate()
    foreach ($t in $doc.TablesOfContents) { $t.UpdatePageNumbers() | Out-Null }
    foreach ($t in $doc.TablesOfFigures) { $t.UpdatePageNumbers() | Out-Null }
    $doc.SaveAs2($Out, 16)
    $doc.ExportAsFixedFormat($Pdf, 17)
    $pages = $doc.ComputeStatistics(2)
    $doc.Close($false)
    "pages=$pages"
} finally {
    $word.Quit()
}
