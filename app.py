import os
import sys
import json
import shutil
import tempfile
import webbrowser
import threading
import time
import logging
import zipfile
from datetime import datetime, date, timedelta
import calendar
import re
from io import BytesIO

from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = os.environ.get("SESSION_SECRET", "kyc-document-manager-secret-key-2025")

# Get the directory where the script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BALANCES_DIR = os.path.join(BASE_DIR, 'balances')
os.makedirs(BALANCES_DIR, exist_ok=True)

# Helper functions
def get_current_empty_folders():
    today_str = datetime.today().strftime('%Y-%m-%d')
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
    main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")

    empty_folders = []
    if os.path.exists(main_folder) and os.path.isdir(main_folder):
        for item in os.listdir(main_folder):
            item_path = os.path.join(main_folder, item)
            if os.path.isdir(item_path) and not os.listdir(item_path):
                empty_folders.append(item)
    return sorted(empty_folders)

def is_duplicate(source_file_path, dest_folder_path):
    source_file_name = os.path.basename(source_file_path)
    dest_file_path = os.path.join(dest_folder_path, source_file_name)

    if os.path.exists(dest_file_path):
        try:
            source_file_size = os.path.getsize(source_file_path)
            dest_file_size = os.path.getsize(dest_file_path)
            return source_file_size == dest_file_size
        except OSError:
            return False
    return False

def calculate_monthly_balance(opening_balance, interest_rate, service_fee, repayment, start_date, end_date, is_first_month=False):
    if is_first_month:
        return {
            'end_date': end_date.strftime('%d %b %Y'),
            'opening_balance': 0,
            'interest': 0,
            'service_fee': 0,
            'repayment': repayment,
            'closing_balance': opening_balance
        }

    days = (end_date - start_date).days + 1
    interest = ((days / 365) * (interest_rate / 100) * opening_balance)
    closing_balance = opening_balance + interest + service_fee - repayment
    return {
        'end_date': end_date.strftime('%d %b %Y'),
        'opening_balance': round(opening_balance, 2),
        'interest': round(interest, 2),
        'service_fee': service_fee,
        'repayment': repayment,
        'closing_balance': round(closing_balance, 2)
    }

# Routes
@app.route('/')
def index():
    """Main dashboard/landing page"""
    return render_template('desktop.html')

@app.route('/documents')
def documents():
    """KYC Document Manager page"""
    return render_template('documents.html')

@app.route('/loan-calculator')
def loan_calculator():
    """Loan Calculator page"""
    return render_template('loan-calculator.html')

@app.route('/amortization')
def amortization():
    """Advanced Amortization Calculator page"""
    return render_template('amortization.html')

