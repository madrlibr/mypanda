import streamlit as st
import pandas as pd
import re

def execute_pql(query, df_aktif):
    """
    Fungsi untuk menerjemahkan sintaks PQL menjadi operasi Pandas.
    Mendukung:
    - GET [kolom/*] WHERE [kondisi]
    - DELETE WHERE [kondisi]
    """
    query = query.strip()
    
    # --- 1. PARSER UNTUK PERINTAH 'GET' ---
    if query.upper().startswith("GET"):
        # Pattern regex untuk menangkap kolom dan kondisi WHERE (opsional)
        pattern = r"GET\s+(.+?)(?:\s+WHERE\s+(.+))?$"
        match = re.match(pattern, query, re.IGNORECASE)
        
        if not match:
            return None, "❌ Error: Sintaks GET tidak valid. Gunakan format: GET kolom1, kolom2 WHERE kondisi"
        
        columns_str, condition = match.groups()
        df_result = df_aktif.copy()
        
        # Eksekusi Klausa WHERE (Filter Baris) jika ada
        if condition:
            # Ubah logika SQL (AND, OR) menjadi sintaks yang dipahami pandas.query()
            condition_clean = condition.replace(" AND ", " & ").replace(" OR ", " | ")
            try:
                df_result = df_result.query(condition_clean)
            except Exception as e:
                return None, f"❌ Error pada klausa WHERE: {str(e)}"
        
        # Eksekusi Pemilihan Kolom
        if columns_str.strip() == "*" or columns_str.strip().upper() == "ALL":
            return df_result, "Berhasil mengeksekusi query GET."
        else:
            columns = [col.strip() for col in columns_str.split(",")]
            try:
                return df_result[columns], "Berhasil mengeksekusi query GET."
            except KeyError as e:
                return None, f"❌ Error: Kolom {str(e)} tidak ditemukan di dataset."

    # --- 2. PARSER UNTUK PERINTAH 'DELETE' ---
    elif query.upper().startswith("DELETE"):
        pattern = r"DELETE\s+WHERE\s+(.+)$"
        match = re.match(pattern, query, re.IGNORECASE)
        
        if not match:
            return None, "❌ Error: Sintaks DELETE tidak valid. Gunakan format: DELETE WHERE kondisi"
        
        condition = match.group(1)
        condition_clean = condition.replace(" AND ", " & ").replace(" OR ", " | ")
        
        try:
            # Di pandas, mendelete baris dengan kondisi tertentu sama dengan
            # mengambil data yang TIDAK memenuhi kondisi tersebut (kebalikannya / inversi ~)
            # Namun agar aman dengan pandas .query(), kita ambil indeks data yang memenuhi syarat, lalu drop.
            idx_to_drop = df_aktif.query(condition_clean).index
            df_aktif.drop(index=idx_to_drop, inplace=True)
            return df_aktif, f"🗑️ Berhasil menghapus {len(idx_to_drop)} baris data dari dataset aktif!"
        except Exception as e:
            return None, f"❌ Error pada klausa DELETE WHERE: {str(e)}"
            
    else:
        return None, "❌ Error: Perintah tidak dikenal. Gunakan perintah awal 'GET' atau 'DELETE'."
    

# 1. KONFIGURASI HALAMAN (Set tema ke wide/lebar agar mirip dashboard)
st.set_page_config(page_title="PanAdmin - Dataset Manager", layout="wide", page_icon="📊")

# Minimalist custom CSS untuk nuansa sedikit dark/modern jika diinginkan
st.markdown("""
    <style>
    .block-container { padding-top: 2rem; }
    stTabs [data-baseweb="tab-list"] { gap: 10px; }
    stTabs [data-baseweb="tab"] {
        padding: 8px 16px;
        border-radius: 4px;
    }
    </style>
""", unsafe_allow_html=True)

# 2. INISIALISASI SESSION STATE (Memori Penyimpanan Dataset)
if "datasets" not in st.session_state:
    st.session_state.datasets = {}  # Format: {"nama_file.csv": df}

# --- SIDEBAR: MANAGEMENT DATASET (Mirip daftar tabel di phpMyAdmin) ---
with st.sidebar:
    st.title("📁 PanAdmin")
    st.subheader("Database/Dataset Navigator")
    
    # Fitur Unggah File
    uploaded_file = st.file_uploader("Upload CSV Baru", type=["csv"])
    if uploaded_file is not None:
        # Masukkan ke session state jika belum ada
        if uploaded_file.name not in st.session_state.datasets:
            st.session_state.datasets[uploaded_file.name] = pd.read_csv(uploaded_file)
            st.success(f"Berhasil memuat {uploaded_file.name}!")

    st.write("---")
    
    # Pilih Dataset yang ingin dikelola
    if st.session_state.datasets:
        active_dataset_name = st.selectbox(
            "Pilih Dataset Aktif:", 
            options=list(st.session_state.datasets.keys())
        )
        df_aktif = st.session_state.datasets[active_dataset_name]
    else:
        active_dataset_name = None
        df_aktif = None
        st.info("Silakan upload file CSV terlebih dahulu melalui sidebar.")

