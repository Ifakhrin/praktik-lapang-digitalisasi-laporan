# Diagram Flowchart & Alur Kerja Sistem Rekap Laporan Harian Bogor 2

Dokumen ini memuat diagram flowchart interaktif (Mermaid) dan penjelasan alur proses dari **Sistem Parser dan Rekap Laporan Harian Micro Banking Cluster Bogor 2**.

---

## 1. Flowchart Utama (User Journey & System Flow)

Diagram di bawah ini menggambarkan alur kerja end-to-end pengguna saat berinteraksi dengan aplikasi, mulai dari memasukkan teks laporan hingga menyimpan dan mengunduh rekap.

```mermaid
flowchart TD
    Start([🚀 Mulai]) --> InputPage[Buka Halaman Utama / Router GET '/']
    InputPage --> PasteText[User Menempelkan Teks Laporan & Tanggal Manual -Opsional-]
    PasteText --> ClickParse[Klik Tombol 'Proses Laporan' POST '/parse']
    
    ClickParse --> SplitBlocks[Splitting Teks Laporan per Block Unit]
    SplitBlocks --> ParseLoop[Loop Setiap Block Laporan]
    
    subgraph ParserEngine [⚡ Parser Engine Pipeline]
        ParseLoop --> DetectUnit[1. Deteksi Unit & Alias Code]
        DetectUnit --> DetectDate[2. Deteksi Tanggal Laporan]
        DetectDate --> ExtractBooking[3. Ekstraksi Nominal Booking KUM & KUR]
        ExtractBooking --> ExtractCollection[4. Ekstraksi Nominal Penagihan/Upgrade KUM & KUR]
        ExtractCollection --> ExtractLeads[5. Ekstraksi Jumlah Visit Leads KUM & KUR]
        ExtractLeads --> ExtractRestru[6. Ekstraksi Data Restrukturisasi]
        ExtractRestru --> ValidateStatus[7. Validasi & Penentuan Status SUKSES / PARSIAL / GAGAL]
    end

    ValidateStatus --> SaveSession[Simpan Hasil Parsing ke Session Preview]
    SaveSession --> DisplayPreview[Tampilkan Halaman Preview & Tabel Rekap]
    
    DisplayPreview --> Choice{Apakah User Memeriksa / Mengedit Preview?}
    Choice -- Ya, Ada Koreksi --> EditForm[Edit Angka / Tanggal / Restru pada Form Preview]
    EditForm --> ClickConfirm[Klik 'Konfirmasi dan Simpan' POST '/confirm']
    Choice -- Langsung Simpan --> ClickConfirm
    Choice -- Batal/Reset --> ClickReset[Klik 'Reset' / POST '/reset'] --> ClearSession[Hapus Data Session Preview] --> InputPage

    ClickConfirm --> CheckErrors{Apakah Ada Data Unit Tidak Valid?}
    CheckErrors -- Ada Unit GAGAL --> FlashWarning[Tampilkan Notifikasi Warning/Danger]
    CheckErrors -- Valid --> SaveDB[Simpan / Update Record di Database SQLite]
    FlashWarning --> SaveDB
    
    SaveDB --> RecordRevision[Buat Catatan Audit Log / ReportRevision Jika Ada Perubahan]
    RecordRevision --> ClearPreviewSession[Hapus Preview Session]
    ClearPreviewSession --> ShowRecapPage[Redirect ke Halaman Rekap Harian GET '/recap/:date']
    
    ShowRecapPage --> RecapActions{Aksi yang Dipilih Pengguna}
    RecapActions -- Unduh Excel Tanggal Ini --> DownloadExcel[Generate & Download File Excel .xlsx]
    RecapActions -- Unduh Excel Semua Tanggal --> DownloadExcelAll[Generate & Download Excel All Dates .xlsx]
    RecapActions -- Salin Format WA --> CopyWA[Generate Teks Rekap Format WhatsApp]
    RecapActions -- Hapus Laporan 1 Unit --> DeleteSingle[Hapus Record Unit Spesifik dari DB]
    RecapActions -- Reset Rekap Tanggal Ini --> DeleteAllDate[Hapus Semua Record Tanggal Ini dari DB]
    
    DownloadExcel --> End([🏁 Selesai])
    DownloadExcelAll --> End
    CopyWA --> End
    DeleteSingle --> ShowRecapPage
    DeleteAllDate --> ShowRecapPage
```

---

## 2. Flowchart Pipeline Parsing Teks Laporan (`app/parser`)

Flowchart ini merincikan algoritma ekstraksi data yang dijalankan oleh mesin parser untuk setiap blok laporan unit.

