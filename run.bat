@echo off
chcp 65001 >nul
title Faizi
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo [!] Faizi nahi chala. Python 3.11+ install hai? Baqi sab GUI ke Setup screen se ho jayega.
    pause
)
