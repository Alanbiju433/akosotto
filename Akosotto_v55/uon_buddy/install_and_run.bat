@echo off
title UON Buddy - Setup & Launch
color 0A

echo.
echo  ==========================================
echo   UON BUDDY - Course-Based AI Chatbot
echo   CSY2088 Group Project  ^|  2025-26
echo   Team: Alan Biju, Jamshad Ali,
echo         Mohammed Zhaman, Hussaif
echo  ==========================================
echo.

REM Check Python is installed
python --version >/dev/null 2>&1
IF ERRORLEVEL 1 (
    echo  [ERROR] Python is not installed or not in PATH.
    echo.
    echo  Please install Python from: https://www.python.org/downloads/
    echo  Make sure to tick "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)

echo  [1/3] Python found.

REM Install dependencies
echo  [2/3] Installing dependencies (first run may take a minute)...
python -m pip install -r requirements.txt --quiet --disable-pip-version-check
IF ERRORLEVEL 1 (
    echo  [WARNING] Some packages may have failed. Trying with --user flag...
    python -m pip install -r requirements.txt --user --quiet
    IF ERRORLEVEL 1 (
        echo  [ERROR] Dependency installation failed.
        echo  Try running manually: pip install -r requirements.txt
        pause
        exit /b 1
    )
)
echo  [2/3] Dependencies ready.

REM Run the app
echo  [3/3] Starting UON Buddy...
echo.
echo  ==> Open your browser at: http://127.0.0.1:5000
echo  ==> Press CTRL+C in this window to stop the server.
echo.
python run.py

pause
