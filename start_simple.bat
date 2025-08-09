@echo off
REM PyDocker Quick Start - Windows Batch File
REM This is a simple launcher for PyDocker

echo ==========================================
echo PyDocker - Professional Docker Management
echo ==========================================
echo.

REM Check if virtual environment exists
if not exist "venv\Scripts\python.exe" (
    echo Virtual environment not found!
    echo Please run install_complete.ps1 first
    pause
    exit /b 1
)

REM Change to script directory
cd /d "%~dp0"

REM Activate virtual environment
echo Activating Python virtual environment...
call venv\Scripts\activate.bat

REM Check if Docker is running
echo Checking Docker status...
docker ps >nul 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Docker is not running!
    echo Please start Docker Desktop first.
    echo.
    pause
    exit /b 1
)

REM Start PyDocker
echo.
echo ========================================
echo Starting PyDocker...
echo ========================================
echo.
echo Open your browser to: http://localhost:5656
echo Available on network: http://[YOUR-IP]:5656
echo Default login: admin / admin123
echo.
echo Press Ctrl+C to stop PyDocker
echo ========================================
echo.

python app_simple.py

echo.
echo PyDocker stopped.
pause
