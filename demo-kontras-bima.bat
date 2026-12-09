@echo off
title KarirAI - Demo Kontras Persona Bima + Hitungan AI White-Box
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Preset bima %*
if errorlevel 1 (
    echo.
    pause
)
