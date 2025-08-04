#!/bin/bash

clear
echo "========================================"
echo "KYC Document Manager - Desktop Edition"
echo "========================================"
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python using your package manager:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "  Fedora/RHEL: sudo dnf install python3 python3-pip"
    echo "  Arch: sudo pacman -S python python-pip"
    read -p "Press Enter to exit..."
    exit 1
fi

echo "Python found! Checking dependencies..."

# Check and install dependencies
python3 -c "import flask" 2>/dev/null || {
    echo "Installing Flask..."
    python3 -m pip install flask pandas openpyxl --user
}

python3 -c "import pandas" 2>/dev/null || {
    echo "Installing Pandas..."
    python3 -m pip install pandas openpyxl --user
}

echo
echo "Starting KYC Document Manager..."
echo "The application will open in your browser automatically"
echo
echo "To stop the application, press Ctrl+C"
echo

python3 app.py

echo
echo "Application stopped."
read -p "Press Enter to exit..."
