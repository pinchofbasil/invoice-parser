import pdfplumber
import pandas as pd
import re

def extract_polcar_data(pdf_file):
    """
    Parses Polcar Credit Notes line-by-line, perfectly stitches 
    two-line SKUs based on next line (s) suffixes, and cleans descriptions.
    """
    extracted_rows = []
    doc_type = "Polcar"
    doc_number = "UNKNOWN"
    attached_invoice = ""
    
    with pdfplumber.open(pdf_file) as pdf:
        # 1. Збір метаданих з першої сторінки
        first_page_text = pdf.pages[0].extract_text()
        if first_page_text:
            lines = first_page_text.split('\n')
            for line in lines:
                line = line.strip()
                if "CREDIT NOTE NO:" in line:
                    doc_type = "PolcarCred"
                    doc_number = line.split("CREDIT NOTE NO:")[-1].split("Page")[0].strip()
                    # Якщо номер розірвано, зшиваємо з літерою U з наступного рядка
                    if doc_number.endswith("/N") and "\nU" in first_page_text:
                        doc_number += "U"
                elif "INVOICE NO:" in line:
                    doc_type = "PolcarINV"
                    doc_number = line.split("INVOICE NO:")[-1].split("Page")[0].strip()

        # 2. Посторінковий збір товарних позицій
        for page in pdf.pages:
            text = page.extract_text()
            if not text: continue
                
            raw_lines = text.split('\n')
            clean_lines = []
            
            # Інтелектуальна логіка склеювання на основі наступного рядка
            skip_next = False
            for idx, line in enumerate(raw_lines):
                if skip_next:
                    skip_next = False
                    continue
                    
                line = line.strip()
                parts = line.split()
                if not parts: continue
                
                # Перевіряємо, чи цей рядок є товарною позицією (починається з числа)
                if parts[0].isdigit() and idx + 1 < len(raw_lines):
                    next_line = raw_lines[idx + 1].strip()
                    next_parts = next_line.split()
                    
                    # Якщо на наступному рядку лежить маркер суфікса (s)
                    if next_parts and "(s)" in next_parts[-1]:
                        skip_next = True # Наступний рядок ми поглинаємо
                        
                        # Якщо на наступному рядку є ще й хвіст артикулу (наприклад, '2616.2')
                        if len(next_parts) > 1 and next_parts[0] != "(s)":
                            sku_tail = next_parts[0]
                            
                            # Вбудовуємо хвіст у поточний рядок одразу після початку артикулу
                            pos_num = parts[0]
                            sku_start = parts[1]
                            remaining = " ".join(parts[2:])
                            line = f"{pos_num} {sku_start}{sku_tail} {remaining}"
                            
                clean_lines.append(line)

            # Розбір згенерованих рядків
            for line in clean_lines:
                if not re.match(r'^\d+\s+', line):
                    continue
                    
                if " pc " in line or " set " in line or " pcs " in line or " sets " in line:
                    parts = line.split()
                    
                    if "Net Amount:" in line or "Total:" in line:
                        continue
                        
                    try:
                        value_total = parts[-1]
                        price_unit = parts[-2]
                        
                        # Шукаємо індекс маркера кількості
                        pc_index = -1
                        for i, part in enumerate(parts):
                            if "pc" in part or "set" in part:
                                pc_index = i
                                break
                                
                        if pc_index == -1: continue
                        
                        quantity = parts[pc_index - 1]
                        
                        # Текст між номером та кількістю — це артикул + опис + символ
                        middle_parts = parts[1:pc_index - 1]
                        
                        # Видаляємо символ постачальника (RIL) перед кількістю
                        if middle_parts[-1].isupper() and len(middle_parts[-1]) == 3:
                            middle_parts = middle_parts[:-1]
                            
                        full_middle_text = " ".join(middle_parts)
                        
                        # Розділяємо за першим повноцінним словом з великої літери
                        match_desc_start = re.search(r'\b([A-Z][a-z]{2,})\b', full_middle_text)
                        if match_desc_start:
                            start_pos = match_desc_start.start()
                            article = full_middle_text[:start_pos].strip()
                            desc = full_middle_text[start_pos:].strip()
                        else:
                            article = middle_parts[0]
                            desc = " ".join(middle_parts[1:])
                            
                        article = article.replace(" ", "")
                        
                        extracted_rows.append({
                            "article_number": article,
                            "description": desc,
                            "quantity": int(quantity),
                            "price": float(price_unit.replace(',', '.')),
                            "alt_article_number": "",
                            "attached_invoice_number": ""
                        })
                    except Exception:
                        continue

    df = pd.DataFrame(extracted_rows)
    return df, doc_type, doc_number

if __name__ == "__main__":
    test_file_path = "test_credit_polcar.pdf" 
    
    print(f"Executing local test for file: {test_file_path}")
    try:
        result_df, dtype, dnum = extract_polcar_data(test_file_path)
        print(f"Document Type: {dtype}")
        print(f"Document Number: {dnum}")
        print(f"Total rows found: {len(result_df)}")
        print("\nFirst 3 rows preview:")
        print(result_df.head(3))
    except Exception as e:
        print(f"Error: {e}")
