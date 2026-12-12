<#
.SYNOPSIS
    Descarga las imágenes (retratos) de cada droid desde Droid Archives y las
    guarda optimizadas en data/images/.

.DESCRIPTION
    Descarga el listado oficial de https://droidarchives.co.uk/data/droids.json,
    empareja cada droid por nombre con data/droids.json del proyecto y baja el
    retrato de la variante Base (DEFAULT). Cada imagen se reduce a un lienzo
    cuadrado de -Size píxeles con fondo transparente.

    Las imágenes son propiedad de sus autores; se usan aquí como referencia
    visual de un proyecto de fans sin ánimo de lucro. Fuente y créditos:
    https://droidarchives.co.uk/

.EXAMPLE
    pwsh -File .\tools\fetch_droid_images.ps1

.EXAMPLE
    pwsh -File .\tools\fetch_droid_images.ps1 -Size 512 -Force
#>
[CmdletBinding()]
param(
    [string] $DataFile,
    [string] $OutDir,
    [string] $SourceUrl = 'https://droidarchives.co.uk/data/droids.json',
    [int]    $Size     = 256,
    [string] $BaseUrl  = 'https://droidarchives.co.uk/',
    [switch] $Force
)

# $PSScriptRoot no está disponible en los valores por defecto de los parámetros.
$root = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
if (-not $DataFile) { $DataFile = Join-Path $root '..\data\droids.json' }
if (-not $OutDir)   { $OutDir   = Join-Path $root '..\data\images' }

$ErrorActionPreference = 'Stop'
$ProgressPreference    = 'SilentlyContinue'
Add-Type -AssemblyName System.Drawing

if (-not (Test-Path $DataFile)) { throw "No se encontró el archivo de datos: $DataFile" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$local = Get-Content $DataFile -Raw -Encoding UTF8 | ConvertFrom-Json

Write-Host "Descargando listado del sitio..." -ForegroundColor Cyan
$site = (Invoke-WebRequest -Uri $SourceUrl -UseBasicParsing -TimeoutSec 60).Content |
    ConvertFrom-Json

$byName = @{}
foreach ($s in $site) { $byName[$s.name] = $s }

function Resize-Png {
    param([string] $Source, [string] $Destination, [int] $Side)

    $img = [System.Drawing.Image]::FromFile($Source)
    try {
        $bmp = New-Object System.Drawing.Bitmap $Side, $Side
        try {
            $g = [System.Drawing.Graphics]::FromImage($bmp)
            try {
                $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
                $g.PixelOffsetMode   = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
                $g.SmoothingMode     = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
                $g.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
                $g.Clear([System.Drawing.Color]::Transparent)

                $scale = [Math]::Min($Side / $img.Width, $Side / $img.Height)
                $w = [int][Math]::Round($img.Width * $scale)
                $h = [int][Math]::Round($img.Height * $scale)
                $x = [int](($Side - $w) / 2)
                $y = [int](($Side - $h) / 2)

                $g.DrawImage($img, $x, $y, $w, $h)
            } finally { $g.Dispose() }

            $bmp.Save($Destination, [System.Drawing.Imaging.ImageFormat]::Png)
        } finally { $bmp.Dispose() }
    } finally { $img.Dispose() }
}

$ok = 0; $skipped = 0; $failed = @(); $noImage = @()
$index = 0
$total = $local.droids.Count

foreach ($d in $local.droids) {
    $index++
    $dest = Join-Path $OutDir ("{0}.png" -f $d.id)

    if ((Test-Path $dest) -and -not $Force) { $skipped++; continue }

    $entry = if ($byName.ContainsKey($d.name)) { $byName[$d.name] } else { $null }
    if (-not $entry -or -not $entry.portraits.DEFAULT) {
        $noImage += $d.name
        continue
    }

    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("droid_$($d.id).png")
    try {
        $url = $BaseUrl.TrimEnd('/') + '/' + $entry.portraits.DEFAULT.TrimStart('/')
        Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 60 -OutFile $tmp
        Resize-Png -Source $tmp -Destination $dest -Side $Size
        $ok++
        Write-Progress -Activity 'Descargando imágenes de droids' -Status $d.name -PercentComplete (($index / $total) * 100)
    } catch {
        $failed += "$($d.name): $($_.Exception.Message)"
    } finally {
        if (Test-Path $tmp) { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
    }
}

Write-Progress -Activity 'Descargando imágenes de droids' -Completed

$sum = (Get-ChildItem $OutDir -Filter *.png | Measure-Object -Property Length -Sum)
Write-Host ''
Write-Host ("Imágenes descargadas: {0}  (omitidas: {1})" -f $ok, $skipped) -ForegroundColor Green
Write-Host ("Carpeta: {0}  archivos: {1}  total: {2:N1} MB" -f (Resolve-Path $OutDir), $sum.Count, ($sum.Sum / 1MB))
Write-Host ("Tamaño por imagen: {0}x{0} px" -f $Size)

if ($noImage.Count) {
    Write-Host "Sin retrato en el sitio: $($noImage -join ', ')" -ForegroundColor Yellow
}
if ($failed.Count) {
    Write-Host "Fallos:" -ForegroundColor Red
    $failed | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    exit 1
}
