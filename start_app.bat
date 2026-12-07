@echo off
cd /d "%~dp0"

echo Folder: "%CD%"

where python >nul 2>nul
if errorlevel 1 (
    echo Error: Python install nahi mila ya PATH mein nahi hai.
    pause
    exit /b 1
)

if not exist "venv\Scripts\python.exe" (
    echo Pehli baar setup ho raha hai... Local virtual environment ban raha hai.
    python -m venv venv
    if errorlevel 1 (
        echo Error: Virtual environment nahi ban paya.
        pause
        exit /b 1
    )
    echo Flask install ho raha hai - sirf pehli baar internet chahiye...
    "venv\Scripts\python.exe" -m pip install flask
    if errorlevel 1 (
        echo Error: Flask install nahi ho paya. Internet check karein.
        pause
        exit /b 1
    )
)

echo App start ho rahi hai...
"venv\Scripts\python.exe" app.py
echo.
echo App band ho gayi hai. Agar koi error aaya toh upar dikh raha hoga.
pause