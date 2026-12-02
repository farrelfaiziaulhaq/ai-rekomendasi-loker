#Requires -Version 5.1
<#
.SYNOPSIS
  Peluncur 1-klik KarirAI (Rust + Google Firebase Emulator Suite).
  Secara default langsung menyalakan Firebase Auth (:9098), Cloud Firestore (:8088),
  Emulator UI (:4040), sinkronisasi otomatis dataset ke Firestore, dan server web (:3000).
.EXAMPLE
  .\run.ps1             # Jalan penuh E2E (Firebase Emulator + Sync DB + Web :3000)
  .\run.ps1 -Reset      # Reset data ke kondisi awal lalu jalankan server + Firestore
  .\run.ps1 -Eval       # Cetak tabel evaluasi ablasi Precision@K & NDCG@K di terminal
  .\run.ps1 -CaseStudy  # Cetak verifikasi angka studi kasus slide PDF dosen
  .\run.ps1 -NoEmulator # Jalankan mode penyimpanan lokal mirror tanpa Firebase Emulator
  .\run.ps1 -NoBrowser  # Jalankan tanpa membuka tab browser otomatis
#>
param(
    [switch]$Emulator,
    [switch]$NoEmulator,
    [switch]$Reset,
    [switch]$Eval,
    [switch]$CaseStudy,
    [switch]$Release,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$cargo  = Join-Path $env:USERPROFILE ".cargo\bin"
$npmBin = Join-Path $env:APPDATA "npm"
$env:Path = "$cargo;$npmBin;$env:Path"
if (-not $env:JAVA_TOOL_OPTIONS) { $env:JAVA_TOOL_OPTIONS = "-Xms16m -Xmx192m -XX:+UseSerialGC" }

function Write-Ok($msg)   { Write-Host "[OK] $msg" -ForegroundColor Green }
function Write-Info($msg) { Write-Host "[..] $msg" -ForegroundColor Yellow }
function Stop-Fail($msg)  { Write-Host "[X]  $msg" -ForegroundColor Red; exit 1 }

function Get-JavaMajor([string]$JavaExe) {
    try {
        $jdkHome = Split-Path -Parent (Split-Path -Parent $JavaExe)
        $relFile = Join-Path $jdkHome "release"
        if (Test-Path $relFile) {
            $txt = Get-Content $relFile -Raw -ErrorAction SilentlyContinue
            if ($txt -match 'JAVA_VERSION="(\d+)') { return [int]$Matches[1] }
        }
    } catch {}
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $JavaExe; $psi.Arguments = "-version"
        $psi.RedirectStandardError = $true; $psi.RedirectStandardOutput = $true
        $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
        $proc = [System.Diagnostics.Process]::Start($psi)
        $out = $proc.StandardError.ReadToEnd() + "`n" + $proc.StandardOutput.ReadToEnd()
        $proc.WaitForExit()
        if ($out -match 'version "(\d+)') { return [int]$Matches[1] }
    } catch {}
    return 0
}

function Ensure-Java21 {
    $cur = Get-Command java -ErrorAction SilentlyContinue
    if ($cur -and (Get-JavaMajor $cur.Source) -ge 21) { return $true }
    $roots = @(
        "C:\Program Files\Eclipse Adoptium",
        "C:\Program Files\Java",
        "C:\Program Files\Microsoft",
        "C:\Program Files\Zulu",
        "C:\Program Files\Amazon Corretto",
        (Join-Path $env:LOCALAPPDATA "Programs")
    )
    $bestExe = $null; $bestVer = 0
    foreach ($root in $roots) {
        if (-not (Test-Path $root)) { continue }
        Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            $exe = Join-Path $_.FullName "bin\java.exe"
            if (Test-Path $exe) {
                $v = Get-JavaMajor $exe
                if ($v -ge 21 -and $v -gt $bestVer) { $bestVer = $v; $bestExe = $exe }
            }
        }
    }
    if ($bestExe) {
        $binDir = Split-Path -Parent $bestExe
        $homeDir = Split-Path -Parent $binDir
        $env:JAVA_HOME = $homeDir
        $env:Path = "$binDir;$env:Path"
        Write-Ok "Menggunakan Java $bestVer ($homeDir)"
        return $true
    }
    return $false
}

