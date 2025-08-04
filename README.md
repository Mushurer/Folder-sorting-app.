# KYC Document Manager & Loan Calculator - Desktop Edition

## Universal Cross-Platform Desktop Application

A professional desktop web application for managing KYC documents and calculating loan schedules. Uses Flask + browser app mode for a native desktop experience.

### ✅ Universal Compatibility Features

- **Cross-platform**: Works on Windows, macOS, and Linux
- **Lightweight**: Only 0.1MB package vs 16MB+ binaries
- **Professional UI**: Browser opens in app mode for desktop experience
- **Auto-setup**: Dependencies install automatically
- **No compatibility issues**: Uses system Python + browser

### 🚀 How It Works

1. **User runs platform script** (Windows: `.bat`, macOS/Linux: `.sh`)
2. **System checks Python** and installs Flask/Pandas if needed
3. **Local Flask server starts** automatically on port 5000
4. **Browser opens in app mode** for professional desktop experience
5. **Full functionality** including folder scanning and organization

### 📋 Features

- **📁 Document Management**: Upload Excel files and organize documents
- **📊 Loan Calculator**: Calculate compound interest loans with service fees
- **📈 Amortization**: Calculate payment schedules with multiple frequencies
- **📦 ZIP Export**: Create archives of organized documents
- **📊 Excel Reports**: Generate comprehensive summaries
- **🔍 Smart Matching**: Match documents by client name or EC number
- **⚡ Real-time**: Live updates and professional web interface

### 💻 System Requirements

#### Windows
- Windows 7 or later
- Python 3.6+ (auto-downloads if missing)
- Modern browser (Chrome, Edge, Firefox)

#### macOS
- macOS 10.12 or later
- Python 3.6+ (usually pre-installed)
- Safari, Chrome, or Firefox

#### Linux
- Any modern distribution
- Python 3.6+ and pip
- Chrome, Firefox, or compatible browser

### 🚀 Quick Start

#### Windows
1. Extract the folder
2. Double-click `run_windows.bat`
3. Wait for automatic setup
4. Application opens in browser app mode

#### macOS
1. Extract the folder
2. Open Terminal and navigate to folder
3. Run: `chmod +x run_mac.sh && ./run_mac.sh`
4. Application opens automatically

#### Linux
1. Extract the folder
2. Open terminal and navigate to folder
3. Run: `chmod +x run_linux.sh && ./run_linux.sh`
4. Application opens automatically

### 📖 Usage Guide

#### Document Organization
1. **Upload Excel**: Click to select client list (Name, EC Number columns)
2. **Set Directory**: Enter path to documents folder
3. **Organize**: Click "Organize Documents" to sort files into client folders
4. **Download**: Export ZIP files or Excel summaries

#### Loan Calculator
1. **Enter Details**: Client name, balance, interest rate, service fee
2. **Set Date**: Choose loan start date
3. **Calculate**: Generate monthly schedule
4. **Export**: Download Excel file with full schedule

#### Amortization Calculator
1. **Loan Details**: Amount, interest rate, term, payment frequency
2. **Calculate**: Generate payment schedule
3. **Review**: See payment breakdown and totals
4. **Export**: Download CSV with full amortization table

### 🔧 Troubleshooting

#### Python Issues
- **Windows**: Install from python.org, check "Add to PATH"
- **macOS**: Use `python3` command, install Xcode tools if needed
- **Linux**: Install via package manager (`sudo apt install python3 python3-pip`)

#### Browser Issues
- **App mode not working**: Try different browser or use regular browser window
- **Port conflicts**: Change port in `app.py` if 5000 is in use
- **Firewall**: Allow Python/Flask through firewall if needed

#### Performance
- **Large directories**: Processing may take time for thousands of files
- **Memory usage**: Close other browser tabs if system is slow
- **File permissions**: Run as administrator/sudo if file access fails

### 📁 Data Storage

- **Client data**: Stored in `balances/` folder next to application
- **Document folders**: Created on Desktop with date stamp
- **Exports**: Downloaded to user's default download folder
- **All data local**: No internet required, complete privacy

### 🔒 Privacy & Security

- **100% Local**: No data sent to external servers
- **Offline**: Works completely without internet
- **Private**: All processing happens on your computer
- **Secure**: Uses standard Python/Flask security practices

### 🆘 Support

For technical support:
1. Check this README for common solutions
2. Verify Python installation: `python --version`
3. Check browser compatibility
4. Review console output for error messages

### 📊 File Structure