```mermaid
flowchart TD
    InputBlock[📥 Text Block Laporan Unit] --> DetUnit{Deteksi Code Unit}
    
    DetUnit -- Match Master Alias --> SetUnit[Set Unit Code & Official Name]
    DetUnit -- Tidak Match Alias --> FlagUnitFail[Status: GAGAL | Unit Tidak Dikenali]
    
    SetUnit --> DetDate{Deteksi Tanggal}
    DetDate -- Pattern Tanggal Ditemukan --> SetDate[Set Date dari Teks]
    DetDate -- Pattern Tidak Ada --> CheckManualDate{Ada Tanggal Manual?}
    CheckManualDate -- Ya --> SetManualDate[Set Tanggal Manual Form]
    CheckManualDate -- Tidak --> SetToday[Set Tanggal Hari Ini / System Date]
    
    SetDate --> ParseBooking[Ekstraksi Booking]
    SetManualDate --> ParseBooking
    SetToday --> ParseBooking
    
    ParseBooking --> ParseCol[Ekstraksi Penagihan / Upgrade]
    ParseCol --> ParseLeads[Ekstraksi Visit Leads]
    ParseLeads --> ParseRestru[Ekstraksi Restrukturisasi]
    
    ParseRestru --> ValidationCheck{Evaluasi Kelengkapan Metric}
    ValidationCheck -- Semua Metric Terisi --> StatusSuccess[Status: SUKSES]
    ValidationCheck -- Sebagian Metric Kosong / Typo --> StatusPartial[Status: PARSIAL]
    FlagUnitFail --> StatusFail[Status: GAGAL]
    
    StatusSuccess --> BuildJSON[Kembalikan Struct Data Parsed JSON]
    StatusPartial --> BuildJSON
    StatusFail --> BuildJSON
```

---

## 3. Flowchart Penyimpanan Database & Manajemen Revisi (`app/reports/services.py`)

Flowchart ini menjelaskan bagaimana data laporan disimpan ke SQLite dan bagaimana riwayat revisi (*audit log*) dicatat secara otomatis.

```mermaid
flowchart TD
    InputConfirmed[📥 Item Laporan Dikonfirmasi] --> FindExisting{Cari Laporan di DB\nUnit ID + Tanggal}
    
    FindExisting -- Belum Ada Data --> CreateNew[Buat Object DailyReport Baru]
    CreateNew --> AssignFields[Isi Nilai Booking, Collection, Leads, Restru]
    AssignFields --> DBAdd[db.session.add report]
    
    FindExisting -- Data Sudah Ada --> CompareData{Apakah Ada Perubahan Data?}
    CompareData -- Tidak Ada Perubahan --> KeepOriginal[Tetap Pakai Data Lama]
    CompareData -- Ada Perubahan Data --> CreateRevisionLog[Buat Snapshot ReportRevision]
    CreateRevisionLog --> UpdateReport[Update Record DailyReport dengan Angka Baru]
    
    DBAdd --> DBCommit[db.session.commit]
    KeepOriginal --> DBCommit
    UpdateReport --> DBCommit
    
    DBCommit --> ReturnSuccess[Return Status Success]
```

---

## 4. Flowchart Generasi Laporan Excel (`app/recap/services.py`)

Flowchart ini menjelaskan logika penyusunan spreadsheet Excel yang rapi dengan format *grouped header* dan rumus total otomatis.

```mermaid
flowchart TD
    RequestExcel[📊 Trigger Request Export Excel] --> FetchUnits[Ambil 7 Master Data Unit Bogor 2 -Urutan Resmi-]
    FetchUnits --> FetchReports[Query DailyReport Berdasarkan Tanggal Terpilih]
    
    FetchReports --> CreateWorkbook[Inisialisasi Workbook openpyxl]
    CreateWorkbook --> BuildHeaders[Buat Grouped Headers 2 Baris]
    
    BuildHeaders --> LoopUnits[Iterasi 7 Unit Resmi]
    LoopUnits --> FillRow[Isi Baris Unit: Booking, Penagihan, Leads, Restru]
    FillRow --> CalculateRowTotal[Hitung Total Booking & Penagihan per Unit]
    
    LoopUnits -- Selesai 7 Unit --> AppendTotalRow[Tambahkan Baris Total Cluster BOGOR 2]
    AppendTotalRow --> ApplyStyles[Terapkan Styling: Font, Border, Cell Color Header & Total]
    ApplyStyles --> AutoWidth[Set Lebar Kolom Otomatis]
    AutoWidth --> SaveStream[Simpan ke In-Memory BytesIO Stream]
    SaveStream --> DownloadFile[Kirim File .xlsx ke Client Browser]
```

---

## 5. Ringkasan Komponen Sistem

| Komponen | Module / File | Deskripsi Fungsi |
| :--- | :--- | :--- |
| **Routing & Logic** | [reports/routes.py](file:///d:/College/PL/COBA%20AGIDE/PL/IDE%203%20-%20Copy/app/reports/routes.py) | Menangani pencacahan teks, pratinjau, konfirmasi, dan reset session parsing. |
| **Rekap & Ekspor** | [recap/routes.py](file:///d:/College/PL/COBA%20AGIDE/PL/IDE%203%20-%20Copy/app/recap/routes.py) | Menampilkan rekap harian, unduh Excel (.xlsx), format WA text, audit log, dan reset DB. |
| **Parser Engine** | [parser/](file:///d:/College/PL/COBA%20AGIDE/PL/IDE%203%20-%20Copy/app/parser) | Modul pemisah blok, pendeteksi unit & tanggal, serta ekstraktor angka Booking, Penagihan, Leads, dan Restru. |
| **Database Models** | [models/](file:///d:/College/PL/COBA%20AGIDE/PL/IDE%203%20-%20Copy/app/models) | Model SQLite: `Unit` (Master 7 unit), `DailyReport` (Laporan harian), `ReportRevision` (Audit trail). |
