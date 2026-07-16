# 📄 Automated Invoice Parser

A modular web application designed to parse and standardize invoices (PDF, CSV, XLSX) from ~25 different providers into a single unified CSV format.

## 🛠️ Tech Stack
- **OS:** macOS (M1)
- **Language:** Python 3.14.5 (inside `venv` virtual environment)
- **UI Framework:** Streamlit
- **Core Libraries:** pandas, pdfplumber

## 📋 Mandatory Output CSV Structure
Every generated CSV file must strictly contain the following 6 columns:
1. `article_number` — product SKU / part number
2. `description` — item description / name
3. `quantity` — units count
4. `price` — unit price
5. `alt_article_number` — alternative SKU (mostly empty)
6. `attached_invoice_number` — linked invoice reference (mostly empty)

## 🚀 How to Run Locally
1. Open your terminal in the project root folder.
2. Activate the virtual environment: `source venv/bin/activate`
3. Launch the app: `streamlit run app.py`
