@echo off
title KarirAI - Audit Matematis Slide Dosen & Evaluasi Ablasi AI
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Audit -NoBrowser
echo.
pause