@app.route('/mobile')
def mobile_index():
    """Mobile version of the application"""
    return render_template('mobile-index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return "No file part in the request.", 400

    file = request.files['file']

    if file.filename == '':
        return "No file selected for uploading.", 400

    if not file.filename or not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
        return "Invalid file type. Please upload an Excel file (.xlsx or .xls).", 400

    try:
        df = pd.read_excel(file, header=None)
    except Exception as e:
        return f"Error reading Excel file: {str(e)}", 400

    if df.shape[1] < 2:
        return "Excel file should have at least two columns for 'EC number' and 'Name'.", 400

    try:
        ec_numbers = df.iloc[:, 0].astype(str).str.strip()
        names = df.iloc[:, 1].astype(str).str.strip()
    except IndexError:
        return "Excel file format error. Ensure data is in the first two columns.", 400

    today_str = datetime.today().strftime('%Y-%m-%d')
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
    main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")

    try:
        os.makedirs(main_folder, exist_ok=True)
    except OSError as e:
        return f"Error creating main KYC folder: {str(e)}", 500

    folders_created_count = 0
    for ec_number, name in zip(ec_numbers, names):
        if ec_number and name and not ec_number.isspace() and not name.isspace():
            sane_name = re.sub(r'[<>:"/\\|?*]', '_', name)
            sane_ec_number = re.sub(r'[<>:"/\\|?*]', '_', ec_number)
            folder_name = f"{sane_name} {sane_ec_number}"
            folder_path = os.path.join(main_folder, folder_name)
            try:
                if not os.path.exists(folder_path):
                    os.makedirs(folder_path, exist_ok=True)
                    folders_created_count += 1
            except OSError as e:
                continue

    return f"{folders_created_count} client folders prepared/verified in '{main_folder}'.", 200

@app.route('/search-docs', methods=['POST'])
def search_documents():
    data = request.get_json() if request.is_json else request.form
    directory_to_search = data.get('directory')
    disable_exclusions = data.get('disable_exclusions', False)

    if not directory_to_search:
        return jsonify({"message": "No directory provided for searching.", "error": True}), 400

    if not os.path.isdir(directory_to_search):
        return jsonify({"message": f"Provided search directory '{directory_to_search}' is not valid.", "error": True}), 400

    today_str = datetime.today().strftime('%Y-%m-%d')
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
    main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")

    if not os.path.exists(main_folder) or not os.path.isdir(main_folder):
        return jsonify({"message": "KYC docs folder not found. Please upload the Excel file first to create client folders.", "error": True}), 400

    files_copied_count = 0
    total_copied_size = 0
    
    excluded_words = ["aod", "ack", "doc", "pensions", "debt", "external"] if not disable_exclusions else []

    client_summary = []
    client_folder_content_sizes = {}

    client_folders_in_main = [d for d in os.listdir(main_folder) if os.path.isdir(os.path.join(main_folder, d))]

    for client_folder_name in client_folders_in_main:
        client_folder_path = os.path.join(main_folder, client_folder_name)
        files_found_for_client = 0

        client_folder_content_sizes[client_folder_path] = [
            os.path.getsize(os.path.join(client_folder_path, f))
            for f in os.listdir(client_folder_path)
            if os.path.isfile(os.path.join(client_folder_path, f))
        ]

        parts = client_folder_name.split(" ")
        if len(parts) < 2:
            continue

        ec_number = parts[-1]
        name_parts = parts[:-1]
        full_name = " ".join(name_parts)

        # Search for files matching this client
        for root, dirs, files_in_root_dir in os.walk(directory_to_search):
            current_folder_name = os.path.basename(root).lower()
            
            for file_name_in_source in files_in_root_dir:
                file_name_lower = file_name_in_source.lower()
                
                # Check if file matches client name or EC number
                full_name_match = full_name.lower() in file_name_lower
                ec_number_match = ec_number.lower() in file_name_lower
                
                # Check if folder name matches
                folder_name_match = full_name.lower() in current_folder_name
                folder_ec_match = ec_number.lower() in current_folder_name
                
                if not (full_name_match or ec_number_match or folder_name_match or folder_ec_match):
                    continue

                # Skip excluded files if exclusions are enabled
                if excluded_words and any(excluded_word.lower() in file_name_lower for excluded_word in excluded_words):
                    continue

                source_file_path = os.path.join(root, file_name_in_source)

                # Skip if file already exists (duplicate check)
                if is_duplicate(source_file_path, client_folder_path):
                    continue

                try:
                    current_file_size = os.path.getsize(source_file_path)
                except OSError:
                    continue

                # Check for near-duplicates (similar file sizes)
                is_near_duplicate = False
                for existing_size in client_folder_content_sizes.get(client_folder_path, []):
                    if abs(current_file_size - existing_size) <= 1024:  # 1KB tolerance
                        is_near_duplicate = True
                        break

                if is_near_duplicate:
                    continue

                # Copy the file
                try:
                    shutil.copy(source_file_path, client_folder_path)
                    files_copied_count += 1
                    files_found_for_client += 1
                    total_copied_size += current_file_size
                    client_folder_content_sizes.setdefault(client_folder_path, []).append(current_file_size)
                except Exception as e:
                    print(f"Error copying {source_file_path}: {str(e)}")
                    continue

        # Get final file list after copying
        existing_files = [f for f in os.listdir(client_folder_path) if os.path.isfile(os.path.join(client_folder_path, f))]
        client_summary.append({
            'client_name': full_name,
            'ec_number': ec_number,
            'folder_name': client_folder_name,
            'files_found': files_found_for_client,
            'total_files': len(existing_files),
            'is_empty': len(existing_files) == 0,
            'documents': existing_files[:5]
        })

    empty_folders_list = get_current_empty_folders()
    total_size_kb = round(total_copied_size / 1024, 2)

    return jsonify({
        "message": f"Document organization completed. Processed {len(client_folders_in_main)} client folders.",
        "folders_processed": len(client_folders_in_main),
        "files_copied": files_copied_count,
        "total_size": f"{total_size_kb} KB",
        "empty_folders": empty_folders_list,
        "client_summary": client_summary,
        "error": False
    }), 200

@app.route('/calculate', methods=['POST'])
def calculate():
    data = request.get_json()
    download = data.get('download', False)

    if not download and data.get('client_name'):
        history_file = os.path.join(BALANCES_DIR, f"{data['client_name'].replace(' ', '_')}.json")
        with open(history_file, 'w') as f:
            json.dump(data, f)

    client_name = data['client_name']
    initial_balance = float(data['initial_balance'])
    interest_rate = float(data['interest_rate'])
    service_fee = float(data['service_fee'])
    start_date_str = data.get('start_date', '').strip()

    if not start_date_str:
        return jsonify({'error': 'Start date is required'}), 400

    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid start date format. Use YYYY-MM-DD'}), 400

    repayments = data.get('repayments', {})
    
    # Generate monthly balances
    monthly_data = []
    current_balance = initial_balance
    current_date = start_date
    
    for month_offset in range(24):  # 24 months
        if month_offset == 0:
            next_month = current_date.replace(day=calendar.monthrange(current_date.year, current_date.month)[1])
        else:
            if current_date.month == 12:
                next_month = current_date.replace(year=current_date.year + 1, month=1, day=31)
            else:
                next_month_num = current_date.month + 1
                max_day = calendar.monthrange(current_date.year, next_month_num)[1]
                next_month = current_date.replace(month=next_month_num, day=max_day)
        
        repayment_key = next_month.strftime('%Y-%m')
        repayment = float(repayments.get(repayment_key, 0))
        
        monthly_balance = calculate_monthly_balance(
            current_balance, interest_rate, service_fee, repayment, 
            current_date, next_month, is_first_month=(month_offset == 0)
        )
        
        monthly_data.append(monthly_balance)
        current_balance = monthly_balance['closing_balance']
        current_date = next_month + timedelta(days=1)

    if download:
        # Generate Excel file
        df = pd.DataFrame(monthly_data)
        output = BytesIO()
        try:
            with pd.ExcelWriter(output, engine='openpyxl', mode='wb') as writer:
                df.to_excel(writer, sheet_name='Loan Schedule', index=False)
            output.seek(0)
        except Exception as e:
            return jsonify({'error': f'Failed to generate Excel file: {str(e)}'}), 500
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'{client_name}_loan_schedule.xlsx'
        )

    return jsonify({
        'client_name': client_name,
        'monthly_data': monthly_data,
        'final_balance': current_balance
    })

