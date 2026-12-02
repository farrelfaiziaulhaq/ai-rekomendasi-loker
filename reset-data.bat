@echo off
title KarirAI - Reset Data Awal + Firebase Emulator
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Reset
if errorlevel 1 (
    echo.
    pause
)
