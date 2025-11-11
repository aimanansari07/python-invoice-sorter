import fitz  # PyMuPDF
import re
import os
import shutil
from pathlib import Path
import csv  # --- NEW --- Import the CSV library

# --- 1. CONFIGURE FOLDER PATHS ---
SOURCE_FOLDER = Path("invoices_to_sort")
DEST_FOLDER = Path("processed_invoices")
UNCLASSIFIED_FOLDER = DEST_FOLDER / "__unclassified"

# --- NEW --- Define the path for your summary CSV file
CSV_REPORT_FILE = DEST_FOLDER / "invoice_summary.csv"

# --- NEW --- Define the column headers for your CSV
CSV_HEADERS = ['Vendor', 'Invoice_Num', 'Total', 'Original_Filename']


# --- 2. DEFINE VENDOR "RULES" ---
VENDOR_RULES = {
    "CreativeSolutions": re.compile(r"Creative Solutions Inc.", re.IGNORECASE),
    "GlobalTech": re.compile(r"Global Tech Supplies", re.IGNORECASE),
}


def extract_text_from_pdf(pdf_path):
    """Opens a PDF and returns all its text."""
    try:
        with fitz.open(pdf_path) as doc:
            full_text = ""
            for page in doc:
                full_text += page.get_text()
            return full_text
    except Exception as e:
        print(f"  [!] Error reading {pdf_path.name}: {e}")
        return None

def find_vendor_from_text(pdf_text):
    """Compares the PDF text against all your VENDOR_RULES."""
    for folder_name, pattern in VENDOR_RULES.items():
        if pattern.search(pdf_text):
            return folder_name
    return None

def extract_other_details(pdf_text, vendor_name):
    """
    Extracts specific details based on the vendor.
    Returns a dictionary.
    """
    details = {"vendor": vendor_name} # Start by logging the vendor
    
    if vendor_name == "CreativeSolutions":
        match = re.search(r"Invoice #:\s*(CS-\d+)", pdf_text, re.IGNORECASE)
        if match:
            details["invoice_num"] = match.group(1)
            
        match = re.search(r"Total Due:\s*\$([\d,]+\.\d{2})", pdf_text, re.IGNORECASE)
        if match:
            details["total"] = match.group(1)

    elif vendor_name == "GlobalTech":
        match = re.search(r"Invoice Number:\s*(G-\d+)", pdf_text, re.IGNORECASE)
        if match:
            details["invoice_num"] = match.group(1)
            
        match = re.search(r"Total:\s*\$([\d,]+\.\d{2})", pdf_text, re.IGNORECASE)
        if match:
            details["total"] = match.group(1)
            
    return details

# --- NEW --- Function to write a row to the CSV
def append_to_csv(data_row, filename):
    """Appends a single row of data to the CSV file."""
    # We use 'a' for 'append' mode
    with open(filename, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writerow(data_row)

# --- NEW --- Function to create the CSV and write the header
def initialize_csv(filename):
    """Creates the CSV file and writes the header row."""
    # We use 'w' for 'write' mode, which overwrites any existing file
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()


# --- Main Program Function ---
def main():
    print("🚀 Starting Invoice Sorter Project (with CSV Logging)...")
    
    DEST_FOLDER.mkdir(exist_ok=True)
    UNCLASSIFIED_FOLDER.mkdir(exist_ok=True)
    
    # --- NEW --- Create the CSV file with its header
    initialize_csv(CSV_REPORT_FILE)
    print(f"📄 Created report at '{CSV_REPORT_FILE}'")
    
    pdf_files = list(SOURCE_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print(f"No PDF files found in '{SOURCE_FOLDER}'. Nothing to do.")
        return

    print(f"Found {len(pdf_files)} invoices to process.\n")
    
    for pdf_path in pdf_files:
        print(f"Processing: {pdf_path.name}...")
        
        text = extract_text_from_pdf(pdf_path)
        if not text:
            continue
            
        vendor_folder_name = find_vendor_from_text(text)
        
        if vendor_folder_name:
            target_vendor_folder = DEST_FOLDER / vendor_folder_name
            target_vendor_folder.mkdir(exist_ok=True)
            
            shutil.move(pdf_path, target_vendor_folder / pdf_path.name)
            
            extracted_data = extract_other_details(text, vendor_folder_name)
            print(f"  ✅ Sorted! Moved to '{vendor_folder_name}'.")
            print(f"  ℹ️  Extracted Data: {extracted_data}")

            # --- NEW --- Prepare and write data to CSV
            csv_row = {
                'Vendor': vendor_folder_name,
                # Use .get() for safety, providing 'N/A' if a key is missing
                'Invoice_Num': extracted_data.get('invoice_num', 'N/A'),
                'Total': extracted_data.get('total', 'N/A'),
                'Original_Filename': pdf_path.name
            }
            append_to_csv(csv_row, CSV_REPORT_FILE)
            print("  ✍️  Added entry to CSV report.\n")

        else:
            shutil.move(pdf_path, UNCLASSIFIED_FOLDER / pdf_path.name)
            print(f"  ❌ Unknown Vendor. Moved to '{UNCLASSIFIED_FOLDER.name}'.\n")

    print(f"✨ All done! Check 'processed_invoices' folder and '{CSV_REPORT_FILE}'.")


if __name__ == "__main__":
    main()