@app.route('/get-history/<client_name>')
def get_history(client_name):
    """Get saved calculation history for a client"""
    history_file = os.path.join(BALANCES_DIR, f"{client_name.replace(' ', '_')}.json")
    if os.path.exists(history_file):
        with open(history_file, 'r') as f:
            return jsonify(json.load(f))
    return jsonify({})

@app.route('/process-all', methods=['POST'])
def process_all():
    """Streamlined processing - upload Excel and organize documents in one step"""
    if 'file' not in request.files:
        return jsonify({"message": "No file part in the request.", "error": True}), 400

    file = request.files['file']
    directory_to_search = request.form.get('directory')
    disable_exclusions = request.form.get('disable_exclusions', False)

    if file.filename == '':
        return jsonify({"message": "No file selected for uploading.", "error": True}), 400

    if not file.filename or not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
        return jsonify({"message": "Invalid file type. Please upload an Excel file (.xlsx or .xls).", "error": True}), 400

    if not directory_to_search:
        return jsonify({"message": "No directory provided for searching.", "error": True}), 400

    if not os.path.isdir(directory_to_search):
        return jsonify({"message": f"Provided search directory '{directory_to_search}' is not valid.", "error": True}), 400

    try:
        # Step 1: Process Excel file and create folders
        df = pd.read_excel(file, header=None)
        if df.shape[1] < 2:
            return jsonify({"message": "Excel file should have at least two columns for 'EC number' and 'Name'.", "error": True}), 400

        ec_numbers = df.iloc[:, 0].astype(str).str.strip()
        names = df.iloc[:, 1].astype(str).str.strip()

        today_str = datetime.today().strftime('%Y-%m-%d')
        desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
        main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")

        os.makedirs(main_folder, exist_ok=True)

        folders_created_count = 0
        for ec_number, name in zip(ec_numbers, names):
            if ec_number and name and not ec_number.isspace() and not name.isspace():
                sane_name = re.sub(r'[<>:"/\\|?*]', '_', name)
                sane_ec_number = re.sub(r'[<>:"/\\|?*]', '_', ec_number)
                folder_name = f"{sane_name} {sane_ec_number}"
                folder_path = os.path.join(main_folder, folder_name)
                if not os.path.exists(folder_path):
                    os.makedirs(folder_path, exist_ok=True)
                    folders_created_count += 1

        # Step 2: Search and organize documents
        files_copied_count = 0
        total_copied_size = 0
        excluded_words = ["aod", "ack", "doc", "pensions", "debt", "external"] if not disable_exclusions else []
        client_summary = []
        client_folder_content_sizes = {}

        client_folders_in_main = [d for d in os.listdir(main_folder) if os.path.isdir(os.path.join(main_folder, d))]

        for client_folder_name in client_folders_in_main:
            client_folder_path = os.path.join(main_folder, client_folder_name)
            files_found_for_client = 0

            client_folder_content_sizes[client_folder_path] = [
                os.path.getsize(os.path.join(client_folder_path, f))
                for f in os.listdir(client_folder_path)
                if os.path.isfile(os.path.join(client_folder_path, f))
            ]

            parts = client_folder_name.split(" ")
            if len(parts) < 2:
                continue

            ec_number = parts[-1]
            name_parts = parts[:-1]
            full_name = " ".join(name_parts)

            # Search for files matching this client
            for root, dirs, files_in_root_dir in os.walk(directory_to_search):
                current_folder_name = os.path.basename(root).lower()
                
                for file_name_in_source in files_in_root_dir:
                    file_name_lower = file_name_in_source.lower()
                    
                    # Check if file matches client name or EC number
                    full_name_match = full_name.lower() in file_name_lower
                    ec_number_match = ec_number.lower() in file_name_lower
                    folder_name_match = full_name.lower() in current_folder_name
                    folder_ec_match = ec_number.lower() in current_folder_name
                    
                    if not (full_name_match or ec_number_match or folder_name_match or folder_ec_match):
                        continue

                    # Skip excluded files if exclusions are enabled
                    if excluded_words and any(excluded_word.lower() in file_name_lower for excluded_word in excluded_words):
                        continue

                    source_file_path = os.path.join(root, file_name_in_source)

                    # Skip if file already exists (duplicate check)
                    if is_duplicate(source_file_path, client_folder_path):
                        continue

                    try:
                        current_file_size = os.path.getsize(source_file_path)
                    except OSError:
                        continue

                    # Check for near-duplicates (similar file sizes)
                    is_near_duplicate = False
                    for existing_size in client_folder_content_sizes.get(client_folder_path, []):
                        if abs(current_file_size - existing_size) <= 1024:  # 1KB tolerance
                            is_near_duplicate = True
                            break

                    if is_near_duplicate:
                        continue

                    # Copy the file
                    try:
                        shutil.copy(source_file_path, client_folder_path)
                        files_copied_count += 1
                        files_found_for_client += 1
                        total_copied_size += current_file_size
                        client_folder_content_sizes.setdefault(client_folder_path, []).append(current_file_size)
                    except Exception as e:
                        continue

            # Get final file list after copying
            existing_files = [f for f in os.listdir(client_folder_path) if os.path.isfile(os.path.join(client_folder_path, f))]
            client_summary.append({
                'client_name': full_name,
                'ec_number': ec_number,
                'folder_name': client_folder_name,
                'files_found': files_found_for_client,
                'total_files': len(existing_files),
                'is_empty': len(existing_files) == 0,
                'documents': existing_files[:5]
            })

        empty_folders_list = get_current_empty_folders()
        total_size_kb = round(total_copied_size / 1024, 2)

        return jsonify({
            "message": f"Complete processing finished! Created {folders_created_count} client folders and organized {files_copied_count} documents.",
            "folders_processed": len(client_folders_in_main),
            "files_copied": files_copied_count,
            "total_size": f"{total_size_kb} KB",
            "empty_folders": empty_folders_list,
            "client_summary": client_summary,
            "error": False
        })

    except Exception as e:
        return jsonify({"message": f"Error during processing: {str(e)}", "error": True}), 500

