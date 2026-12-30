@echo off
chcp 65001 >nul
title Faizi
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo [!] Faizi nahi chala. Pehle setup.bat chalao, phir dobara try karo.
    pause
)
