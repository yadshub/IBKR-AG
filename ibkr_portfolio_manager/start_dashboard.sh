#!/bin/bash

# Enhanced IBKR Dashboard Startup Script
# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo
echo "====================================="
echo "  Enhanced IBKR Portfolio Dashboard"  
echo "====================================="
echo

# Function to print colored output
print_status() {
   echo -e "${GREEN}[OK]${NC} $1"
}

print_warning() {
   echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
   echo -e "${RED}[ERROR]${NC} $1"
}

print_info() {
   echo -e "${BLUE}[INFO]${NC} $1"
}

# Check Python installation
echo "[1/5] Checking Python installation..."
if ! command -v python3 &> /dev/null; then
   print_error "Python 3 is not installed"
   echo "Please install Python 3.7+ from https://python.org"
   exit 1
fi

# Check Python version
PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
REQUIRED_VERSION="3.7"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" = "$REQUIRED_VERSION" ]; then
   print_status "Python $PYTHON_VERSION is installed"
else
   print_error "Python $PYTHON_VERSION is too old. Python 3.7+ required."
   exit 1
fi

# Create and activate virtual environment
echo
echo "[2/5] Setting up virtual environment..."
if [ ! -d "venv" ]; then
   echo "Creating virtual environment..."
   python3 -m venv venv
fi

source venv/bin/activate
print_status "Virtual environment activated"

# Install/update requirements
echo
echo "[3/5] Installing dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt

if [ $? -ne 0 ]; then
   print_error "Failed to install requirements"
   exit 1
fi
print_status "Dependencies installed"

# Check configuration
echo
echo "[4/5] Checking configuration..."
if [ ! -f "config.py" ]; then
   if [ -f "config/config_template.py" ]; then
       echo "Creating config.py from template..."
       cp config/config_template.py config.py
       print_warning "Please edit config.py with your settings"
   else
       print_error "No configuration template found"
       exit 1
   fi
fi
print_status "Configuration ready"

# Create necessary directories
mkdir -p logs snapshots exports data

# Check if IBKR might be running
echo
echo "[5/5] Starting Enhanced IBKR Dashboard..."
echo

# Check for common IBKR ports
if netstat -an 2>/dev/null | grep -q ":7497\|:7496\|:4001\|:4000"; then
   print_status "IBKR TWS/Gateway appears to be running"
else
   print_warning "IBKR TWS/Gateway may not be running"
   echo "Make sure to start TWS or Gateway with API enabled"
fi

echo
print_info "Dashboard will be available at: http://localhost:5000"
print_info "Press Ctrl+C to stop the dashboard"
print_info "Check logs/enhanced_dashboard.log for detailed logs"
echo

# Start the dashboard
python3 production_dashboard.py

echo
echo "Dashboard stopped."
