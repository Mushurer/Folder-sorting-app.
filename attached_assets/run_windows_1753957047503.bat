
@echo off
title KYC Document Manager - Desktop Application
echo ========================================
echo KYC Document Manager - Desktop Edition
echo ========================================
echo.
echo Checking Python installation...

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo Python found! Checking dependencies...

python -c "import flask" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing Flask...
    python -m pip install flask pandas openpyxl
)

python -c "import pandas" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing Pandas...
    python -m pip install pandas openpyxl
)

echo.
echo Starting KYC Document Manager...
echo The application will open in your browser automatically
echo.
echo To stop the application, close this window or press Ctrl+C
echo.

python app.py

echo.
echo Application stopped. Press any key to exit...
pause >nul
