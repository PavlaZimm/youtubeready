@echo off
REM Setup script for YouTube Transcription App (Windows)

echo ==========================================
echo   YouTube Transcription - Setup
echo ==========================================
echo.

REM Check Python
echo [1/4] Kontrola Python...
python --version
if %ERRORLEVEL% NEQ 0 (
    echo CHYBA: Python neni nainstalovan!
    echo Stahnete z: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Check ffmpeg
echo [2/4] Kontrola ffmpeg...
where ffmpeg >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo CHYBA: ffmpeg neni nainstalovan!
    echo.
    echo Stahnete z: https://ffmpeg.org/download.html
    echo Nebo pres winget: winget install ffmpeg
    echo.
    pause
    exit /b 1
)
echo       ffmpeg je nainstalovan

REM Create virtual environment
echo [3/4] Vytvarim virtualni prostredi...
if not exist "venv" (
    python -m venv venv
    echo       Virtualni prostredi vytvoreno
) else (
    echo       Virtualni prostredi jiz existuje
)

REM Activate and install dependencies
echo [4/4] Instaluji zavislosti...
call venv\Scripts\activate.bat
pip install --upgrade pip -q
pip install -r requirements.txt

echo.
echo ==========================================
echo   Setup dokoncen!
echo ==========================================
echo.
echo Pro spusteni aplikace:
echo.
echo   venv\Scripts\activate.bat
echo   python run.py
echo.
echo Pote otevrete: http://localhost:8000
echo.
pause