@app.route('/export-zip', methods=['POST'])
def export_zip():
    """Create and download ZIP archive of organized KYC documents"""
    try:
        today_str = datetime.today().strftime('%Y-%m-%d')
        desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
        main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")
        
        if not os.path.exists(main_folder):
            return jsonify({"error": "KYC documents folder not found"}), 404
        
        # Create ZIP file in memory
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for root, dirs, files in os.walk(main_folder):
                for file in files:
                    file_path = os.path.join(root, file)
                    # Create relative path for ZIP archive
                    archive_name = os.path.relpath(file_path, desktop_path)
                    zip_file.write(file_path, archive_name)
        
        zip_buffer.seek(0)
        
        return send_file(
            zip_buffer,
            mimetype='application/zip',
            as_attachment=True,
            download_name=f'KYC_Documents_{today_str}.zip'
        )
    except Exception as e:
        return jsonify({"error": f"Failed to create ZIP file: {str(e)}"}), 500

@app.route('/export-excel', methods=['POST'])
def export_excel():
    """Create and download Excel report of processing results"""
    try:
        today_str = datetime.today().strftime('%Y-%m-%d')
        desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
        main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")
        
        if not os.path.exists(main_folder):
            return jsonify({"error": "KYC documents folder not found"}), 404
        
        # Generate processing report data
        client_folders = [d for d in os.listdir(main_folder) if os.path.isdir(os.path.join(main_folder, d))]
        report_data = []
        
        for client_folder_name in client_folders:
            client_folder_path = os.path.join(main_folder, client_folder_name)
            files = [f for f in os.listdir(client_folder_path) if os.path.isfile(os.path.join(client_folder_path, f))]
            
            parts = client_folder_name.split(" ")
            if len(parts) >= 2:
                ec_number = parts[-1]
                full_name = " ".join(parts[:-1])
                
                report_data.append({
                    'Client Name': full_name,
                    'EC Number': ec_number,
                    'Folder Name': client_folder_name,
                    'Total Documents': len(files),
                    'Status': 'Complete' if len(files) > 0 else 'Empty',
                    'Sample Documents': ', '.join(files[:3]) if files else 'None'
                })
        
        # Create Excel file
        df = pd.DataFrame(report_data)
        output = BytesIO()
        
        try:
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='KYC Processing Report', index=False)
                
                # Add summary sheet
                summary_data = {
                    'Metric': ['Total Clients', 'Clients with Documents', 'Empty Folders', 'Processing Date'],
                    'Value': [
                        len(client_folders),
                        len([r for r in report_data if r['Status'] == 'Complete']),
                        len([r for r in report_data if r['Status'] == 'Empty']),
                        today_str
                    ]
                }
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            output.seek(0)
        except Exception as e:
            return jsonify({'error': f'Failed to generate Excel file: {str(e)}'}), 500
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'KYC_Processing_Report_{today_str}.xlsx'
        )
    except Exception as e:
        return jsonify({"error": f"Failed to create Excel report: {str(e)}"}), 500

@app.route('/list-clients')
def list_clients():
    """List all clients with saved data"""
    clients = []
    if os.path.exists(BALANCES_DIR):
        for filename in os.listdir(BALANCES_DIR):
            if filename.endswith('.json'):
                client_name = filename[:-5].replace('_', ' ')
                clients.append(client_name)
    return jsonify(clients)

def open_browser():
    """Open the browser after a short delay"""
    time.sleep(1.5)
    webbrowser.open('http://127.0.0.1:5000')

if __name__ == '__main__':
    print("=" * 50)
    print("KYC Document Manager - Desktop Edition")
    print("=" * 50)
    print()
    print("Starting application...")
    print("The application will open in your browser automatically")
    print()
    print("To stop the application, press Ctrl+C")
    print()
    
    # Start browser opening in a separate thread
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Start Flask app
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
