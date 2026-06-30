# app.py
import streamlit as st
import pandas as pd
from core.engine import execute_pql
from ui.components import render_quick_cleaning_tools, render_structural_tools, render_smart_suggestions

# Config Halaman
st.set_page_config(page_title="PanAdmin", layout="wide", page_icon="📊")

# Init State
if "datasets" not in st.session_state:
    st.session_state.datasets = {}

# --- SIDEBAR NAVIGATOR ---
with st.sidebar:
    st.title("📁 PanAdmin")
    uploaded_file = st.file_uploader("Upload CSV Baru", type=["csv"])
    if uploaded_file and uploaded_file.name not in st.session_state.datasets:
        st.session_state.datasets[uploaded_file.name] = pd.read_csv(uploaded_file)
        st.success(f"Loaded {uploaded_file.name}!")
        
    st.write("---")
    active_dataset_name = st.selectbox("Pilih Dataset Aktif:", options=list(st.session_state.datasets.keys())) if st.session_state.datasets else None

# --- PANEL UTAMA ---
if active_dataset_name:
    df_aktif = st.session_state.datasets[active_dataset_name]
    st.header(f"🗂️ Dataset: `{active_dataset_name}`")
    
    render_smart_suggestions(df_aktif)
    st.write("---") # Beri garis pembatas ke area Tab bawah
    
    tab_browse, tab_structure, tab_query = st.tabs(["🔍 Browse Data", "📋 Structure", "💻 PQL Query Console"])
    
    # TAB 1: BROWSE DATA
    with tab_browse:
        edited_df = st.data_editor(df_aktif, num_rows="dynamic", use_container_width=True, key=f"ed_{active_dataset_name}")
        if st.button("Simpan Perubahan Tabel"):
            st.session_state.datasets[active_dataset_name] = edited_df
            st.success("Perubahan disimpan!")
            st.rerun()
            
    # TAB 2: STRUCTURE & TOOLS
    with tab_structure:
        st.subheader("Informasi Kolom dan Tipe Data")
        
        # Membuat representasi df.info() dalam bentuk tabel bersih
        info_df = pd.DataFrame({
            "Kolom": df_aktif.columns,
            "Tipe Data": [str(dtype) for dtype in df_aktif.dtypes],
            "Data Terisi (Non-Null)": df_aktif.notnull().sum().values,
            "Data Kosong (Null)": df_aktif.isnull().sum().values
        })
        st.table(info_df)
        
        st.subheader("Statistik Deskriptif")
        st.dataframe(df_aktif.describe(), use_container_width=True)
        # Tampilkan Tools UI yang diimport dari ui/components.py
        render_quick_cleaning_tools(df_aktif)
        render_structural_tools(df_aktif, active_dataset_name)

    # TAB 3: QUERY CONSOLE
    with tab_query:
        st.subheader("💻 Pandas Query Language (PQL) Console")
        
        # Dokumentasi mini untuk user di dalam dashboard
        with st.expander("📖 Lihat Panduan Sintaks PQL"):
            st.markdown("""
            **Format Perintah Terstruktur:**
            * `GET *` atau `GET ALL` -> Mengambil semua data.
            * `GET nama, nilai_ujian WHERE umur > 17` -> Memfilter kolom dan kondisi spesifik.
            * `GET * WHERE kota_asal == 'Bandung' AND nilai_ujian > 80` -> Multi kondisi (Gunakan `==` untuk teks).
            * `DELETE WHERE nilai_ujian < 60` -> Menghapus langsung dari database memori.
            """)
        
        # Input tempat mengetik query
        query_input = st.text_area(
            "Masukkan Query PQL:", 
            placeholder="Contoh: GET nama, nilai_ujian WHERE umur >= 18 AND kota_asal == 'Bandung'",
            height=100,
            key="pql_input_box"
        )
        
        col_run, _ = st.columns([1, 5])
        with col_run:
            jalankan_btn = st.button("▶️ Jalankan Query", type="primary", use_container_width=True)
            
        if jalankan_btn:
            if query_input.strip() == "":
                st.warning("Query tidak boleh kosong.")
            else:
                # Panggil fungsi parser kita
                df_hasil, pesan = execute_pql(query_input, df_aktif)
                
                if df_hasil is not None:
                    st.success(pesan)
                    
                    # Jika perintahnya DELETE, kita update state dataset utama karena struktur data berubah permanen
                    if query_input.upper().startswith("DELETE"):
                        st.session_state.datasets[active_dataset_name] = df_hasil
                        st.write("Sisa data saat ini:")
                        st.dataframe(df_hasil, use_container_width=True)
                    else:
                        # Jika cuma GET, kita hanya menampilkan hasilnya di layar (tidak mengubah data asli)
                        st.write("Hasil Query:")
                        st.dataframe(df_hasil, use_container_width=True)
                else:
                    st.error(pesan)
else:
    st.info("Silakan unggah file CSV di sidebar terlebih dahulu.")