param(
    [string]$Version = "v1.4.0"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "=== Membangun Paket Rilis Windows ($Version) ===" -ForegroundColor Cyan
cargo build --release

$PkgName = "karir-ai-$Version-windows-x86_64"
$DistDir = Join-Path $Root "dist"
$StageDir = Join-Path $DistDir $PkgName

if (Test-Path $StageDir) { Remove-Item -Recurse -Force $StageDir }
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $StageDir "data\processed") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $StageDir "docs") | Out-Null

Copy-Item (Join-Path $Root "target\release\karir-ai.exe") $StageDir
Copy-Item -Recurse (Join-Path $Root "static") (Join-Path $StageDir "static")
Copy-Item (Join-Path $Root "data\processed\*") (Join-Path $StageDir "data\processed\")
Copy-Item (Join-Path $Root "firebase.json") $StageDir
Copy-Item (Join-Path $Root ".firebaserc") $StageDir
Copy-Item (Join-Path $Root "firestore.rules") $StageDir
Copy-Item (Join-Path $Root ".env.example") $StageDir
Copy-Item (Join-Path $Root "README.md") $StageDir
Copy-Item (Join-Path $Root "run.ps1") $StageDir
Copy-Item (Join-Path $Root "setup.ps1") $StageDir

foreach ($docFile in @("docs\Presentasi-KarirAI-Monokrom.pptx", "docs\Presentasi-KarirAI-Monokrom.pdf")) {
    $srcDoc = Join-Path $Root $docFile
    if (Test-Path $srcDoc) {
        Copy-Item $srcDoc (Join-Path $StageDir "docs\")
    }
}

# 1. start.bat: 1-klik penuh (auto-Java >= 21, Firebase Emulator + Sync Firestore + Web :3000)
@"
@echo off
title KarirAI - Sistem Rekomendasi Lowongan Kerja (Rust + Firebase)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
if errorlevel 1 (
    echo.
    echo [INFO] Terjadi kendala. Anda juga bisa mencoba start-offline.bat bila Java/Firebase CLI belum tersedia.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "start.bat")

# 2. start-firebase-emulator.bat: alias eksplisit menyalakan Firebase Emulator + Web :3000 + UI :4040
@"
@echo off
title KarirAI + Firebase Emulator Suite (:4040)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Emulator %*
if errorlevel 1 (
    echo.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "start-firebase-emulator.bat")

# 3. start-offline.bat: mode cepat mirror lokal tanpa perlu Java / Firebase CLI
@"
@echo off
title KarirAI - Mode Cepat Tanpa Emulator
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -NoEmulator %*
if errorlevel 1 (
    echo.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "start-offline.bat")

# 4. reset-data.bat: reset database ke kondisi awal lalu jalankan ulang server
@"
@echo off
title KarirAI - Reset Data Awal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Reset %*
if errorlevel 1 (
    echo.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "reset-data.bat")

# 5. cek-evaluasi-ai.bat: cetak studi kasus slide dosen + evaluasi Precision@K & NDCG@K
@"
@echo off
title Evaluasi Metrik AI (Precision@K, NDCG@K, Latensi Rust)
cd /d "%~dp0"
"%~dp0karir-ai.exe" --case-study
echo.
"%~dp0karir-ai.exe" --eval
echo.
pause
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "cek-evaluasi-ai.bat")

$ZipPath = Join-Path $DistDir "$PkgName.zip"
$StableZipPath = Join-Path $DistDir "karir-ai-windows-x86_64.zip"
if (Test-Path $ZipPath) { Remove-Item -Force $ZipPath }
if (Test-Path $StableZipPath) { Remove-Item -Force $StableZipPath }
Compress-Archive -Path $StageDir -DestinationPath $ZipPath
Copy-Item -Path $ZipPath -Destination $StableZipPath -Force

$Hash = (Get-FileHash -Algorithm SHA256 $ZipPath).Hash.ToLower()
"$Hash  $PkgName.zip" | Set-Content -Encoding ASCII "$ZipPath.sha256"
"$Hash  karir-ai-windows-x86_64.zip" | Set-Content -Encoding ASCII "$StableZipPath.sha256"

Write-Host "[OK] Arsip rilis Windows siap: $ZipPath (+ alias $StableZipPath)" -ForegroundColor Green
