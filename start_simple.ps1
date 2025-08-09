# PyDocker Quick Start - PowerShell Script
# Write-Host "Open your browser to: http://localhost:5656" -ForegroundColor Yellow
Write-Host "Network access: http://[YOUR-IP]:5656" -ForegroundColor Yellowimple launcher with proper error handling

Write-Host "==========================================" -ForegroundColor Blue
Write-Host "PyDocker - Professional Docker Management" -ForegroundColor Blue  
Write-Host "==========================================" -ForegroundColor Blue
Write-Host ""

# Set location to script directory
Set-Location $PSScriptRoot

# Check if virtual environment exists
if (-not (Test-Path "venv\Scripts\python.exe")) {
    Write-Host "[ERROR] Virtual environment not found!" -ForegroundColor Red
    Write-Host "Please run install_complete.ps1 first" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Activate virtual environment
Write-Host "Activating Python virtual environment..." -ForegroundColor Green
& ".\venv\Scripts\Activate.ps1"

# Check if Docker is running
Write-Host "Checking Docker status..." -ForegroundColor Green
try {
    & docker ps | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Docker command failed"
    }
    Write-Host "Docker is running" -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host "[ERROR] Docker is not running!" -ForegroundColor Red
    Write-Host "Please start Docker Desktop first." -ForegroundColor Yellow
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

# Start PyDocker
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Starting PyDocker..." -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Open your browser to: http://localhost:5656" -ForegroundColor Yellow
Write-Host "Available on network: http://[YOUR-IP]:5656" -ForegroundColor Yellow
Write-Host "Default login: admin / admin123" -ForegroundColor Yellow
Write-Host ""
Write-Host "Press Ctrl+C to stop PyDocker" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

try {
    & python app_simple.py
} catch {
    Write-Host ""
    Write-Host "[ERROR] Failed to start PyDocker" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}

Write-Host ""
Write-Host "PyDocker stopped." -ForegroundColor Yellow
Read-Host "Press Enter to exit"
