# PyDocker Complete Installation Script for Windows
# Professional Docker Management Interface
# PowerShell 5.1+ Compatible

param(
    [switch]$SkipDocker,
    [switch]$SkipPython,
    [switch]$AutoStart,
    [string]$Port = "5000"
)

# Colors for console output
function Write-ColorOutput {
    param(
        [string]$Message,
        [string]$Type = "Info"
    )
    
    switch ($Type) {
        "Success" { Write-Host "[SUCCESS] $Message" -ForegroundColor Green }
        "Warning" { Write-Host "[WARNING] $Message" -ForegroundColor Yellow }
        "Error"   { Write-Host "[ERROR] $Message" -ForegroundColor Red }
        "Info"    { Write-Host "[INFO] $Message" -ForegroundColor Cyan }
        default   { Write-Host $Message }
    }
}

# Header
Clear-Host
Write-Host "==========================================" -ForegroundColor Blue
Write-Host "PyDocker - Professional Docker Management" -ForegroundColor Blue
Write-Host "==========================================" -ForegroundColor Blue
Write-Host ""

# Check PowerShell version
Write-ColorOutput "Checking PowerShell version..." "Info"
$PSVersion = $PSVersionTable.PSVersion
if ($PSVersion.Major -ge 5) {
    Write-ColorOutput "PowerShell $($PSVersion.ToString()) detected" "Success"
} else {
    Write-ColorOutput "PowerShell 5.0+ required, found $($PSVersion.ToString())" "Error"
    exit 1
}

# Check if running as Administrator
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
$isAdmin = $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-ColorOutput "This script requires Administrator privileges for some operations" "Warning"
    Write-ColorOutput "Some features may not work without admin rights" "Warning"
    
    $response = Read-Host "Continue anyway? (y/N)"
    if ($response -notmatch '^[Yy]$') {
        exit 1
    }
}

# Check Python installation
if (-not $SkipPython) {
    Write-ColorOutput "Checking Python installation..." "Info"
    
    $pythonCmd = $null
    $pythonVersion = $null
    
    # Try python3 first, then python
    try {
        $pythonVersion = & python3 --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            $pythonCmd = "python3"
        }
    } catch {}
    
    if (-not $pythonCmd) {
        try {
            $pythonVersion = & python --version 2>&1
            if ($LASTEXITCODE -eq 0) {
                $pythonCmd = "python"
            }
        } catch {}
    }
    
    if ($pythonCmd) {
        $versionString = $pythonVersion -replace "Python ", ""
        $version = [Version]$versionString
        
        if ($version.Major -eq 3 -and $version.Minor -ge 8) {
            Write-ColorOutput "Python $versionString detected" "Success"
        } else {
            Write-ColorOutput "Python 3.8+ required, found $versionString" "Error"
            Write-ColorOutput "Download from: https://www.python.org/downloads/" "Info"
            exit 1
        }
    } else {
        Write-ColorOutput "Python not found. Installing from Microsoft Store..." "Warning"
        try {
            Start-Process "ms-windows-store://detail/9PJPW5LDXLZ5"
            Write-ColorOutput "Python installer opened. Please install and run this script again." "Info"
            exit 1
        } catch {
            Write-ColorOutput "Cannot open Microsoft Store. Please install Python manually." "Error"
            Write-ColorOutput "Download from: https://www.python.org/downloads/" "Info"
            exit 1
        }
    }
}

# Check pip
Write-ColorOutput "Checking pip installation..." "Info"
$pipCmd = $null

try {
    $pipVersion = & pip3 --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        $pipCmd = "pip3"
    }
} catch {}

if (-not $pipCmd) {
    try {
        $pipVersion = & pip --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            $pipCmd = "pip"
        }
    } catch {}
}

if ($pipCmd) {
    Write-ColorOutput "pip found" "Success"
} else {
    Write-ColorOutput "pip not found. Installing..." "Warning"
    try {
        & $pythonCmd -m ensurepip --upgrade
        $pipCmd = "pip"
    } catch {
        Write-ColorOutput "Failed to install pip" "Error"
        exit 1
    }
}

