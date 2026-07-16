import pdfplumber
import pandas as pd
import re

def extract_autodoc_data(pdf_file):
    """
    Extracts structured table data and the invoice number from an AUTODOC PDF invoice.
    """
    extracted_rows = []
    invoice_number = "UNKNOWN"  # Default fallback value
    
    # Pattern for product rows
    row_pattern = re.compile(r'^(\d+)\.\s+([A-Z0-9]+)\s+(.+?)\s+\d{8}\s+[\d,]+\s+(\d+)\s+([\d,]+)\s+€')
    
    # Pattern to capture invoice number (captures everything after the colon up to the end of the line)
    invoice_pattern = re.compile(r'Invoice number:\s*(.+)$', re.IGNORECASE)
    
    with pdfplumber.open(pdf_file) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            text = page.extract_text()
            if not text:
                continue
                
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                
                # Look for invoice number (usually on the first page, but we check everywhere just in case)
                if invoice_number == "UNKNOWN":
                    inv_match = invoice_pattern.search(line)
                    if inv_match:
                        invoice_number = inv_match.group(1).strip()
                
                # Check for product row
                match = row_pattern.match(line)
                if match:
                    pos, article, desc, qty, price = match.groups()
                    clean_qty = int(qty)
                    clean_price = float(price.replace(',', '.'))
                    
                    extracted_rows.append({
                        "article_number": article,
                        "description": desc,
                        "quantity": clean_qty,
                        "price": clean_price,
                        "alt_article_number": "",
                        "attached_invoice_number": ""
                    })
                    
    df = pd.DataFrame(extracted_rows)
    # Return BOTH the dataframe and the found invoice number
    return df, invoice_number

if __name__ == "__main__":
    test_file_path = "test_invoice.pdf"
    print(f"Starting to parse: {test_file_path}")
    
    result_df, inv_num = extract_autodoc_data(test_file_path)
    print(f"\nInvoice Number Found: {inv_num}")
    print(f"Total rows found: {len(result_df)}")