# --- PANEL UTAMA: OPERASI DATASET ---
if df_aktif is not None:
    st.header(f"🗂️ Dataset: `{active_dataset_name}`")
    
    # Membuat 3 Tab Utama ala phpMyAdmin
    tab_browse, tab_structure, tab_query, tab_tools = st.tabs(["🔍 Browse Data", "📋 Structure / Info", "💻 PQL Query Box", "✏️ Tools"])
    
    # --- TAB 1: BROWSE (Klik-klik untuk edit/hapus data) ---
    with tab_browse:
        st.subheader("Data Editor (Tinggal Klik untuk Mengubah Sel)")
        
        # Menggunakan data_editor agar user bisa edit langsung ala spreadsheet
        edited_df = st.data_editor(
            df_aktif, 
            num_rows="dynamic", # Memungkinkan user tambah/hapus baris
            use_container_width=True,
            key=f"editor_{active_dataset_name}"
        )
        
        # Tombol untuk menyimpan perubahan ke memori
        if st.button("Simpan Perubahan Struktur Data"):
            st.session_state.datasets[active_dataset_name] = edited_df
            st.success("Perubahan data berhasil disimpan ke memori!")
            st.rerun()

    # --- TAB 2: STRUCTURE (Melihat skema dan tipe data) ---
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

    # --- TAB 3: QUERY BOX (Fitur Custom Query Language Kamu) ---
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

    with tab_tools:
        st.subheader("🛠️ Quick Data Cleaning Tools")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.write("**1. Ubah Tipe Data**")
            kolom_target = st.selectbox("Pilih Kolom:", df_aktif.columns, key="dt_col")
            tipe_baru = st.selectbox("Ubah Ke Tipe:", ["int64", "float64", "object", "datetime64[ns]"], key="dt_type")

            if st.button("Ubah Tipe", type="secondary"):
                try:
                    df_aktif[kolom_target] = df_aktif[kolom_target].astype(tipe_baru)
                    st.success(f"Kolom {kolom_target} berhasil diubah ke {tipe_baru}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal mengubah tipe: {e}")

        with col2:
            st.write("**2. Hapus Nilai Kosong**")
            opsi_hapus = st.radio("Metode Hapus:", ["Hapus Baris yang Kosong (Drop Rows)", "Hapus Kolom yang Kosong (Drop Cols)"])

            if st.button("Eksekusi Hapus Null"):
                if "Baris" in opsi_hapus:
                    df_aktif.dropna(axis=0, inplace=True)
                else:
                    df_aktif.dropna(axis=1, inplace=True)
                st.success("Nilai kosong berhasil dihapus!")
                st.rerun()

        with col3:
            st.write("**3. Isi Nilai Kosong (Imputasi)**")
            kolom_null = st.selectbox("Pilih Kolom:", df_aktif.columns, key="null_col")
            metode_isi = st.selectbox("Isi Menggunakan:", ["Mean (Rata-rata)", "Median (Nilai Tengah)", "Modus (Sering Muncul)"])

            if st.button("Isi Nilai Kosong"):
                if "Mean" in metode_isi:
                    nilai = df_aktif[kolom_null].mean()
                elif "Median" in metode_isi:
                    nilai = df_aktif[kolom_null].median()
                else:
                    nilai = df_aktif[kolom_null].mode()[0]

                df_aktif[kolom_null].fillna(nilai, inplace=True)
                st.success(f"Nilai kosong di {kolom_null} berhasil diisi dengan {metode_isi}!")
                st.rerun()

                # Sambungan tepat di bawah blok dengan col3:
        st.write("---") # Garis pembatas horizontal agar rapi
        col4, col5, col6 = st.columns(3)
        
        with col4:
            st.write("**4. Hapus Kolom (Drop Column)**")
            kolom_hapus = st.selectbox("Pilih Kolom yang Akan Dihapus:", df_aktif.columns, key="drop_col")
            
            # Konfirmasi kecil menggunakan checkbox agar tidak sengaja terhapus
            konfirmasi_hapus = st.checkbox("Saya yakin ingin menghapus kolom ini", key="conf_drop")
            
            if st.button("🔥 Hapus Kolom", type="secondary"):
                if konfirmasi_hapus:
                    df_aktif.drop(columns=[kolom_hapus], inplace=True)
                    st.success(f"Kolom `{kolom_hapus}` berhasil dihapus!")
                    st.rerun()
                else:
                    st.warning("Silakan centang kotak konfirmasi terlebih dahulu.")
        
        with col5:
            st.write("**5. Ubah Nama Kolom (Rename)**")
            kolom_lama = st.selectbox("Pilih Kolom Lama:", df_aktif.columns, key="rename_old")
            nama_baru = st.text_input("Masukkan Nama Baru:", placeholder="Contoh: total_harga", key="rename_new")
            
            if st.button("📝 Ubah Nama"):
                if nama_baru.strip() == "":
                    st.error("Nama baru tidak boleh kosong!")
                else:
                    df_aktif.rename(columns={kolom_lama: nama_baru}, inplace=True)
                    st.success(f"Kolom `{kolom_lama}` diganti menjadi `{nama_baru}`!")
                    st.rerun()
        
        with col6:
            st.write("**6. Export / Unduh Dataset**")
            st.write("Unduh dataset yang telah dimodifikasi kembali ke komputer kamu.")
            
            # Konversi dataframe aktif saat ini ke CSV string (tanpa index bawaan pandas)
            csv_data = df_aktif.to_csv(index=False).encode('utf-8')
            
            # Menggunakan komponen bawaan streamlit khusus unduh file
            st.download_button(
                label="📥 Download CSV Terbaru",
                data=csv_data,
                file_name=f"cleaned_{active_dataset_name if active_dataset_name else 'dataset.csv'}",
                mime="text/csv",
                use_container_width=True
            )

        # Sambungan tepat di bawah blok dengan col6:
        st.write("---") # Garis pembatas horizontal baru
        col7, col8 = st.columns(2) # Kita bagi 2 kolom saja agar input teksnya lebih luas

        with col7:
            st.write("**7. Tambah Kolom Baru (Add Column)**")

            # Input nama kolom baru
            nama_kolom_baru = st.text_input(
                "Nama Kolom Baru:", 
                placeholder="Contoh: status_kelulusan", 
                key="add_col_name"
            )

            # Pilih nilai default untuk mengisi kolom baru tersebut
            opsi_nilai_awal = st.selectbox(
                "Isi Nilai Awal Dengan:",
                ["Nilai Kosong (NaN)", "Teks Kosong (String Kosong)", "Angka Nol (0)", "Kustom Teks/Angka"],
                key="add_col_val_type"
            )

            # Jika user memilih kustom, munculkan input tambahan
            nilai_kustom = ""
            if opsi_nilai_awal == "Kustom Teks/Angka":
                nilai_kustom = st.text_input("Masukkan Nilai Kustom Anda:", key="add_col_custom_val")

            if st.button("➕ Tambah Kolom Baru", type="secondary"):
                if nama_kolom_baru.strip() == "":
                    st.error("Nama kolom baru tidak boleh kosong!")
                elif nama_kolom_baru in df_aktif.columns:
                    st.error(f"Kolom dengan nama `{nama_kolom_baru}` sudah ada di dataset!")
                else:
                    # Tentukan nilai awal berdasarkan pilihan user
                    if opsi_nilai_awal == "Nilai Kosong (NaN)":
                        import numpy as np
                        df_aktif[nama_kolom_baru] = np.nan
                    elif opsi_nilai_awal == "Teks Kosong (String Kosong)":
                        df_aktif[nama_kolom_baru] = ""
                    elif opsi_nilai_awal == "Angka Nol (0)":
                        df_aktif[nama_kolom_baru] = 0
                    else:
                        df_aktif[nama_kolom_baru] = nilai_kustom

                    st.success(f"Kolom baru `{nama_kolom_baru}` berhasil ditambahkan!")
                    st.rerun()

        with col8:
            # Space kosong ini bisa kita gunakan untuk dokumentasi singkat atau ringkasan ukuran dataset saat ini
            st.write("**📊 Ringkasan Ukuran Dataset Saat Ini**")
            st.info(f"""
            - **Jumlah Baris (Rows):** {df_aktif.shape[0]} Baris
            - **Jumlah Kolom (Columns):** {df_aktif.shape[1]} Kolom
            """)
            st.caption("Gunakan ringkasan ini untuk memantau perubahan dataset setiap kali kamu menambah/menghapus baris atau kolom.")