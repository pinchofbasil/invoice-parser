import pdfplumber
import pandas as pd
import re

def extract_vanking_data(pdf_file):
    """
    Parses VanKing Credit Notes using strict prefix-length relative separation.
    Perfectly splits complex SKUs like 'FEB 24122' and single SKUs like 'FT10284'.
    """
    doc_type = "VanKingCred"
    doc_number = "UNKNOWN"
    attached_invoice = "UNKNOWN"
    
    before_qtys = {}
    extracted_rows = []
    current_section = None
    
    # Карти для накопичення даних
    articles_map = {}
    descriptions_map = {}
    prices_map = {}
    
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text: continue
            
            raw_lines = text.split('\n')
            
            # --- КРОК 1: АНАЛІЗ ТЕКСТОВОГО ПОТОКУ ТА ТОЧНА СЕПАРАЦІЯ ---
            for idx, line in enumerate(raw_lines):
                line = line.strip()
                if not line: continue
                
                # Метадані
                if "Credit note no" in line:
                    match_doc = re.search(r'Credit note no\s+([^\s]+)', line)
                    if match_doc: doc_number = match_doc.group(1).strip()
                elif "being corrected :" in line:
                    match_inv = re.search(r'being corrected\s*:\s*([^\s]+)', line)
                    if match_inv: attached_invoice = match_inv.group(1).strip()
                
                if "Before credit note :" in line:
                    current_section = "BEFORE"
                    continue
                elif "After credit note :" in line:
                    current_section = "AFTER"
                    continue
                elif "Kwota zmniejszenia" in line or "SPLIT PAYMENT" in line:
                    current_section = None
                
                if current_section in ["BEFORE", "AFTER"]:
                    parts = line.split()
                    if not parts: continue
                    
                    # Шукаємо якір кількості
                    unit_idx = -1
                    for i, part in enumerate(parts):
                        if "pcs" in part or "set" in part:
                            unit_idx = i
                            break
                            
                    if unit_idx == -1: continue
                    
                    # Перевіряємо номер позиції на початку рядка
                    pos_match = re.match(r'^(\d+)', parts[0])
                    if not pos_match: continue
                    pos_num = int(pos_match.group(1))
                    
                    try:
                        price = float(parts[unit_idx + 1].replace(',', '.'))
                        prices_map[pos_num] = price
                        
                        qty = int(parts[unit_idx - 1])
                        if current_section == "BEFORE":
                            before_qtys[pos_num] = qty
                    except Exception:
                        pass

                    # --- ЗАЛІЗОБЕТОННЕ РОЗДІЛЕННЯ ЗА ПРАВИЛОМ ЦИФРОВОГО ХВОСТА ---
                    # Очищаємо перше слово від номера позиції, якщо вони злилися (наприклад, '1FT52036' -> 'FT52036')
                    start_word = parts[0][len(str(pos_num)):].strip()
                    
                    zone_parts = []
                    if start_word:
                        zone_parts.append(start_word)
                    zone_parts.extend(parts[1:unit_idx - 1])
                    
                    if zone_parts:
                        # Універсальний лічильник слів для артикулу:
                        sku_words = 1
                        
                        # Перевіряємо Варіант 1: якщо перше слово суто літерне (наприклад, 'FEB' або 'MAN'),
                        # а друге слово містить цифри (наприклад, '24122' або 'PU') — тоді це двокомпонентний артикул!
                        if len(zone_parts) > 1:
                            first_is_pure_alpha = zone_parts[0].isalpha() and len(zone_parts[0]) <= 4
                            second_has_digits = any(c.isdigit() for c in zone_parts[1]) or len(zone_parts[1]) <= 3 or zone_parts[1] == "z"
                            
                            if first_is_pure_alpha and second_has_digits:
                                sku_words = 2
                                # Спеціальний захист для супер-довгих кодів як 'MAN PU 9009 z KIT'
                                if len(zone_parts) > 2 and (zone_parts[2].isdigit() or len(zone_parts[2]) <= 4):
                                    sku_words = 3
                                    if len(zone_parts) > 3 and (zone_parts[3] == "z" or zone_parts[3] == "KIT" or zone_parts[3].isdigit()):
                                        sku_words = len(zone_parts) if "FILTER" not in zone_parts and "MOUNT" not in zone_parts else zone_parts.index("FUEL") if "FUEL" in zone_parts else 4

                        # Збираємо чистий артикул та чистий інлайн опис
                        article = " ".join(zone_parts[:sku_words]).strip()
                        inline_desc = " ".join(zone_parts[sku_words:]).strip()
                        
                        articles_map[pos_num] = article
                        
                        # Збираємо багатоповерховий опис (вгору, поточний рядок, вниз)
                        desc_accumulated = []
                        if idx > 0:
                            prev = raw_lines[idx - 1].strip()
                            if not prev.startswith("#") and "credit note" not in prev.lower() and not any(m in prev for m in ["pcs", "set", "EUR"]):
                                desc_accumulated.append(prev)
                                
                        if inline_desc:
                            desc_accumulated.append(inline_desc)
                            
                        if idx + 1 < len(raw_lines):
                            nxt = raw_lines[idx + 1].strip()
                            if nxt and not any(m in nxt for m in ["pcs", "set", "EUR"]) and "after" not in nxt.lower() and "kwota" not in nxt.lower():
                                desc_accumulated.append(nxt.replace("Return", "").strip())
                                
                        descriptions_map[pos_num] = " ".join(desc_accumulated).replace("Return", "").strip()

            # --- КРОК 2: РОЗРАХУНОК КІЛЬКОСТЕЙ ПОВЕРНЕННЯ ---
            current_section = None
            for idx, line in enumerate(raw_lines):
                line = line.strip()
                if "Before credit note :" in line:
                    current_section = "BEFORE"
                    continue
                elif "After credit note :" in line:
                    current_section = "AFTER"
                    continue
                elif "Kwota zmniejszenia" in line or "SPLIT PAYMENT" in line:
                    current_section = None
                    
                if current_section in ["BEFORE", "AFTER"]:
                    parts = line.split()
                    if not parts: continue
                    
                    unit_idx = -1
                    for i, part in enumerate(parts):
                        if "pcs" in part or "set" in part:
                            unit_idx = i
                            break
                    if unit_idx == -1: continue
                    
                    pos_match = re.match(r'^(\d+)', parts[0])
                    if not pos_match: continue
                    pos_num = int(pos_match.group(1))
                    
                    try:
                        qty = int(parts[unit_idx - 1])
                        
                        if current_section == "AFTER":
                            qty_before = before_qtys.get(pos_num, qty)
                            returned_qty = qty_before - qty
                            
                            if returned_qty > 0:
                                extracted_rows.append({
                                    "article_number": articles_map.get(pos_num, "UNKNOWN"),
                                    "description": descriptions_map.get(pos_num, "Spare Part"),
                                    "quantity": returned_qty,
                                    "price": prices_map.get(pos_num, 0.0),
                                    "alt_article_number": "",
                                    "attached_invoice_number": attached_invoice
                                })
                    except Exception:
                        continue

    df_result = pd.DataFrame(extracted_rows)
    if not df_result.empty:
        df_result = df_result.drop_duplicates(subset=["article_number", "price", "quantity"])
    return df_result, doc_type, doc_number