# Check Docker installation
if (-not $SkipDocker) {
    Write-ColorOutput "Checking Docker installation..." "Info"
    
    try {
        $dockerVersion = & docker --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            $versionString = ($dockerVersion -split " ")[2] -replace ",", ""
            Write-ColorOutput "Docker $versionString detected" "Success"
            
            # Check if Docker daemon is running
            try {
                & docker ps | Out-Null
                if ($LASTEXITCODE -eq 0) {
                    Write-ColorOutput "Docker daemon is running" "Success"
                } else {
                    Write-ColorOutput "Docker daemon is not running" "Warning"
                    Write-ColorOutput "Please start Docker Desktop" "Info"
                    
                    # Try to start Docker Desktop
                    $dockerPath = Get-Command "Docker Desktop" -ErrorAction SilentlyContinue
                    if ($dockerPath) {
                        Write-ColorOutput "Starting Docker Desktop..." "Info"
                        Start-Process "Docker Desktop"
                        Start-Sleep 5
                    }
                }
            } catch {
                Write-ColorOutput "Cannot connect to Docker daemon" "Error"
                Write-ColorOutput "Please ensure Docker Desktop is running" "Info"
            }
        } else {
            throw "Docker command failed"
        }
    } catch {
        Write-ColorOutput "Docker not found" "Error"
        Write-ColorOutput "Please install Docker Desktop:" "Info"
        Write-ColorOutput "https://docs.docker.com/desktop/install/windows/" "Info"
        
        $response = Read-Host "Open Docker Desktop download page? (y/N)"
        if ($response -match '^[Yy]$') {
            Start-Process "https://docs.docker.com/desktop/install/windows/"
        }
        exit 1
    }
}

# Check Git (optional)
Write-ColorOutput "Checking Git installation..." "Info"
try {
    $gitVersion = & git --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-ColorOutput "Git found" "Success"
    }
} catch {
    Write-ColorOutput "Git not found (optional)" "Warning"
    Write-ColorOutput "Download from: https://git-scm.com/download/win" "Info"
}

# Create virtual environment
Write-ColorOutput "Creating Python virtual environment..." "Info"

if (Test-Path "venv") {
    Write-ColorOutput "Removing existing virtual environment..." "Warning"
    Remove-Item -Recurse -Force "venv"
}

try {
    & $pythonCmd -m venv venv
    if ($LASTEXITCODE -eq 0) {
        Write-ColorOutput "Virtual environment created" "Success"
    } else {
        throw "Failed to create virtual environment"
    }
} catch {
    Write-ColorOutput "Failed to create virtual environment" "Error"
    exit 1
}

# Activate virtual environment
Write-ColorOutput "Activating virtual environment..." "Info"
& ".\venv\Scripts\Activate.ps1"

# Upgrade pip
Write-ColorOutput "Upgrading pip..." "Info"
& python -m pip install --upgrade pip

# Install dependencies
Write-ColorOutput "Installing Python dependencies..." "Info"

if (Test-Path "requirements.txt") {
    try {
        & pip install -r requirements.txt
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "Dependencies installed successfully" "Success"
        } else {
            throw "Failed to install dependencies"
        }
    } catch {
        Write-ColorOutput "Failed to install dependencies" "Error"
        exit 1
    }
} else {
    Write-ColorOutput "requirements.txt not found" "Error"
    exit 1
}

# Create Windows startup script
Write-ColorOutput "Creating startup script..." "Info"

$startupScript = @'
@echo off
cd /d "%~dp0"

echo Starting PyDocker...
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if Docker is running
docker ps >nul 2>&1
if errorlevel 1 (
    echo Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)

echo PyDocker starting...
echo Open your browser to: http://localhost:5000
echo Default login: admin / admin123
echo.
echo Press Ctrl+C to stop
echo.

python app_simple.py
pause
'@

$startupScript | Out-File -FilePath "start_pydocker.bat" -Encoding ASCII
Write-ColorOutput "Startup script created: start_pydocker.bat" "Success"

