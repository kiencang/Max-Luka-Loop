<#
.SYNOPSIS
    Thin PowerShell wrapper forwarding HTML image embedding, QA, reader shell injection, and PDF export to extract_assets.exe.
.DESCRIPTION
    Forwards -Action EmbedImages and -Action HtmlToPdf directly to tools\extract_assets\extract_assets.exe,
    which performs in-memory image optimization, Base64 embedding, Auto-QA, headless Edge/Chrome PDF export,
    and safe work directory cleanup with zero temp image files or PowerShell memory overhead.
    Compatible with Windows PowerShell 5.1 and PowerShell 7+.
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('EmbedImages', 'HtmlToPdf')]
    [string]$Action,

    [string]$HtmlPath = '',
    [string]$HeadPath = '',
    [string]$PlanPath = '',

    [string]$OutHtmlPath = '',
    [string]$OutPdfPath = '',
    [switch]$AlsoPdf,
    [switch]$PreserveLayout,

    [ValidateRange(1, 100)]
    [int]$JpegQuality = 95,

    [ValidateRange(0, 10000)]
    [int]$MaxImageWidth = 1400,

    [string]$CleanDir = '',

    [ValidateRange(5, 600)]
    [int]$PdfTimeoutSeconds = 60
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$pathGuardsScript = Join-Path $PSScriptRoot '_path_guards.ps1'
$pathGuardsItem = Get-Item -LiteralPath $pathGuardsScript -Force -ErrorAction SilentlyContinue
if (-not $pathGuardsItem -or $pathGuardsItem.PSIsContainer) {
    throw "Required helper script not found: $pathGuardsScript"
}
if ((($pathGuardsItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) -and ($pathGuardsItem.LinkType -in @('SymbolicLink', 'Junction'))) {
    throw "Refusing to dot-source symlink/junction: $pathGuardsScript"
}
. $pathGuardsScript

if ($Action -eq 'EmbedImages') {
    $hasHtml = ($HtmlPath -and $HtmlPath.Trim())
    $hasHead = ($HeadPath -and $HeadPath.Trim())
    $hasPlan = ($PlanPath -and $PlanPath.Trim())
    if ($hasHtml -and ($hasHead -or $hasPlan)) {
        throw 'Pass either -HtmlPath OR (-HeadPath and -PlanPath), not both.'
    }
    if ($hasHead -ne $hasPlan) {
        throw 'Both -HeadPath and -PlanPath are required together when assembling chunked HTML.'
    }
    if (-not $hasHtml -and -not $hasHead) {
        throw 'Provide either -HtmlPath or both -HeadPath and -PlanPath.'
    }

    $exeArgs = @('--mode', 'embed-images')
    if ($hasHtml) {
        $exeArgs += "--html=$HtmlPath"
    } else {
        $exeArgs += @("--head=$HeadPath", "--plan=$PlanPath")
    }
    $exeArgs += @(
        "--quality=$JpegQuality",
        "--max-width=$MaxImageWidth",
        "--timeout-seconds=$PdfTimeoutSeconds"
    )
    if ($OutHtmlPath -and $OutHtmlPath.Trim()) {
        $exeArgs += "--out-html=$OutHtmlPath"
    }
    if ($OutPdfPath -and $OutPdfPath.Trim()) {
        $exeArgs += "--out-pdf=$OutPdfPath"
    }
    if ($AlsoPdf) {
        $exeArgs += '--also-pdf'
    }
    if ($PreserveLayout) {
        $exeArgs += '--preserve-layout'
    }
    if ($CleanDir -and $CleanDir.Trim()) {
        $exeArgs += "--clean-dir=$CleanDir"
    }
    Invoke-ExtractAssetsExe -Arguments $exeArgs
} else {
    if (-not $HtmlPath -or -not $HtmlPath.Trim()) {
        throw '-HtmlPath is required for -Action HtmlToPdf'
    }
    $exeArgs = @(
        '--mode', 'html-to-pdf',
        "--html=$HtmlPath",
        "--timeout-seconds=$PdfTimeoutSeconds"
    )
    if ($OutPdfPath -and $OutPdfPath.Trim()) {
        $exeArgs += "--out-pdf=$OutPdfPath"
    }
    if ($CleanDir -and $CleanDir.Trim()) {
        $exeArgs += "--clean-dir=$CleanDir"
    }
    Invoke-ExtractAssetsExe -Arguments $exeArgs
}
