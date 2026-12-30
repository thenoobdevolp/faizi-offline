@echo off
chcp 65001 >nul
title Faizi Offline Setup
cd /d "%~dp0"

echo ============================================
echo   FAIZI OFFLINE SETUP - koi API key nahi
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [X] Python nahi mila.
    echo     https://www.python.org/downloads/ se Python 3.11 ya naya install karo.
    echo     Install karte waqt "Add python.exe to PATH" par tick lazmi lagana.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('python --version') do echo [OK] %%v mila.

echo.
echo [..] Zaroori packages install ho rahe hain...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [X] Packages install nahi hue. Internet check karke dobara chalao.
    pause
    exit /b 1
)
echo [OK] Core packages tayyar.

echo.
echo [..] Mic + offline sunne wale packages (faster-whisper) lag rahe hain...
python -m pip install -r requirements-voice.txt
if errorlevel 1 (
    echo [!] Voice packages nahi lage. Faizi likh kar chalega, mic baad mein.
) else (
    echo [OK] Mic bhi tayyar hai. Pehli dafa mic dabane par Whisper
    echo      model download hoga (base lagbhag 150 MB), phir offline.
)

if not exist config.txt (
    copy config.example.txt config.txt >nul
    echo [OK] config.txt bana di hai.
)

echo.
echo ============================================
echo   Ab local AI model (Ollama) check kar raha hun
echo ============================================
ollama --version >nul 2>&1
if errorlevel 1 (
    echo [X] Ollama install nahi hai. Ye Faizi ka offline dimagh hai.
    echo     1. Browser mein kholo: https://ollama.com/download
    echo     2. Windows wala OllamaSetup.exe download karke install karo
    echo     3. Phir ye setup.bat dobara chalao
    echo.
    echo     Tab tak basic commands chalengi, lekin sawalon ke
    echo     jawab ke liye Ollama lazmi hai.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('ollama --version') do echo [OK] %%v mila.

echo.
echo Apni RAM ke hisaab se model chuno:
echo   1 = 8 GB RAM   - llama3.2:3b  (2.0 GB, tez)
echo   2 = 16 GB RAM  - qwen3:4b     (2.5 GB, Roman Urdu behtar) [recommended]
echo   3 = 16 GB+GPU  - qwen3:8b     (5.2 GB, sab se samajhdar)
set /p CHOICE=Number likh kar Enter dabao (khaali = 2):
if "%CHOICE%"=="1" set MODEL=llama3.2:3b
if "%CHOICE%"=="3" set MODEL=qwen3:8b
if not defined MODEL set MODEL=qwen3:4b

echo.
echo [..] Model %MODEL% download ho raha hai. Pehli dafa time lagega,
echo      internet ki speed par hai. Band mat karna...
ollama pull %MODEL%
if errorlevel 1 (
    echo [X] Model download nahi hua. Internet check karke dobara chalao.
    pause
    exit /b 1
)
echo [OK] Model tayyar hai.

python -c "import re,pathlib; p=pathlib.Path('config.txt'); t=p.read_text(encoding='utf-8'); t=re.sub(r'^OLLAMA_MODEL=.*$', 'OLLAMA_MODEL=%MODEL%', t, flags=re.M); p.write_text(t, encoding='utf-8')"
echo [OK] config.txt mein model %MODEL% likh diya.

echo.
echo ============================================
echo   SETUP MUKAMMAL - ab internet band karke bhi chalega
echo ============================================
echo   run.bat par double click karo aur bolo ya likho:
echo     "Chrome kholo"  /  "screenshot lo"
echo     "Faizi, mujhe ek study plan banao aur note save karo"
echo.
pause
