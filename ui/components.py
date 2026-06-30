# ui/components.py
import streamlit as st
import pandas as pd
from core.engine import add_new_column, analyze_dataset

def render_quick_cleaning_tools(df_aktif):
    """Menampilkan alat pembersih data (Ubah tipe, Hapus Null, Imputasi)."""
    st.subheader("🛠️ Quick Data Cleaning Tools")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("**1. Ubah Tipe Data**")
        kolom_target = st.selectbox("Pilih Kolom:", df_aktif.columns, key="dt_col")
        tipe_baru = st.selectbox("Ubah Ke Tipe:", ["int64", "float64", "object", "datetime64[ns]"], key="dt_type")
        
        if st.button("Ubah Tipe", type="secondary"):
            try:
                df_aktif[kolom_target] = df_aktif[kolom_target].astype(tipe_baru)
                st.success(f"Kolom {kolom_target} diubah ke {tipe_baru}!")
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
            st.success(f"Nilai kosong di {kolom_null} diisi dengan {metode_isi}!")
            st.rerun()


def render_structural_tools(df_aktif, active_dataset_name):
    """Menampilkan alat manajemen kolom (Hapus, Rename, Export, Tambah Kolom)."""
    st.write("---")
    col4, col5, col6 = st.columns(3)

    with col4:
        st.write("**4. Hapus Kolom (Drop Column)**")
        kolom_hapus = st.selectbox("Pilih Kolom yang Akan Dihapus:", df_aktif.columns, key="drop_col")
        konfirmasi_hapus = st.checkbox("Saya yakin ingin menghapus kolom ini", key="conf_drop")
        
        if st.button("🔥 Hapus Kolom"):
            if konfirmasi_hapus:
                df_aktif.drop(columns=[kolom_hapus], inplace=True)
                st.success(f"Kolom `{kolom_hapus}` dihapus!")
                st.rerun()
            else:
                st.warning("Centang konfirmasi dahulu.")

    with col5:
        st.write("**5. Ubah Nama Kolom (Rename)**")
        kolom_lama = st.selectbox("Pilih Kolom Lama:", df_aktif.columns, key="rename_old")
        nama_baru = st.text_input("Masukkan Nama Baru:", key="rename_new")
        if st.button("📝 Ubah Nama"):
            if nama_baru.strip() != "":
                df_aktif.rename(columns={kolom_lama: nama_baru}, inplace=True)
                st.success(f"Kolom diganti menjadi `{nama_baru}`!")
                st.rerun()

    with col6:
        st.write("**6. Export / Unduh Dataset**")
        csv_data = df_aktif.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download CSV Terbaru",
            data=csv_data,
            file_name=f"cleaned_{active_dataset_name}",
            mime="text/csv",
            use_container_width=True
        )

    st.write("---")
    col7, col8 = st.columns(2)

    with col7:
        st.write("**7. Tambah Kolom Baru (Add Column)**")
        nama_kolom_baru = st.text_input("Nama Kolom Baru:", key="add_col_name")
        opsi_nilai_awal = st.selectbox("Isi Nilai Awal Dengan:", ["Nilai Kosong (NaN)", "Teks Kosong (String Kosong)", "Angka Nol (0)", "Kustom Teks/Angka"], key="add_col_val_type")
        
        nilai_kustom = ""
        if opsi_nilai_awal == "Kustom Teks/Angka":
            nilai_kustom = st.text_input("Masukkan Nilai Kustom Anda:", key="add_col_custom_val")

        if st.button("➕ Tambah Kolom Baru"):
            if nama_kolom_baru.strip() == "":
                st.error("Nama kolom tidak boleh kosong!")
            elif nama_kolom_baru in df_aktif.columns:
                st.error("Kolom sudah ada!")
            else:
                df_diperbarui = add_new_column(df_aktif, nama_kolom_baru, opsi_nilai_awal, nilai_kustom)
                st.session_state.datasets[active_dataset_name] = df_diperbarui
                st.success(f"Kolom `{nama_kolom_baru}` ditambahkan!")
                st.rerun()

    with col8:
        st.write("**📊 Ringkasan Ukuran Dataset Saat Ini**")
        st.info(f"- **Jumlah Baris:** {df_aktif.shape[0]} Baris\n- **Jumlah Kolom:** {df_aktif.shape[1]} Kolom")

def render_smart_suggestions(df_aktif):
    """Menampilkan rekomendasi pintar berdasarkan hasil analisa dataset."""
    st.subheader("💡 Smart Suggestions (Asisten Detektif Data)")
    
    # Jalankan scanner data
    daftar_saran = analyze_dataset(df_aktif)
    
    if not daftar_saran:
        st.success("🎉 Bagus! Detektif data tidak menemukan masalah kritis di dataset kamu saat ini.")
        return

    st.caption(f"Ditemukan {len(daftar_saran)} rekomendasi optimasi untuk dataset ini:")
    
    # Looping setiap saran yang ditemukan
    for saran in daftar_saran:
        # Tentukan warna kotak berdasarkan tipenya (warning = kemerahan/kuning, info = biru)
        if saran["tipe"] == "warning":
            box = st.error
        else:
            box = st.info
            
        # Tampilkan pesan rekomendasi
        box(saran["pesan"])
        
        # Sediakan tombol aksi cepat di bawah pesannya agar user bisa langsung eksekusi!
        col_btn, _ = st.columns([1, 4])
        with col_btn:
            if saran["aksi_cepat"] == "to_date":
                if st.button("⚡ Ubah ke Datetime", key=saran["id"]):
                    df_aktif[saran["kolom"]] = pd.to_datetime(df_aktif[saran["kolom"]], errors='coerce')
                    st.success(f"Kolom `{saran["kolom"]}` berhasil diubah ke Datetime!")
                    st.rerun()
                    
            elif saran["aksi_cepat"] == "drop_col":
                if st.button("🔥 Hapus Kolom Ini", key=saran["id"]):
                    df_aktif.drop(columns=[saran["kolom"]], inplace=True)
                    st.success(f"Kolom `{saran["kolom"]}` berhasil dihapus!")
                    st.rerun()
                    
            elif saran["aksi_cepat"] == "fillna":
                if st.button("🔧 Isi dengan Rata-rata", key=saran["id"]):
                    # Hanya isi jika kolomnya numerik, jika teks isi dengan string kosong/modus
                    if df_aktif[saran["kolom"]].dtype in ['int64', 'float64']:
                        nilai_mean = df_aktif[saran["kolom"]].mean()
                        df_aktif[saran["kolom"]].fillna(nilai_mean, inplace=True)
                    else:
                        nilai_mode = df_aktif[saran["kolom"]].mode()[0]
                        df_aktif[saran["kolom"]].fillna(nilai_mode, inplace=True)
                    st.success(f"Nilai kosong di `{saran["kolom"]}` berhasil ditangani!")
                    st.rerun()

