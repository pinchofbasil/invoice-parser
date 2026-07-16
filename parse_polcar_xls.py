import pandas as pd
import re

def extract_polcar_xls_data(file_path):
    """
    Universally parses Polcar Invoice XLS files using strictly typed row indexing
    and explicit xlrd engine to ensure stability under Streamlit.
    """
    df = pd.read_excel(file_path, header=None, engine='xlrd')
    
    invoice_number = "UNKNOWN"
    extracted_rows = []
    is_additional_section = False
    
    # 1. Пошук номера інвойсу у перших 5 рядках сторінки
    for index, row in df.iloc[:5].iterrows():
        row_text = " ".join(row.dropna().astype(str).tolist())
        inv_match = re.search(r'(\d+/[A-Za-z0-9\/]+)', row_text)
        if inv_match:
            invoice_number = inv_match.group(1).strip()
            break

    # 2. Збір позицій починаючи з індексу 45
    for index, row in df.iloc[45:].iterrows():
        pos_val = str(row[0]).strip() if pd.notna(row[0]) else ""
        
        row_text_full = " ".join(row.dropna().astype(str).tolist())
        if "Additional items for invoice" in row_text_full:
            is_additional_section = True
            continue
            
        if "Total:" in pos_val or "Total weight" in pos_val:
            break
            
        pos_clean = re.sub(r'[^\d]', '', pos_val)
        
        unit_val = str(row[26]).strip() if len(row) > 26 and pd.notna(row[26]) else ""
        has_qty_marker = any(m in unit_val.lower() for m in ["pc", "set", "pack"])
        
        is_valid_row = False
        if pos_clean and len(pos_val) < 5:
            is_valid_row = True
        elif is_additional_section and not pos_clean and has_qty_marker:
            is_valid_row = True
            
        if not is_valid_row:
            continue
            
        try:
            # --- ВАРІАНТ А: Обробка додаткових послуг з кінця файлу ---
            if is_additional_section:
                description = str(row[2]).strip()
                raw_qty = str(row[18]).strip()
                raw_price = str(row[29]).strip()
                
                # Безпечно витягуємо перше слово опису як артикул
                desc_words = description.split()
                article = desc_words[0].strip() if desc_words else "SERVICE"
                clean_desc = description.replace(article, "").replace("-", "").strip()
                if not clean_desc:
                    clean_desc = description
                
                qty_clean = int(float(raw_qty.replace(',', '.')))
                price_clean = float(raw_price.replace(',', '.'))
                
            # --- ВАРІАНТ Б: Обробка стандартних товарних рядків ---
            else:
                article = str(row[4]).strip()
                description = str(row[14]).strip()
                raw_price = str(row[28]).strip()
                raw_qty = str(row[33]).strip()
                
                qty_clean = int(re.sub(r'[^\d]', '', raw_qty))
                price_clean = float(raw_price.replace(',', '.'))
                
            extracted_rows.append({
                "article_number": article,
                "description": description,
                "quantity": qty_clean,
                "price": price_clean,
                "alt_article_number": "",
                "attached_invoice_number": ""
            })
        except Exception:
            continue
            
    df_result = pd.DataFrame(extracted_rows)
    return df_result, invoice_number