function Test-TcpPort([string]$HostName, [int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect($HostName, $Port, $null, $null)
        if (-not $iar.AsyncWaitHandle.WaitOne(500, $false)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch { return $false } finally { $client.Close() }
}

# Secara default menyalakan Firebase Emulator untuk mode web agar langsung konek ke database
$wantEmulator = (-not $NoEmulator) -and (-not $Eval) -and (-not $CaseStudy)
if ($Emulator) { $wantEmulator = $true }

$emuProc = $null
try {
    if ($wantEmulator) {
        $hasJava21 = Ensure-Java21
        if (-not (Get-Command firebase -ErrorAction SilentlyContinue) -or -not $hasJava21) {
            Write-Info "Dependensi Firebase Emulator belum lengkap. Menjalankan setup.ps1..."
            & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\setup.ps1" -EmulatorDeps
            $null = Ensure-Java21
        }
        $env:FIRESTORE_EMULATOR_HOST     = "127.0.0.1:8088"
        $env:FIREBASE_AUTH_EMULATOR_HOST = "127.0.0.1:9098"
        $env:FIREBASE_PROJECT_ID         = "demo-karir-ai"
        $env:FIREBASE_API_KEY            = "demo-karir-ai-key"

        if ((Test-TcpPort "127.0.0.1" 8088) -and (Test-TcpPort "127.0.0.1" 9098)) {
            Write-Ok "Firebase Emulator Suite sudah aktif (Firestore :8088, Auth :9098, UI :4040)"
        } else {
            Write-Info "Menyalakan Firebase Emulator Suite (Auth :9098, Firestore :8088, UI :4040)..."
            $emuProc = Start-Process -FilePath "cmd.exe" `
                -ArgumentList "/c firebase emulators:start --project demo-karir-ai --only auth,firestore > .firebase-emulator.log 2>&1" `
                -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru
            $ready = $false
            for ($i = 0; $i -lt 90; $i++) {
                if ($emuProc.HasExited) {
                    if (Test-Path ".firebase-emulator.log") { Get-Content ".firebase-emulator.log" -Tail 30 }
                    Stop-Fail "Firebase Emulator berhenti sebelum siap."
                }
                if ((Test-TcpPort "127.0.0.1" 8088) -and (Test-TcpPort "127.0.0.1" 9098)) {
                    $ready = $true
                    break
                }
                Start-Sleep -Seconds 1
            }
            if (-not $ready) {
                if (Test-Path ".firebase-emulator.log") { Get-Content ".firebase-emulator.log" -Tail 30 }
                Stop-Fail "Waktu tunggu Firebase Emulator habis."
            }
            Write-Ok "Cloud Firestore Emulator aktif di http://127.0.0.1:8088 (UI: http://127.0.0.1:4040)"
        }
    }

    $appArgs = @()
    if ($Reset)     { $appArgs += "--reset" }
    if ($Eval)      { $appArgs += "--eval" }
    if ($CaseStudy) { $appArgs += "--case-study" }

    $prebuiltExe = Join-Path $PSScriptRoot "karir-ai.exe"
    $shouldOpenBrowser = (-not $NoBrowser) -and (-not $Eval) -and (-not $CaseStudy)

    if ($shouldOpenBrowser) {
        Start-Job -ScriptBlock {
            for ($i = 0; $i -lt 30; $i++) {
                Start-Sleep -Milliseconds 500
                try {
                    $c = New-Object System.Net.Sockets.TcpClient("127.0.0.1", 3000)
                    $c.Close()
                    Start-Process "http://127.0.0.1:3000"
                    break
                } catch {}
            }
        } | Out-Null
    }

    if (Test-Path $prebuiltExe) {
        if ($Reset -and -not $Eval -and -not $CaseStudy) {
            & $prebuiltExe --reset
            & $prebuiltExe
            exit $LASTEXITCODE
        }
        & $prebuiltExe @appArgs
        exit $LASTEXITCODE
    }

    if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
        Stop-Fail "Rust/Cargo belum terpasang dan karir-ai.exe tidak ditemukan."
    }

    if ($Release) {
        cargo run --release -- @appArgs
    } else {
        cargo run -- @appArgs
    }
} finally {
    if ($null -ne $emuProc -and -not $emuProc.HasExited) {
        Write-Host ""
        Write-Info "Menghentikan Firebase Emulator Suite..."
        & cmd.exe /c "taskkill /PID $($emuProc.Id) /T /F >nul 2>&1"
    }
}
