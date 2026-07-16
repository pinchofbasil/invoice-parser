import pdfplumber
import pandas as pd
import re

def extract_k2_data(pdf_file):
    """
    Parses K2 (Melle) KSeF structural invoices across ALL pages.
    Dynamically stitches split thousands strictly in the quantity field before 'SZ'.
    """
    doc_type = "K2INV"
    doc_number = "UNKNOWN"
    extracted_rows = []
    
    # Список технічних слів, які ми відсікаємо з опису
    TRASH_WORDS = ["no.", "item", "service", "name", "quantity", "unit", "measure", "price", "net", "(net)", "vat", "rate", "sale", "value", "exchange", "index", "gtu", "wdt"]
    
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text: continue
            
            raw_lines = text.split('\n')
            
            for line in raw_lines:
                line = line.strip()
                if not line: continue
                
                # Пошук номера інвойсу
                if "Invoice number" in line:
                    inv_match = re.search(r'(\d+/FV/\d+)', line)
                    if inv_match: doc_number = inv_match.group(1).strip()
                
                if "/" in line and len(line) < 30 and ("FV" in line or "E-FV" in line):
                    doc_number = line.strip()

                # Перевіряємо наявність головного якоря рядка
                if "SZ" in line:
                    # ЮВЕЛІРНЕ ЗШИВАННЯ: Склеюємо пробіл у тисячах строго перед словом SZ
                    line = re.sub(r'(\b\d{1,2})\s+(\d{3})\s+SZ\b', r'\1\2 SZ', line)

                    parts = line.split()
                    if not parts or len(parts) < 3: continue
                    
                    if "SZ" in parts:
                        unit_idx = parts.index("SZ")
                        
                        # БЕЗПЕЧНА ПЕРЕВІРКА: Номер позиції — це перше слово рядка
                        first_word = str(parts[0]).strip()
                        # Якщо перше слово не є числовим номером позиції, пропускаємо ряд
                        if not first_word.isdigit():
                            continue
                        
                        pos_num = int(first_word)
                        
                        try:
                            # Кількість зшита ідеально
                            quantity = int(parts[unit_idx - 1])
                            
                            # Ціна — елемент строго після 'SZ'
                            price_str = parts[unit_idx + 1]
                            price = float(price_str.replace(',', '.'))
                            
                            # --- ВИДІЛЕННЯ АРТИКУЛУ (КОЛОНКА INDEX) ---
                            article = "SERVICE"
                            for part in reversed(parts[unit_idx + 2:]):
                                part_str = str(part).strip()
                                part_clean = re.sub(r'[^\w\-]', '', part_str)
                                
                                # Безпечно перевіряємо регуляркою чистий текстовий рядок
                                if re.match(r'^[A-Z0-9\-]{3,}$', part_clean) and part_clean.lower() not in TRASH_WORDS:
                                    article = part_clean
                                    break
                            
                            # --- ВИДІЛЕННЯ ЧИСТОГО ОПИСУ ---
                            start_desc_idx = 1
                            inline_desc_parts = parts[start_desc_idx : unit_idx - 1]
                            
                            clean_words = []
                            for w in inline_desc_parts:
                                w_clean = re.sub(r'[^\w\s\.\-]', '', str(w))
                                if w_clean.lower() not in TRASH_WORDS and not w_clean.isdigit():
                                    clean_words.append(str(w))
                                    
                            description = " ".join(clean_words).strip()
                            if not description:
                                description = "K2 Auto Chemical Product"
                                
                            extracted_rows.append({
                                "article_number": article,
                                "description": description,
                                "quantity": quantity,
                                "price": price,
                                "alt_article_number": "",
                                "attached_invoice_number": ""
                            })
                            
                        except Exception:
                            continue

    df_result = pd.DataFrame(extracted_rows)
    if not df_result.empty:
        df_result = df_result.reset_index(drop=True)
        
    return df_result, doc_type, doc_number