# Create PowerShell startup script
$psStartupScript = @"
# PyDocker PowerShell Startup Script
Set-Location `$PSScriptRoot

Write-Host "Starting PyDocker..." -ForegroundColor Green

# Activate virtual environment
& ".\venv\Scripts\Activate.ps1"

# Check if Docker is running
try {
    & docker ps | Out-Null
    if (`$LASTEXITCODE -ne 0) {
        throw "Docker not running"
    }
} catch {
    Write-Host "Docker is not running. Please start Docker Desktop first." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "PyDocker starting..." -ForegroundColor Green
Write-Host "Open your browser to: http://localhost:$Port" -ForegroundColor Yellow
Write-Host "Default login: admin / admin123" -ForegroundColor Yellow
Write-Host ""
Write-Host "Press Ctrl+C to stop" -ForegroundColor Cyan
Write-Host ""

& python app_simple.py
"@

$psStartupScript | Out-File -FilePath "start_pydocker.ps1" -Encoding UTF8
Write-ColorOutput "PowerShell startup script created: start_pydocker.ps1" "Success"

# Create Windows Service installer (requires admin)
if ($isAdmin) {
    Write-ColorOutput "Creating Windows Service installer..." "Info"
    
    $serviceScript = @"
# PyDocker Service Installer/Manager
# Run as Administrator

param(
    [string]`$Action = "install"
)

`$serviceName = "PyDocker"
`$serviceDisplayName = "PyDocker - Docker Management Interface"
`$workingDir = Get-Location
`$pythonExe = Join-Path `$workingDir "venv\Scripts\python.exe"
`$scriptPath = Join-Path `$workingDir "app_simple.py"

switch (`$Action.ToLower()) {
    "install" {
        Write-Host "Installing PyDocker as Windows Service..." -ForegroundColor Green
        
        `$serviceExists = Get-Service -Name `$serviceName -ErrorAction SilentlyContinue
        if (`$serviceExists) {
            Write-Host "Service already exists. Removing..." -ForegroundColor Yellow
            Stop-Service -Name `$serviceName -Force
            & sc.exe delete `$serviceName
            Start-Sleep 2
        }
        
        `$cmd = "`"`$pythonExe`" `"`$scriptPath`""
        & sc.exe create `$serviceName binPath= `$cmd DisplayName= `$serviceDisplayName start= auto
        & sc.exe description `$serviceName "Professional Docker Management Interface"
        
        Write-Host "Service installed successfully" -ForegroundColor Green
        Write-Host "Starting service..." -ForegroundColor Green
        Start-Service -Name `$serviceName
    }
    
    "uninstall" {
        Write-Host "Uninstalling PyDocker service..." -ForegroundColor Yellow
        Stop-Service -Name `$serviceName -Force
        & sc.exe delete `$serviceName
        Write-Host "Service uninstalled" -ForegroundColor Green
    }
    
    "start" {
        Start-Service -Name `$serviceName
        Write-Host "Service started" -ForegroundColor Green
    }
    
    "stop" {
        Stop-Service -Name `$serviceName
        Write-Host "Service stopped" -ForegroundColor Yellow
    }
    
    "status" {
        Get-Service -Name `$serviceName
    }
}
"@

    $serviceScript | Out-File -FilePath "service_manager.ps1" -Encoding UTF8
    Write-ColorOutput "Service manager created: service_manager.ps1" "Success"
}

# Test installation
Write-ColorOutput "Testing installation..." "Info"

try {
    & python -c "import flask, docker; print('Dependencies OK')"
    if ($LASTEXITCODE -eq 0) {
        Write-ColorOutput "Installation test passed" "Success"
    } else {
        throw "Import test failed"
    }
} catch {
    Write-ColorOutput "Installation test failed" "Error"
    exit 1
}

# Create desktop shortcut (optional)
$response = Read-Host "Create desktop shortcut? (y/N)"
if ($response -match '^[Yy]$') {
    try {
        $WshShell = New-Object -comObject WScript.Shell
        $Shortcut = $WshShell.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\PyDocker.lnk")
        $Shortcut.TargetPath = Join-Path $PWD "start_pydocker.bat"
        $Shortcut.WorkingDirectory = $PWD
        $Shortcut.Description = "PyDocker - Docker Management Interface"
        $Shortcut.Save()
        Write-ColorOutput "Desktop shortcut created" "Success"
    } catch {
        Write-ColorOutput "Failed to create desktop shortcut" "Warning"
    }
}

# Final instructions
Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-ColorOutput "PyDocker installation completed!" "Success"
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""

Write-ColorOutput "To start PyDocker:" "Info"
Write-ColorOutput "  Double-click: start_pydocker.bat" "Info"
Write-ColorOutput "  Or PowerShell: .\start_pydocker.ps1" "Info"
Write-Host ""

Write-ColorOutput "Then open: http://localhost:$Port" "Info"
Write-ColorOutput "Default login: admin / admin123" "Info"
Write-Host ""

Write-ColorOutput "IMPORTANT: Change the default password after first login!" "Warning"
Write-Host ""

if ($isAdmin) {
    Write-ColorOutput "Service Management:" "Info"
    Write-ColorOutput "  Install service: .\service_manager.ps1 -Action install" "Info"
    Write-ColorOutput "  Start service: .\service_manager.ps1 -Action start" "Info"
    Write-ColorOutput "  Stop service: .\service_manager.ps1 -Action stop" "Info"
    Write-Host ""
}

# Auto-start option
if ($AutoStart) {
    Write-ColorOutput "Starting PyDocker..." "Info"
    & ".\start_pydocker.bat"
} else {
    $response = Read-Host "Start PyDocker now? (y/N)"
    if ($response -match '^[Yy]$') {
        Write-ColorOutput "Starting PyDocker..." "Info"
        & ".\start_pydocker.bat"
    }
}

Write-ColorOutput "Installation completed successfully!" "Success"
