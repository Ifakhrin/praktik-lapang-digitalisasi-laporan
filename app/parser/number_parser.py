import re

def clean_number_string(val_str: str) -> int | None:
    """
    Mengonversi string angka (seperti '1.471', '1,471', '100', '0') menjadi integer.
    Mengabaikan tanda pemisah ribuan (titik/koma).
    """
    if not val_str:
        return None

    val_str = val_str.strip()
    if not val_str:
        return None

    # Jika string memiliki format ribuan seperti 1.471 atau 1,471
    if re.match(r'^\d{1,3}[\.,]\d{3}$', val_str):
        val_str = val_str.replace('.', '').replace(',', '')
    else:
        # Jika koma/titik biasa, ambil bagian bulat
        val_str = val_str.replace('.', '').replace(',', '')

    # Ambil digit numerik saja
    digits = re.findall(r'\d+', val_str)
    if digits:
        try:
            return int(''.join(digits))
        except ValueError:
            return None
    return None

def parse_amount_and_accounts(line: str) -> tuple[int | None, int | None, list[str]]:
    """
    Mengekstraksi pasangan (nominal_juta, jumlah_rekening) dari satu baris teks.
    Contoh line: 'Kum : 25 jt / 1 rek' -> (25, 1, [])
    Contoh line: 'Kur : 1.471 jt / 23 rekening' -> (1471, 23, [])
    Contoh line: 'Kum : 0 jt / 0 rek' -> (0, 0, [])
    Contoh line: 'Kur : jt / 0 rekening' -> (None, 0, ['WARNING: ...'])
    """
    warnings = []
    if not line:
        return None, None, warnings

    line_clean = line.strip()

    # Pisahkan berdasarkan tanda miring '/' atau kata 'rek' / 'rekening' jika ada
    amount = None
    accounts = None

    # Normalisasi buang kata Rp, M, jt, juta, rek, rekening
    # Pola umum: [NOMINAL] [JT/JUTA/M] / [REKENING] [REK/REKENING]
    if '/' in line_clean:
        parts = line_clean.split('/', 1)
        amount_part = parts[0]
        accounts_part = parts[1]
    else:
        amount_part = line_clean
        accounts_part = ""

    # Extraksi Nominal dari amount_part
    # Cari pola angka sebelum jt/juta/M atau setelah titik dua
    # Hapus awalan label seperti KUM :, KUR :, Total :
    if ':' in amount_part:
        amount_part = amount_part.split(':', 1)[1]

    # Hapus simbol 'Rp' atau 'rp'
    amount_part = re.sub(r'rp\.?', '', amount_part, flags=re.IGNORECASE)

    # Cari angka (bisa dengan ribuan . atau ,)
    amount_match = re.search(r'\b(\d+(?:[\.,]\d+)?)\s*(?:jt|juta|m)?\b', amount_part, flags=re.IGNORECASE)
    if amount_match:
        amount = clean_number_string(amount_match.group(1))

    # Extraksi Jumlah Rekening dari accounts_part (atau sisa line)
    if accounts_part:
        acc_match = re.search(r'\b(\d+)\s*(?:rek|rekening|debitur)?\b', accounts_part, flags=re.IGNORECASE)
        if acc_match:
            accounts = int(acc_match.group(1))

    # Validasi & Warning khusus jika nilai nominal kosong padahal rekening tertulis 0
    if amount is None and accounts == 0:
        amount = 0
        warnings.append("WARNING: Nominal tidak tertulis jelas. Nilai 0 diusulkan karena jumlah rekening adalah 0. Mohon konfirmasi.")

    return amount, accounts, warnings
