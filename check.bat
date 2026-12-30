@echo off
chcp 65001 >nul
title Faizi Offline Check
cd /d "%~dp0"
echo Faizi ke offline tools check ho rahe hain...
echo.
python --version >nul 2>&1 && echo [OK] Python hai || echo [X] Python NAHI hai - python.org se install karo
python -c "import requests" >nul 2>&1 && echo [OK] requests hai || echo [X] requests nahi - setup.bat chalao
python -c "import pyttsx3" >nul 2>&1 && echo [OK] pyttsx3 (bolne wali awaz) hai || echo [X] pyttsx3 nahi - setup.bat chalao
python -c "import PIL" >nul 2>&1 && echo [OK] Pillow (screenshot) hai || echo [X] Pillow nahi - setup.bat chalao
python -c "import pyautogui" >nul 2>&1 && echo [OK] pyautogui (typing/keys) hai || echo [X] pyautogui nahi - setup.bat chalao
python -c "import speech_recognition" >nul 2>&1 && echo [OK] SpeechRecognition (mic) hai || echo [!] Mic package nahi - Faizi likh kar chalega
python -c "import faster_whisper" >nul 2>&1 && echo [OK] faster-whisper (offline sunna) hai || echo [!] faster-whisper nahi - setup.bat chalao
ollama --version >nul 2>&1 && echo [OK] Ollama (offline dimagh) hai || echo [X] Ollama NAHI hai - ollama.com/download se install karo
echo.
echo Ollama mein download hue models:
ollama list
echo.
if exist config.txt (echo [OK] config.txt hai) else (echo [X] config.txt nahi - setup.bat chalao)
echo.
echo Agar kuch [X] aaye to upar wali line parho, wahi fix hai.
pause
