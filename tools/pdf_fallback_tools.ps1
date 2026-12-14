<#
.SYNOPSIS
    Thin PowerShell wrapper forwarding fallback PDF page rendering, PNG cropping, and chunk helpers to extract_assets.exe.
.DESCRIPTION
    Provides -Action RenderPages, CropFromJson, PlanChunks, and CheckChunks by forwarding directly to
    tools\extract_assets\extract_assets.exe, which handles path safety, allowed-root checks, imaging,
    and long-document chunk planning/verification.
    Compatible with Windows PowerShell 5.1 and PowerShell 7+.
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('RenderPages', 'CropFromJson', 'PlanChunks', 'CheckChunks')]
    [string]$Action,

    [string]$PdfPath = '',
    [string]$OutDir = '.',
    [ValidateRange(0.5, 10.0)]
    [double]$Scale = 2.5,
    [string]$Pages = '',
    [string]$SpecJson = '',
    [string]$ManifestPath = 'work\assets\manifest.json',
    [string]$PlanPath = 'work\chunks\plan.json',
    [string]$GlossaryPath = 'work\glossary.md',
    [ValidateRange(5, 50)]
    [int]$MaxPages = 25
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

if ($Action -eq 'RenderPages') {
    if (-not $PdfPath -or -not $PdfPath.Trim()) {
        throw '-PdfPath is required for -Action RenderPages'
    }
    $scaleStr = $Scale.ToString([System.Globalization.CultureInfo]::InvariantCulture)
    $exeArgs = @('--mode', 'render-pages', "--out-dir=$OutDir", "--scale=$scaleStr")
    if ($Pages -and $Pages.Trim()) {
        $exeArgs += "--pages=$Pages"
    }
    $exeArgs += @('--', $PdfPath)
    Invoke-ExtractAssetsExe -Arguments $exeArgs
} elseif ($Action -eq 'CropFromJson') {
    if (-not $SpecJson -or -not $SpecJson.Trim()) {
        throw '-SpecJson is required for -Action CropFromJson'
    }
    Invoke-ExtractAssetsExe -Arguments @('--mode', 'crop-json', "--spec=$SpecJson", "--out-dir=$OutDir")
} elseif ($Action -eq 'PlanChunks') {
    $chunkOutDir = if ($OutDir -and $OutDir.Trim() -and $OutDir.Trim() -ne '.') { $OutDir } else { 'work\chunks' }
    Invoke-ExtractAssetsExe -Arguments @(
        '--mode', 'plan-chunks',
        "--manifest=$ManifestPath",
        "--out-dir=$chunkOutDir",
        "--max-pages=$MaxPages"
    )
} else {
    Invoke-ExtractAssetsExe -Arguments @(
        '--mode', 'check-chunks',
        "--plan=$PlanPath",
        "--glossary=$GlossaryPath"
    )
}
