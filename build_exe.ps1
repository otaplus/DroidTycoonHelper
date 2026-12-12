$ErrorActionPreference = "Stop"

$PythonExe = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

Write-Host "Compilando DroidTycoonHelper.exe portable..." -ForegroundColor Cyan

& $PythonExe -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "DroidTycoonHelper" `
    --add-data "data;data" `
    --collect-all customtkinter `
    main.py

if ($LASTEXITCODE -ne 0) {
    throw "Falló la compilación con PyInstaller (código $LASTEXITCODE)."
}

Write-Host "Listo: dist\DroidTycoonHelper.exe" -ForegroundColor Green
