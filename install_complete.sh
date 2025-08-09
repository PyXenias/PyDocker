#!/bin/bash

# PyDocker Complete Installation Script for Linux/macOS
# Automatic setup with dependency management

echo "=========================================="
echo "PyDocker - Professional Docker Management"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root (not recommended for Docker)
if [ "$EUID" -eq 0 ]; then
    print_warning "Running as root is not recommended for Docker operations"
    print_warning "Consider running this script as a regular user"
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Detect OS
print_status "Detecting operating system..."
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
    print_success "Detected Linux"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
    print_success "Detected macOS"
else
    print_error "Unsupported operating system: $OSTYPE"
    exit 1
fi

# Check Python version
print_status "Checking Python installation..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
    
    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
        print_success "Python $PYTHON_VERSION detected"
        PYTHON_CMD="python3"
    else
        print_error "Python 3.8+ required, found $PYTHON_VERSION"
        exit 1
    fi
elif command -v python &> /dev/null; then
    PYTHON_VERSION=$(python --version 2>&1 | awk '{print $2}')
    if [[ $PYTHON_VERSION == 3.* ]]; then
        print_success "Python $PYTHON_VERSION detected"
        PYTHON_CMD="python"
    else
        print_error "Python 3.8+ required"
        exit 1
    fi
else
    print_error "Python not found. Please install Python 3.8+"
    exit 1
fi

# Check pip
print_status "Checking pip installation..."
if command -v pip3 &> /dev/null; then
    PIP_CMD="pip3"
    print_success "pip3 found"
elif command -v pip &> /dev/null; then
    PIP_CMD="pip"
    print_success "pip found"
else
    print_error "pip not found. Installing pip..."
    if [ "$OS" == "linux" ]; then
        if command -v apt-get &> /dev/null; then
            sudo apt-get update && sudo apt-get install -y python3-pip
        elif command -v yum &> /dev/null; then
            sudo yum install -y python3-pip
        elif command -v dnf &> /dev/null; then
            sudo dnf install -y python3-pip
        else
            print_error "Cannot install pip automatically. Please install manually."
            exit 1
        fi
    elif [ "$OS" == "macos" ]; then
        if command -v brew &> /dev/null; then
            brew install python
        else
            print_error "Homebrew not found. Please install pip manually."
            exit 1
        fi
    fi
    PIP_CMD="pip3"
fi

# Check Docker
print_status "Checking Docker installation..."
if command -v docker &> /dev/null; then
    if docker --version &> /dev/null; then
        DOCKER_VERSION=$(docker --version | awk '{print $3}' | sed 's/,//')
        print_success "Docker $DOCKER_VERSION detected"
        
        # Check if Docker daemon is running
        if docker ps &> /dev/null; then
            print_success "Docker daemon is running"
        else
            print_warning "Docker daemon is not running"
            print_status "Starting Docker service..."
            if [ "$OS" == "linux" ]; then
                sudo systemctl start docker
                sudo systemctl enable docker
            elif [ "$OS" == "macos" ]; then
                open -a Docker
                print_warning "Please start Docker Desktop manually"
            fi
        fi
        
        # Check Docker permissions
        if docker ps &> /dev/null; then
            print_success "Docker permissions OK"
        else
            print_warning "Docker permission issues detected"
            if [ "$OS" == "linux" ]; then
                print_status "Adding user to docker group..."
                sudo usermod -aG docker $USER
                print_warning "Please log out and back in for group changes to take effect"
                print_warning "Or run: newgrp docker"
            fi
        fi
    else
        print_error "Docker is installed but not working properly"
        exit 1
    fi
else
    print_error "Docker not found. Please install Docker first."
    print_status "Installation guides:"
    print_status "Linux: https://docs.docker.com/engine/install/"
    print_status "macOS: https://docs.docker.com/desktop/install/mac/"
    exit 1
fi

# Check Git
print_status "Checking Git installation..."
if command -v git &> /dev/null; then
    GIT_VERSION=$(git --version | awk '{print $3}')
    print_success "Git $GIT_VERSION detected"
else
    print_warning "Git not found. Installing Git..."
    if [ "$OS" == "linux" ]; then
        if command -v apt-get &> /dev/null; then
            sudo apt-get update && sudo apt-get install -y git
        elif command -v yum &> /dev/null; then
            sudo yum install -y git
        elif command -v dnf &> /dev/null; then
            sudo dnf install -y git
        fi
    elif [ "$OS" == "macos" ]; then
        if command -v brew &> /dev/null; then
            brew install git
        else
            xcode-select --install
        fi
    fi
fi

# Create virtual environment
print_status "Creating Python virtual environment..."
if [ -d "venv" ]; then
    print_warning "Virtual environment already exists, removing..."
    rm -rf venv
fi

$PYTHON_CMD -m venv venv
if [ $? -eq 0 ]; then
    print_success "Virtual environment created"
else
    print_error "Failed to create virtual environment"
    exit 1
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
print_status "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    if [ $? -eq 0 ]; then
        print_success "Dependencies installed successfully"
    else
        print_error "Failed to install dependencies"
        exit 1
    fi
else
    print_error "requirements.txt not found"
    exit 1
fi

# Create startup script
print_status "Creating startup script..."
cat > start_pydocker.sh << 'EOF'
#!/bin/bash

# PyDocker Startup Script
cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# Check if Docker is running
if ! docker ps &> /dev/null; then
    echo "Docker is not running. Please start Docker first."
    exit 1
fi

# Start PyDocker
echo "Starting PyDocker..."
echo "Open your browser to: http://localhost:5000"
echo "Default login: admin / admin123"
echo ""
echo "Press Ctrl+C to stop"

python app_simple.py
EOF

chmod +x start_pydocker.sh
print_success "Startup script created: start_pydocker.sh"

# Create service file for systemd (Linux only)
if [ "$OS" == "linux" ] && command -v systemctl &> /dev/null; then
    print_status "Creating systemd service..."
    
    cat > pydocker.service << EOF
[Unit]
Description=PyDocker - Docker Management Interface
After=docker.service
Requires=docker.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
Environment=PATH=$(pwd)/venv/bin
ExecStart=$(pwd)/venv/bin/python $(pwd)/app_simple.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    print_success "Systemd service file created: pydocker.service"
    print_status "To install as service, run:"
    print_status "  sudo cp pydocker.service /etc/systemd/system/"
    print_status "  sudo systemctl enable pydocker"
    print_status "  sudo systemctl start pydocker"
fi

# Test installation
print_status "Testing installation..."
if $PYTHON_CMD -c "import flask, docker; print('Dependencies OK')" &> /dev/null; then
    print_success "Installation test passed"
else
    print_error "Installation test failed"
    exit 1
fi

# Final instructions
echo ""
echo "=========================================="
print_success "PyDocker installation completed!"
echo "=========================================="
echo ""
print_status "To start PyDocker:"
print_status "  ./start_pydocker.sh"
echo ""
print_status "Or manually:"
print_status "  source venv/bin/activate"
print_status "  python app_simple.py"
echo ""
print_status "Then open: http://localhost:5000"
print_status "Default login: admin / admin123"
echo ""
print_warning "Change the default password after first login!"
echo ""

# Auto-start option
read -p "Start PyDocker now? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Starting PyDocker..."
    ./start_pydocker.sh
fi
