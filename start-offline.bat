@echo off
title KarirAI - Mode Cepat Offline (Dual-Engine Mirror Lokal)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -NoEmulator %*
if errorlevel 1 (
    echo.
    pause
)
