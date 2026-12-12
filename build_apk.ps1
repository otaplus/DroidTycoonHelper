$ErrorActionPreference = "Stop"

$env:JAVA_HOME = "F:\Program Files\Android\Android Studio\jbr"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME

$GradleBat = Get-ChildItem "$env:USERPROFILE\.gradle\wrapper\dists\gradle-9.6.0-bin" -Recurse -Filter "gradle.bat" | Select-Object -First 1 -ExpandProperty FullName
if (-not $GradleBat) {
    throw "No se encontró gradle.bat en la caché local."
}

Write-Host "Compilando DroidTycoonCatalogo.apk..." -ForegroundColor Cyan
Push-Location "android"
try {
    & $GradleBat assembleDebug --no-daemon
    if ($LASTEXITCODE -ne 0) {
        throw "Falló Gradle assembleDebug (código $LASTEXITCODE)."
    }
}
finally {
    Pop-Location
}

$ApkSource = "android\app\build\outputs\apk\debug\app-debug.apk"
New-Item -ItemType Directory -Path "dist" -Force | Out-Null
$ApkDest = "dist\DroidTycoonCatalogo.apk"
Copy-Item $ApkSource $ApkDest -Force

$SizeMB = (Get-Item $ApkDest).Length / 1MB
Write-Host ("APK listo: {0} ({1:N2} MB)" -f $ApkDest, $SizeMB) -ForegroundColor Green
