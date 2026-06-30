# core/engine.py
import re
import pandas as pd
import numpy as np

def execute_pql(query, df_aktif):
    """Menerjemahkan string PQL menjadi operasi Pandas."""
    query = query.strip()
    
    # 1. PARSER PERINTAH 'GET'
    if query.upper().startswith("GET"):
        pattern = r"GET\s+(.+?)(?:\s+WHERE\s+(.+))?$"
        match = re.match(pattern, query, re.IGNORECASE)
        
        if not match:
            return None, "❌ Error: Sintaks GET tidak valid. Format: GET kolom1, kolom2 WHERE kondisi"
        
        columns_str, condition = match.groups()
        df_result = df_aktif.copy()
        
        if condition:
            condition_clean = condition.replace(" AND ", " & ").replace(" OR ", " | ")
            try:
                df_result = df_result.query(condition_clean)
            except Exception as e:
                return None, f"❌ Error pada klausa WHERE: {str(e)}"
        
        if columns_str.strip() in ["*", "ALL"]:
            return df_result, "Berhasil mengeksekusi query GET."
        else:
            columns = [col.strip() for col in columns_str.split(",")]
            try:
                return df_result[columns], "Berhasil mengeksekusi query GET."
            except KeyError as e:
                return None, f"❌ Error: Kolom {str(e)} tidak ditemukan."

    # 2. PARSER PERINTAH 'DELETE'
    elif query.upper().startswith("DELETE"):
        pattern = r"DELETE\s+WHERE\s+(.+)$"
        match = re.match(pattern, query, re.IGNORECASE)
        
        if not match:
            return None, "❌ Error: Sintaks DELETE tidak valid. Format: DELETE WHERE kondisi"
        
        condition = match.group(1)
        condition_clean = condition.replace(" AND ", " & ").replace(" OR ", " | ")
        
        try:
            idx_to_drop = df_aktif.query(condition_clean).index
            df_aktif_baru = df_aktif.drop(index=idx_to_drop)
            return df_aktif_baru, f"🗑️ Berhasil menghapus {len(idx_to_drop)} baris data!"
        except Exception as e:
            return None, f"❌ Error pada klausa DELETE: {str(e)}"
            
    return None, "❌ Error: Perintah tidak dikenal. Gunakan 'GET' atau 'DELETE'."


def add_new_column(df, name, init_type, custom_val=""):
    """Menambahkan kolom baru ke dataframe berdasarkan opsi."""
    df_copy = df.copy()
    if init_type == "Nilai Kosong (NaN)":
        df_copy[name] = np.nan
    elif init_type == "Teks Kosong (String Kosong)":
        df_copy[name] = ""
    elif init_type == "Angka Nol (0)":
        df_copy[name] = 0
    else:
        df_copy[name] = custom_val
    return df_copy

# core/engine.py (Tambahkan di bagian paling bawah)

def analyze_dataset(df):
    """
    Memindai dataset secara otomatis untuk menemukan masalah (Null, Salah Tipe, Outlier)
    dan memberikan saran perbaikan yang siap dieksekusi.
    """
    suggestions = []
    
    if df is None or df.empty:
        return suggestions

    total_rows = len(df)

    for kolom in df.columns:
        # --- DETEKSI 1: Persentase Data Kosong (Null) yang Terlalu Tinggi ---
        null_count = df[kolom].isnull().sum()
        null_percentage = (null_count / total_rows) * 100
        
        if null_percentage > 50:
            suggestions.append({
                "id": f"drop_null_col_{kolom}",
                "tipe": "warning",
                "kolom": kolom,
                "pesan": f"Kolom `{kolom}` memiliki data kosong sebesar **{null_percentage:.1f}%** ({null_count} baris). Disarankan untuk menghapus kolom ini karena terlalu banyak data yang hilang.",
                "aksi_cepat": "drop_col"
            })
        elif null_count > 0:
            suggestions.append({
                "id": f"fillna_col_{kolom}",
                "tipe": "info",
                "kolom": kolom,
                "pesan": f"Ditemukan **{null_count} nilai kosong** di kolom `{kolom}`. Kamu bisa mengisinya dengan nilai rata-rata (Mean) atau menghapus baris yang kosong.",
                "aksi_cepat": "fillna"
            })

        # --- DETEKSI 2: Kolom Tanggal yang Masih Bertipe Teks (Object) ---
        if df[kolom].dtype == 'object':
            # Ambil sampel data yang tidak null, hapus spasi
            sample_data = df[kolom].dropna().astype(str).str.strip()
            if not sample_data.empty:
                # Regex sederhana untuk mendeteksi format tanggal populer (YYYY-MM-DD atau DD-MM-YYYY)
                date_pattern = r'^\d{4}-\d{2}-\d{2}$|^\d{2}-\d{2}-\d{4}$'
                # Cek apakah sebagian besar sampel cocok dengan pola tanggal
                match_count = sample_data.str.match(date_pattern).sum()
                if match_count / len(sample_data) > 0.7:  # Jika >70% datanya mirip tanggal
                    suggestions.append({
                        "id": f"convert_date_{kolom}",
                        "tipe": "info",
                        "kolom": kolom,
                        "pesan": f"Kolom `{kolom}` tampaknya berisi data **Tanggal**, tetapi tipenya saat ini masih teks (`object`). Disarankan mengubahnya ke tipe `datetime64[ns]` agar bisa dianalisis berdasarkan waktu.",
                        "aksi_cepat": "to_date"
                    })

        # --- DETEKSI 3: Nilai Janggal / Pencilan (Outlier) pada Kolom Angka ---
        if df[kolom].dtype in ['int64', 'float64']:
            # Bersihkan dari null sementara untuk kalkulasi statistik
            clean_col = df[kolom].dropna()
            if len(clean_col) > 3: # Minimal ada beberapa data
                q1 = clean_col.quantile(0.25)
                q3 = clean_col.quantile(0.75)
                iqr = q3 - q1
                batas_bawah = q1 - 1.5 * iqr
                batas_atas = q3 + 1.5 * iqr
                
                # Cari baris yang di luar batas IQR (pencilan)
                outliers = clean_col[(clean_col < batas_bawah) | (clean_col > batas_atas)]
                if not outliers.empty:
                    suggestions.append({
                        "id": f"outlier_{kolom}",
                        "tipe": "warning",
                        "kolom": kolom,
                        "pesan": f"Ditemukan **{len(outliers)} nilai janggal (outlier)** pada kolom angka `{kolom}` (Contoh nilai: {list(outliers.head(2).values)}). Pastikan data ini bukan karena salah ketik.",
                        "aksi_cepat": "outlier_view"
                    })
                    
    return suggestions