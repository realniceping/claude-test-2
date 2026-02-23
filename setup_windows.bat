@echo off
REM File Manager Pro - Windows Setup Script
REM This script sets up the application on Windows 10

echo.
echo ========================================
echo File Manager Pro - Installation
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://www.python.org
    pause
    exit /b 1
)

echo Python found. Proceeding with installation...
echo.

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo Error: Failed to create virtual environment
    pause
    exit /b 1
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo Error: Failed to activate virtual environment
    pause
    exit /b 1
)

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip setuptools wheel

REM Install requirements
echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)

REM Setup configuration
echo.
echo Setting up configuration...
if not exist .env (
    copy .env.example .env
    echo Configuration file created: .env
    echo Please edit .env and add your ANTHROPIC_API_KEY
)

REM Create desktop shortcut
echo.
echo Creating desktop shortcut...
set SCRIPT_PATH=%cd%
set PYTHON_PATH=%SCRIPT_PATH%\venv\Scripts\python.exe

REM Create a batch file for easy launching
(
    echo @echo off
    echo cd /d "%SCRIPT_PATH%"
    echo call venv\Scripts\activate.bat
    echo python main.py
) > "%SCRIPT_PATH%\run.bat"

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo To run the application:
echo   Option 1: Double-click run.bat
echo   Option 2: From command prompt:
echo     - cd /d "%SCRIPT_PATH%"
echo     - call venv\Scripts\activate.bat
echo     - python main.py
echo.
echo Important: Make sure to edit .env file and add your Anthropic API key!
echo Get your API key from: https://console.anthropic.com
echo.
pause
