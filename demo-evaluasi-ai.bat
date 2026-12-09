@echo off
title KarirAI - Demo Evaluasi Ablasi AI, Slide Dosen & Alur E2E
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Preset lab %*
if errorlevel 1 (
    echo.
    pause
)
