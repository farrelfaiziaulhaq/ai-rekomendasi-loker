param(
    [string]$Version = "v1.5.0"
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
New-Item -ItemType Directory -Force -Path (Join-Path $StageDir "docs\visio-preview") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $StageDir "paper") | Out-Null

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

$docFiles = @(
    "docs\Perhitungan-Algoritma-KarirAI.xlsx",
    "docs\Analisa-dan-Audit-E2E-KarirAI.vsdx",
    "docs\AUDIT-DAN-ANALISA-E2E.md",
    "docs\Presentasi-KarirAI-Monokrom.pptx",
    "docs\Presentasi-KarirAI-Monokrom.pdf",
    "docs\PENJELASAN_ALGORITMA_DAN_BUKTI.md",
    "docs\PEMETAAN_MATERI_PDF_DOSEN.md",
    "docs\PANDUAN_TANYA_JAWAB_DOSEN.md",
    "docs\PANDUAN_WINDOWS_DAN_FIREBASE.md"
)
foreach ($docFile in $docFiles) {
    $srcDoc = Join-Path $Root $docFile
    if (Test-Path $srcDoc) {
        Copy-Item $srcDoc (Join-Path $StageDir "docs\")
    }
}
if (Test-Path (Join-Path $Root "docs\visio-preview")) {
    Copy-Item (Join-Path $Root "docs\visio-preview\*.svg") (Join-Path $StageDir "docs\visio-preview\")
}
foreach ($paperFile in @("paper\KARYA_ILMIAH_SISTEM_REKOMENDASI_LOKER.pdf", "paper\KARYA_ILMIAH_SISTEM_REKOMENDASI_LOKER.docx")) {
    $srcPaper = Join-Path $Root $paperFile
    if (Test-Path $srcPaper) {
        Copy-Item $srcPaper (Join-Path $StageDir "paper\")
    }
}

# 1. start.bat: 1-klik penuh (Dual-Engine Firebase Emulator / Auto-Failover + Web :3000)
@"
@echo off
title KarirAI - Sistem Rekomendasi Lowongan Kerja (Rust + Dual-Engine Firebase)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
if errorlevel 1 (
    echo.
    echo [INFO] Terjadi kendala. Anda juga bisa mencoba start-offline.bat.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "start.bat")

# 2. start-offline.bat: mode instan <1 detik tanpa Java / Firebase CLI
@"
@echo off
title KarirAI - Mode Cepat Offline (Dual-Engine Mirror Lokal)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -NoEmulator %*
if errorlevel 1 (
    echo.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "start-offline.bat")

# 3. demo-kontras-bima.bat: buka langsung skenario kontras Persona Bima + Hitungan AI
@"
@echo off
title KarirAI - Demo Kontras Persona Bima + Hitungan AI White-Box
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Preset bima %*
if errorlevel 1 (
    echo.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "demo-kontras-bima.bat")

# 4. demo-evaluasi-ai.bat: buka langsung tab Evaluasi AI, Slide Dosen & Alur E2E
@"
@echo off
title KarirAI - Demo Evaluasi Ablasi AI, Slide Dosen & Alur E2E
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Preset lab %*
if errorlevel 1 (
    echo.
    pause
)
"@ | Set-Content -Encoding ASCII (Join-Path $StageDir "demo-evaluasi-ai.bat")

# 5. start-firebase-emulator.bat: alias eksplisit menyalakan Firebase Emulator + UI :4040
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

# 6. reset-data.bat: reset database ke kondisi awal lalu jalankan ulang server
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

# 7. cek-evaluasi-ai.bat: cetak studi kasus slide dosen + evaluasi Precision@K & NDCG@K
@"
@echo off
title Evaluasi Metrik AI (Precision@K, NDCG@K, Latensi Rust)
cd /d "%~dp0"
"%~dp0karir-ai.exe" --audit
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
