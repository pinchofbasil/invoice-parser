import streamlit as st
import pandas as pd
import re
from datetime import datetime
from parse_autodoc import extract_autodoc_data
from parse_polcar import extract_polcar_data
from parse_polcar_xls import extract_polcar_xls_data
from parse_vanking import extract_vanking_data
from parse_k2 import extract_k2_data

st.set_page_config(page_title="Invoice Standardizer", layout="wide")

st.title("📄 Automated Invoice Parser & Standardizer")
st.write("Upload a provider's invoice file (PDF or XLS) to parse and convert it into a standardized CSV.")

st.sidebar.header("Settings")
provider = st.sidebar.selectbox("Select Provider:", ["AUTODOC", "Polcar", "VanKing", "K2"])

uploaded_file = st.sidebar.file_uploader("Upload Invoice File", type=["pdf", "xls"])

if uploaded_file is not None:
    st.success(f"File '{uploaded_file.name}' successfully loaded!")
    
    with st.spinner("Processing file... Please wait."):
        try:
            final_df = None
            invoice_num = "UNKNOWN"
            doc_label = provider
            
            if provider == "AUTODOC":
                final_df, invoice_num = extract_autodoc_data(uploaded_file)
                doc_label = "AUTODOC"
                
            elif provider == "Polcar":
                if uploaded_file.name.lower().endswith('.xls'):
                    final_df, invoice_num = extract_polcar_xls_data(uploaded_file)
                    doc_label = "PolcarINV"
                else:
                    final_df, doc_type, invoice_num = extract_polcar_data(uploaded_file)
                    doc_label = doc_type
                    
            elif provider == "VanKing":
                final_df, doc_type, invoice_num = extract_vanking_data(uploaded_file)
                doc_label = doc_type
                
            elif provider == "K2":
                final_df, doc_type, invoice_num = extract_k2_data(uploaded_file)
                doc_label = doc_type
            
            if final_df is not None:
                current_date = datetime.now().strftime("%d%m")
                
                # ВИПРАВЛЕНО: Додано [0], щоб працювати з текстом, а не зі списком
                clean_invoice_display = invoice_num.split("Page")[0].strip()
                
                safe_invoice_num = re.sub(r'[\\/*?:"<>|]', "-", invoice_num)
                safe_invoice_num = safe_invoice_num.split("Page")[0].strip()
                
                generated_filename = f"{current_date}_{doc_label}_{safe_invoice_num}.csv"
                
                st.write(f"### Processed Data Summary ({doc_label})")
                col1, col2 = st.columns(2)
                col1.metric("Detected Document Number", clean_invoice_display)
                col2.metric("Total Items Found", len(final_df))
                
                st.dataframe(final_df, use_container_width=True)
                
                csv_data = final_df.to_csv(index=False).encode('utf-8')
                
                st.download_button(
                    label=f"📥 Download Standardized {doc_label} CSV",
                    data=csv_data,
                    file_name=generated_filename,
                    mime="text/csv"
                )
                
        except Exception as e:
            st.error(f"An error occurred during parsing: {e}")
else:
    st.info("Please upload an invoice file in the sidebar to begin.")

st.sidebar.markdown(
    """
    <style>
        
        .sidebar-footer {
            position: fixed;
            bottom: 15px;
            left: 20px;
            font-size: 13px;
            color: #7d7d7d;
            z-index: 999;
        }
        
        .sidebar-footer a {
            color: #ff4b4b;
            text-decoration: none;
            font-weight: 500;
            transition: color 0.2s ease-in-out;
        }
        
        .sidebar-footer a:hover {
            color: #ff7575;
            text-decoration: none;
        }
    </style>
    <div class="sidebar-footer">
        Created by: <a href="https://github.com/pinchofbasil" target="_blank">Ivanyshyn P.</a>
    </div>
    """,
    unsafe_allow_html=True
)

