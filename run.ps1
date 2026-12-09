#Requires -Version 5.1
<#
.SYNOPSIS
  Peluncur 1-klik KarirAI v1.5.0 (Rust + Dual-Engine Google Firebase & Mirror Lokal Atomik).
  Menyalakan Firebase Auth (:9098), Cloud Firestore (:8088), & Emulator UI (:4040) bila tersedia,
  atau otomatis beralih mulus ke Dual-Engine Mirror Lokal tanpa gagal bila Java/Firebase CLI absen.
.EXAMPLE
  .\run.ps1                  # Jalan penuh E2E (Dual-Engine Firebase / Auto-Failover + Web :3000)
  .\run.ps1 -Preset bima     # Buka langsung skenario kontras Bima + Hitungan AI
  .\run.ps1 -Preset lab      # Buka langsung tab Evaluasi AI, Slide Dosen & Alur E2E
  .\run.ps1 -Reset           # Reset data ke kondisi awal lalu jalankan server
  .\run.ps1 -Audit           # Cetak studi kasus slide PDF dosen + evaluasi ablasi di terminal
  .\run.ps1 -NoEmulator      # Mode instan <1 detik tanpa menyalakan emulator Java
#>
param(
    [switch]$Emulator,
    [switch]$NoEmulator,
    [switch]$Reset,
    [switch]$Eval,
    [switch]$CaseStudy,
    [switch]$Audit,
    [switch]$Release,
    [switch]$NoBrowser,
    [string]$Preset = ""
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$cargo  = Join-Path $env:USERPROFILE ".cargo\bin"
$npmBin = Join-Path $env:APPDATA "npm"
$env:Path = "$cargo;$npmBin;$env:Path"
if (-not $env:JAVA_TOOL_OPTIONS) {
    $env:JAVA_TOOL_OPTIONS = "-Xms16m -Xmx160m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:CICompilerCount=1 -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m -XX:MaxMetaspaceSize=96m -Xss512k"
}

function Write-Ok($msg)   { Write-Host "[OK]   $msg" -ForegroundColor Green }
function Write-Info($msg) { Write-Host "[INFO] $msg" -ForegroundColor Yellow }
function Stop-Fail($msg)  { Write-Host "[X]    $msg" -ForegroundColor Red; exit 1 }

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
        if (-not $iar.AsyncWaitHandle.WaitOne(450, $false)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch { return $false } finally { $client.Close() }
}

$isCliAudit = $Eval -or $CaseStudy -or $Audit
$wantEmulator = (-not $NoEmulator) -and (-not $isCliAudit)
if ($Emulator) { $wantEmulator = $true }

$emuProc = $null
try {
    if ($wantEmulator) {
        if ((Test-TcpPort "127.0.0.1" 8088) -and (Test-TcpPort "127.0.0.1" 9098)) {
            $env:FIRESTORE_EMULATOR_HOST     = "127.0.0.1:8088"
            $env:FIREBASE_AUTH_EMULATOR_HOST = "127.0.0.1:9098"
            $env:FIREBASE_PROJECT_ID         = "demo-karir-ai"
            $env:FIREBASE_API_KEY            = "demo-karir-ai-key"
            Write-Ok "Firebase Emulator Suite sudah aktif (Firestore :8088, Auth :9098, UI :4040)"
        } else {
            $hasJava21 = Ensure-Java21
            $hasFirebase = $null -ne (Get-Command firebase -ErrorAction SilentlyContinue)
            if ($hasJava21 -and $hasFirebase) {
                Write-Info "Menyalakan Firebase Emulator Suite (Auth :9098, Firestore :8088, UI :4040)..."
                $emuProc = Start-Process -FilePath "cmd.exe" `
                    -ArgumentList "/c firebase emulators:start --project demo-karir-ai > .firebase-emulator.log 2>&1" `
                    -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru
                $ready = $false
                for ($i = 0; $i -lt 45; $i++) {
                    if ($emuProc.HasExited) { break }
                    if ((Test-TcpPort "127.0.0.1" 8088) -and (Test-TcpPort "127.0.0.1" 9098)) {
                        $ready = $true
                        break
                    }
                    Start-Sleep -Seconds 1
                }
                if ($ready) {
                    $env:FIRESTORE_EMULATOR_HOST     = "127.0.0.1:8088"
                    $env:FIREBASE_AUTH_EMULATOR_HOST = "127.0.0.1:9098"
                    $env:FIREBASE_PROJECT_ID         = "demo-karir-ai"
                    $env:FIREBASE_API_KEY            = "demo-karir-ai-key"
                    Write-Ok "Cloud Firestore Emulator aktif di http://127.0.0.1:8088 (UI: http://127.0.0.1:4040)"
                } else {
                    Write-Info "Firebase Emulator tidak dapat dimulai saat ini -> Beralih otomatis ke Dual-Engine Mirror Lokal Atomik."
                    Remove-Item Env:\FIRESTORE_EMULATOR_HOST -ErrorAction SilentlyContinue
                    Remove-Item Env:\FIREBASE_AUTH_EMULATOR_HOST -ErrorAction SilentlyContinue
                }
            } else {
                Write-Info "Java 21 / Firebase CLI tidak ditemukan -> Beralih otomatis ke Dual-Engine Mirror Lokal Atomik (100% fitur AI aktif)."
                Remove-Item Env:\FIRESTORE_EMULATOR_HOST -ErrorAction SilentlyContinue
                Remove-Item Env:\FIREBASE_AUTH_EMULATOR_HOST -ErrorAction SilentlyContinue
            }
        }
    } else {
        Remove-Item Env:\FIRESTORE_EMULATOR_HOST -ErrorAction SilentlyContinue
        Remove-Item Env:\FIREBASE_AUTH_EMULATOR_HOST -ErrorAction SilentlyContinue
    }

    $appArgs = @()
    if ($Reset)     { $appArgs += "--reset" }
    if ($Audit)     { $appArgs += "--audit" }
    else {
        if ($Eval)      { $appArgs += "--eval" }
        if ($CaseStudy) { $appArgs += "--case-study" }
    }

    $portNum = 3000
    if ($env:PORT -and ($env:PORT -as [int])) { $portNum = [int]$env:PORT }
    $targetUrl = "http://127.0.0.1:$portNum"
    if ($Preset -ne "") {
        $targetUrl = "${targetUrl}/?preset=$([uri]::EscapeDataString($Preset))"
    }

    $shouldOpenBrowser = (-not $NoBrowser) -and (-not $isCliAudit)
    if ($shouldOpenBrowser) {
        Start-Job -ArgumentList $portNum, $targetUrl -ScriptBlock {
            param($p, $u)
            for ($i = 0; $i -lt 40; $i++) {
                Start-Sleep -Milliseconds 500
                try {
                    $c = New-Object System.Net.Sockets.TcpClient("127.0.0.1", $p)
                    $c.Close()
                    Start-Process $u
                    break
                } catch {}
            }
        } | Out-Null
    }

    $prebuiltExe = Join-Path $PSScriptRoot "karir-ai.exe"
    $releaseTargetExe = Join-Path $PSScriptRoot "target\release\karir-ai.exe"
    $hasCargoToml = Test-Path (Join-Path $PSScriptRoot "Cargo.toml")

    # Di dalam paket ZIP rilis (tanpa Cargo.toml), langsung gunakan karir-ai.exe
    if ((-not $hasCargoToml) -and (Test-Path $prebuiltExe)) {
        if ($Reset -and -not $isCliAudit) {
            & $prebuiltExe --reset
            & $prebuiltExe
            exit $LASTEXITCODE
        }
        & $prebuiltExe @appArgs
        exit $LASTEXITCODE
    }

    # Di repositori source: gunakan biner prebuilt bila lebih baru dari src/ & static/, atau bila cargo tidak terpasang
    $hasCargo = $null -ne (Get-Command cargo -ErrorAction SilentlyContinue)
    $candidateExe = $null
    if (Test-Path $releaseTargetExe) { $candidateExe = $releaseTargetExe }
    elseif (Test-Path $prebuiltExe)  { $candidateExe = $prebuiltExe }

    $useBinDirectly = $false
    if ($candidateExe) {
        if (-not $hasCargo) {
            $useBinDirectly = $true
        } else {
            $binTime = (Get-Item $candidateExe).LastWriteTimeUtc
            $latestSrc = Get-ChildItem -Path (Join-Path $PSScriptRoot "src"), (Join-Path $PSScriptRoot "static") -Recurse -File -ErrorAction SilentlyContinue |
                Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
            if (-not $latestSrc -or $binTime -ge $latestSrc.LastWriteTimeUtc) {
                $useBinDirectly = $true
            }
        }
    }

    if ($useBinDirectly -and $candidateExe) {
        if ($Reset -and -not $isCliAudit) {
            & $candidateExe --reset
            & $candidateExe
            exit $LASTEXITCODE
        }
        & $candidateExe @appArgs
        exit $LASTEXITCODE
    }

    if (-not $hasCargo) {
        Stop-Fail "Rust/Cargo belum terpasang dan karir-ai.exe tidak ditemukan."
    }

    if ($Release) {
        if ($Reset -and -not $isCliAudit) {
            cargo run --release -- --reset
            cargo run --release
        } else {
            cargo run --release -- @appArgs
        }
    } else {
        if ($Reset -and -not $isCliAudit) {
            cargo run -- --reset
            cargo run
        } else {
            cargo run -- @appArgs
        }
    }
} finally {
    if ($null -ne $emuProc -and -not $emuProc.HasExited) {
        Write-Host ""
        Write-Info "Menghentikan Firebase Emulator Suite..."
        & cmd.exe /c "taskkill /PID $($emuProc.Id) /T /F >nul 2>&1"
    }
}
