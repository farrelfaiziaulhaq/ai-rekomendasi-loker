@echo off
title KarirAI - Evaluasi Ilmiah AI (Precision@K, NDCG@K, CSR)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Eval
echo.
pause
