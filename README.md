# Sistem Parser dan Rekap Laporan Harian Micro Banking Cluster Bogor 2

## 1. Konteks dan Tujuan
Aplikasi ini merupakan *prototype support system* lokal berbasis web yang dirancang khusus untuk mempermudah dan mempercepat penyusunan rekap laporan harian di lingkungan **Micro Banking Cluster Bogor 2**.

Setiap hari, SGP (*Sales General Purpose*) dari unit-unit perbankan mengirimkan laporan harian melalui pesan teks dengan format yang beragam (nama unit berbeda, spasi dan istilah tidak konsisten, typos, urutan section bervariasi). Sistem ini membaca teks laporan tersebut, mengenali unit dan tanggal, mengekstraksi data angka numerik **Booking**, **Penagihan (Upgrade)**, dan **Visit Leads**, menghitung total secara otomatis, menyajikan pratinjau (*preview*) untuk dikonfirmasi pengguna, serta menyimpan hasil rekap ke database SQLite lokal.

---

## 2. Ruang Lingkup dan Batasan Sistem
- **Sistem Lokal Internal**: Hanya berjalan di komputer lokal (offline / intranet).
- **Non-Perbankan Core**: Sistem ini **bukan** aplikasi resmi PT Bank Mandiri (Persero) Tbk, **bukan** sistem keputusan kredit, dan **tidak terhubung** ke core banking, LOS Smile, atau API pihak ketiga.
- **Tampilan Sederhana**: Menggunakan antarmuka HTML5 + Bootstrap 5 standar tanpa animasi, tanpa dashboard kompleks, tanpa grafik, dan tanpa sistem login/role.
- **Penggunaan Data**: Hanya menggunakan data fiktif atau data yang telah disamarkan.

---

## 3. Fitur Ekspor Excel & Reset Rekap

1. **Unduh Excel (`.xlsx`)**:
   - Pengguna dapat mengunduh tabel rekapitulasi harian untuk tanggal yang dipilih dalam format Excel `.xlsx`.
   - File Excel mempertahankan struktur *grouped header*, latar warna penanda total cluster BOGOR 2, penyesuaian lebar kolom otomatis, dan nama file deskriptif (`Rekap_Laporan_Bogor2_YYYY-MM-DD.xlsx`).
2. **Reset Rekap Tanggal Ini**:
   - Pengguna dapat mereset/menghapus seluruh data laporan harian untuk tanggal terpilih dari database SQLite melalui satu tombol dengan dialog konfirmasi.
3. **Hapus Baris Laporan Unit**:
   - Tombol hapus (🗑️) di setiap baris unit yang sudah memiliki laporan untuk menghapus laporan unit tersebut secara spesifik.

---

## 4. Master Data Unit (7 Unit Micro Banking Bogor 2)
Sistem memiliki 7 master unit tetap dengan urutan tampilan resmi:
1. `13301A` — **Bogor Kapten Muslihat 1** (Alias: KM, Kapten Muslihat)
2. `13308A` — **Bogor Warung Jambu 1** (Alias: Jambu, Warung Jambu, WJ, Wr Jambu)
3. `13315A` — **Bogor Pasar Anyar 1** (Alias: Pasar Anyar, PA)
4. `13316A` — **Bogor Ciluar 1** (Alias: Ciluar, Ciluer, CL)
5. `13317A` — **Bogor Soleh Iskandar 1** (Alias: Soleh Iskandar, Sholeh Iskandar, SI)
6. `13382A` — **Bogor Bojong Gede 1** (Alias: Bojong Gede, Bojong, BG)
7. `13392A` — **Bogor Karadenan 1** (Alias: Karadenan, KR)

---

## 5. Cara Penggunaan Aplikasi

1. **Buka Halaman Utama** (`http://127.0.0.1:5000`).
2. **Tempel Laporan**: Copy-paste satu atau beberapa laporan teks ke dalam textarea **"Tempel Laporan"**.
3. **Proses Laporan**: Klik tombol **"Proses Laporan"**.
4. **Periksa Pratinjau (Preview)**:
   - Sistem memisahkan laporan per unit, mengenali nama unit & tanggal, serta mengisi angka Booking, Penagihan, dan Visit Leads.
   - Pengguna dapat mengoreksi nilai angka secara langsung jika diperlukan.
5. **Konfirmasi & Simpan**: Klik tombol **"Konfirmasi dan Simpan"**.
6. **Unduh Excel / Reset**:
   - Klik tombol **"📊 Unduh Excel (.xlsx)"** untuk mengunduh rekap ke file spreadsheet Excel.
   - Klik tombol **"🗑️ Reset Rekap Tanggal Ini"** untuk mereset seluruh data tanggal tersebut di database.

---

## 6. Jalankan Automated Testing

Untuk menjalankan 18 pengujian unit dan pengujian integrasi:
```bash
python -m pytest -v
```

---

## 7. Disclaimer
> **Prototype ini merupakan support system lokal untuk membantu penyusunan rekap laporan harian Micro Banking Cluster Bogor 2. Sistem tidak terhubung dengan core banking, LOS Smile, atau sistem pusat Bank Mandiri.**
