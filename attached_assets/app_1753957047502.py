
import os
import sys
import json
import shutil
import tempfile
import webbrowser
import threading
import time
from datetime import datetime, date, timedelta
import calendar
import re
from io import BytesIO

from flask import Flask, render_template_string, request, jsonify, send_file
import pandas as pd

app = Flask(__name__, template_folder='templates')

# Get the directory where the script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BALANCES_DIR = os.path.join(BASE_DIR, 'balances')
os.makedirs(BALANCES_DIR, exist_ok=True)

# Templates are now in the templates/ folder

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
    return render_template('desktop.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return "No file part in the request.", 400

    file = request.files['file']

    if file.filename == '':
        return "No file selected for uploading.", 400

    if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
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

        for root, dirs, files_in_root_dir in os.walk(directory_to_search):
            current_folder_name = os.path.basename(root).lower()
            
            for file_name_in_source in files_in_root_dir:
                file_name_lower = file_name_in_source.lower()
                
                full_name_match = full_name.lower() in file_name_lower
                ec_number_match = ec_number.lower() in file_name_lower
                
                folder_name_match = full_name.lower() in current_folder_name
                folder_ec_match = ec_number.lower() in current_folder_name
                
                if not (full_name_match or ec_number_match or folder_name_match or folder_ec_match):
                    continue

                if excluded_words and any(excluded_word.lower() in file_name_lower for excluded_word in excluded_words):
                    continue

                source_file_path = os.path.join(root, file_name_in_source)

                if is_duplicate(source_file_path, client_folder_path):
                    continue

                try:
                    current_file_size = os.path.getsize(source_file_path)
                except OSError:
                    continue

                is_near_duplicate = False
                for existing_size in client_folder_content_sizes.get(client_folder_path, []):
                    if abs(current_file_size - existing_size) <= 1024:
                        is_near_duplicate = True
                        break

                if is_near_duplicate:
                    continue

                try:
                    shutil.copy(source_file_path, client_folder_path)
                    files_copied_count += 1
                    files_found_for_client += 1
                    total_copied_size += current_file_size
                    client_folder_content_sizes.setdefault(client_folder_path, []).append(current_file_size)
                except Exception as e:
                    pass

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
        return jsonify({'error': 'Invalid start date format. Please use YYYY-MM-DD'}), 400

    repayments = data.get('repayments', [0] * 12)
    months = []
    current_balance = initial_balance
    current_date = start_date
    today = date.today()
    current_month_end = date(today.year, today.month, calendar.monthrange(today.year, today.month)[1])

    month_index = 0
    while current_date <= current_month_end:
        last_day = calendar.monthrange(current_date.year, current_date.month)[1]
        end_date = date(current_date.year, current_date.month, last_day)

        month_data = calculate_monthly_balance(
            current_balance,
            interest_rate,
            service_fee,
            repayments[month_index] if month_index < len(repayments) else 0,
            current_date,
            end_date,
            is_first_month=(month_index == 0)
        )
        month_index += 1

        months.append(month_data)
        current_balance = month_data['closing_balance']

        if current_balance < 0:
            month_data['refund_message'] = f"Client has a refund of ${abs(current_balance):.2f}"

        if current_date.month == 12:
            current_date = date(current_date.year + 1, 1, 1)
        else:
            current_date = date(current_date.year, current_date.month + 1, 1)

    if download:
        df = pd.DataFrame(months)
        df.columns = ['Month End Date', 'Opening Balance', 'Interest', 'Service Fee', 'Repayment', 'Closing Balance']

        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Loan Schedule', index=False)

        output.seek(0)
        filename = f"loan_schedule_{client_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )

    return jsonify({
        'client_name': client_name,
        'months': months,
        'calculated_at': datetime.now().strftime('%d %b %Y %H:%M:%S')
    })

@app.route('/download-zip')
def download_zip():
    today_str = datetime.today().strftime('%Y-%m-%d')
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
    main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")

    if not os.path.exists(main_folder) or not os.listdir(main_folder):
        return jsonify({"message": "No documents found in the main KYC folder to zip.", "error": True}), 404

    filter_type = request.args.get('filter', 'all')
    
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            archive_folder = os.path.join(temp_dir, f"KYC docs {today_str}")
            os.makedirs(archive_folder)
            
            client_folders = [d for d in os.listdir(main_folder) if os.path.isdir(os.path.join(main_folder, d))]
            folders_included = 0
            
            for folder_name in client_folders:
                source_folder = os.path.join(main_folder, folder_name)
                dest_folder = os.path.join(archive_folder, folder_name)
                
                has_documents = any(os.path.isfile(os.path.join(source_folder, f)) for f in os.listdir(source_folder))
                
                if filter_type == 'all' or (filter_type == 'documents' and has_documents):
                    shutil.copytree(source_folder, dest_folder)
                    folders_included += 1
            
            if folders_included == 0:
                filter_msg = "with documents" if filter_type == 'documents' else ""
                return jsonify({"message": f"No folders {filter_msg} found to zip.", "error": True}), 404
            
            zip_base_name = os.path.join(desktop_path, f"kyc_documents_{filter_type}")
            shutil.make_archive(zip_base_name, 'zip', temp_dir)
            zip_path = zip_base_name + ".zip"
            
            download_name = f"kyc_documents_{filter_type}_{folders_included}_folders.zip"
            return send_file(zip_path, as_attachment=True, download_name=download_name)
            
    except Exception as e:
        return jsonify({"message": f"Error creating zip file: {str(e)}", "error": True}), 500

@app.route('/download-excel')
def download_excel():
    today_str = datetime.today().strftime('%Y-%m-%d')
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
    main_folder = os.path.join(desktop_path, f"KYC docs {today_str}")

    if not os.path.exists(main_folder):
        return jsonify({"message": "Main KYC folder not found. Cannot generate summary.", "error": True}), 404

    data_for_excel = []
    client_folder_names = sorted([d for d in os.listdir(main_folder) if os.path.isdir(os.path.join(main_folder, d))])

    for folder_name in client_folder_names:
        folder_path = os.path.join(main_folder, folder_name)

        parts = folder_name.split(" ")
        if len(parts) < 2:
            ec_number_report = "N/A"
            name_report = folder_name
        else:
            ec_number_report = parts[-1]
            name_report = " ".join(parts[:-1])

        documents_in_folder = [f.lower() for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
        
        has_id = "Yes" if any("id" in doc or "identity" in doc or "passport" in doc or "license" in doc for doc in documents_in_folder) else "No"
        has_payslip = "Yes" if any("payslip" in doc or "salary" in doc or "pay" in doc or "wage" in doc for doc in documents_in_folder) else "No"
        has_selfie = "Yes" if any("selfie" in doc or "photo" in doc or "picture" in doc or "face" in doc for doc in documents_in_folder) else "No"
        
        data_for_excel.append([name_report, ec_number_report, has_id, has_payslip, has_selfie])

    df_report = pd.DataFrame(data_for_excel, columns=['Client Name', 'EC Number', 'ID', 'Payslip', 'Selfie'])
    excel_file_name = "kyc_document_checklist.xlsx"
    excel_path = os.path.join(desktop_path, excel_file_name)

    try:
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            df_report.to_excel(writer, sheet_name='KYC Document Checklist', index=False)

        return send_file(excel_path, as_attachment=True, download_name=excel_file_name)
    except Exception as e:
        return jsonify({"message": f"Error generating Excel summary: {str(e)}", "error": True}), 500

def open_browser():
    """Open browser in app mode for desktop experience"""
    time.sleep(1.5)
    if sys.platform.startswith('win'):
        os.system('start chrome --app=http://127.0.0.1:5555 --new-window')
    elif sys.platform.startswith('darwin'):
        os.system('open -na "Google Chrome" --args --app=http://127.0.0.1:5555')
    else:
        os.system('google-chrome --app=http://127.0.0.1:5555 &')

if __name__ == '__main__':
    print("🚀 KYC Document Manager & Loan Calculator")
    print("📱 Starting desktop web application...")
    print("🌐 Opening in browser app mode...")
    print("📁 Data storage:", BALANCES_DIR)
    print("⛔ Close this window to stop the application")
    
    # Open browser in app mode
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # Run Flask app
    app.run(host='127.0.0.1', port=5555, debug=False)
