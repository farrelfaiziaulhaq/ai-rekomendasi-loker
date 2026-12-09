param(
    [switch]$EmulatorDeps
)

$ErrorActionPreference = "Continue"
Write-Host "=== Setup Lingkungan KarirAI v1.5.0 untuk Windows 10/11 ===" -ForegroundColor Cyan

if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    Write-Host "[1] Memasang Rustup (Toolchain Rust) via winget..." -ForegroundColor Yellow
    winget install --id Rustlang.Rustup -e --accept-source-agreements --accept-package-agreements
} else {
    Write-Host "[OK] Rust & Cargo sudah terpasang: $(cargo --version)" -ForegroundColor Green
}

if ($EmulatorDeps) {
    $needJava21 = $true
    $javaCmd = Get-Command java -ErrorAction SilentlyContinue
    if ($javaCmd) {
        $verOut = & java -version 2>&1 | Out-String
        if ($verOut -match 'version "(\d+)' -and ([int]$Matches[1] -ge 21)) {
            $needJava21 = $false
            Write-Host "[OK] Java >= 21 sudah terpasang." -ForegroundColor Green
        }
    }
    if ($needJava21) {
        Write-Host "[2] Memasang OpenJDK 21 (syarat Firebase Firestore Emulator)..." -ForegroundColor Yellow
        winget install --id Microsoft.OpenJDK.21 -e --accept-source-agreements --accept-package-agreements
    }
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Write-Host "[3] Memasang Node.js LTS (syarat Firebase CLI)..." -ForegroundColor Yellow
        winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements
    }
    if (-not (Get-Command firebase -ErrorAction SilentlyContinue)) {
        Write-Host "[4] Memasang firebase-tools global via npm..." -ForegroundColor Yellow
        npm install -g firebase-tools
    }
}

Write-Host "`n[SELESAI] Anda siap menjalankan aplikasi dengan klik dua kali run.bat!" -ForegroundColor Green
