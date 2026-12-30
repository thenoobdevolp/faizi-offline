@echo off
chcp 65001 >nul
title Faizi EXE Banao
cd /d "%~dp0"

echo ============================================
echo   FAIZI KI EXE BANAO (PyInstaller)
echo ============================================
echo   Note: EXE sirf Windows PC par banti hai.
echo   Ollama aur qwen3:4b model EXE ke andar NAHI
echo   jate - wo alag se install rehte hain, EXE
echo   un se localhost par baat karti hai.
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [X] Python nahi mila. python.org se install karo,
    echo     "Add python.exe to PATH" par tick lazmi lagana.
    pause
    exit /b 1
)

echo [..] Packages + PyInstaller install ho rahe hain...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-voice.txt pyinstaller
if errorlevel 1 (
    echo [X] Packages install nahi hue. Internet check karke dobara chalao.
    pause
    exit /b 1
)
echo [OK] Packages tayyar.

echo.
echo EXE kis tarah ki chahiye?
echo   1 = Folder wali  - dist\Faizi\Faizi.exe (recommended, tez khulti hai)
echo   2 = Ek hi file   - dist\Faizi.exe (slow khulti hai, antivirus tang kar sakta hai)
set /p CHOICE=Number likh kar Enter dabao (khaali = 1):

echo.
echo [..] EXE ban rahi hai, 2-5 minute lag sakte hain. Band mat karna...
if "%CHOICE%"=="2" (
    python -m PyInstaller --noconfirm --clean Faizi-onefile.spec
    set OUTDIR=dist
) else (
    python -m PyInstaller --noconfirm --clean Faizi.spec
    set OUTDIR=dist\Faizi
)
if errorlevel 1 (
    echo [X] EXE nahi bani. Upar wala error screenshot bhej do.
    pause
    exit /b 1
)

if not exist "%OUTDIR%\config.txt" copy config.example.txt "%OUTDIR%\config.txt" >nul
copy README.md "%OUTDIR%\README.md" >nul

echo.
echo ============================================
echo   EXE TAYYAR HAI
echo ============================================
echo   Jagah: %CD%\%OUTDIR%\Faizi.exe
echo   config.txt EXE ke saath wale folder mein hai,
echo   model wahi se badalta hai (default: qwen3:4b).
echo.
echo   Kisi aur ko dena ho to:
if "%CHOICE%"=="2" (
    echo     Faizi.exe + config.txt dono bhejo, aur use
    echo     Ollama install karke model download karna hoga.
) else (
    echo     poora dist\Faizi folder ZIP karke bhejo, aur use
    echo     Ollama install karke model download karna hoga.
)
echo.
echo   Windows "unknown publisher" warning de to
echo   "More info" phir "Run anyway" dabana hai.
echo   Ye normal hai kyunke EXE par digital signature nahi hai.
echo.
pause
explorer "%OUTDIR%"
