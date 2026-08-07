import re
from app.parser.number_parser import parse_amount_and_accounts

def parse_collection_section(collection_text: str) -> tuple[dict, list[str]]:
    """
    Memuat parsing data Penagihan / Upgrade Kol 2A ke 1.
    Mengembalikan ({'kum_amount': int, 'kur_amount': int, 'blended_amount': int, ...}, warnings)
    """
    warnings = []
    data = {
        'kum_amount': 0,
        'kum_accounts': 0,
        'kur_amount': 0,
        'kur_accounts': 0,
        'blended_amount': 0,
        'total_accounts': 0
    }

    if not collection_text:
        warnings.append("WARNING: Section Penagihan / Upgrade tidak ditemukan dalam laporan.")
        return data, warnings

    lines = collection_text.split('\n')
    reported_total_amount = None
    reported_total_accounts = None

    for line in lines:
        line_clean = line.strip().lower()
        if not line_clean:
            continue

        # Abaikan baris rincian rincian nama debitur (misal "1. Debitur A / 50 juta...")
        if re.match(r'^\s*(\d+|[a-zA-Z])[\.\)]\s+', line_clean):
            continue

        if re.search(r'\bkum\b', line_clean):
            amt, acc, w = parse_amount_and_accounts(line)
            warnings.extend(w)
            if amt is not None:
                data['kum_amount'] = amt
            if acc is not None:
                data['kum_accounts'] = acc

        elif re.search(r'\bkur\b', line_clean):
            amt, acc, w = parse_amount_and_accounts(line)
            warnings.extend(w)
            if amt is not None:
                data['kur_amount'] = amt
            if acc is not None:
                data['kur_accounts'] = acc

        elif re.search(r'\b(total|blended)\b', line_clean):
            # Cek jika ada satuan 'M' atau ketidak-konsistenan
            if re.search(r'\b1471\s*m\b', line_clean, re.IGNORECASE) or re.search(r'\d+\s*m\b', line_clean, re.IGNORECASE):
                warnings.append("WARNING: Satuan total penagihan tidak konsisten (menggunakan 'M'). Total dihitung ulang dari KUM dan KUR.")

            amt, acc, w = parse_amount_and_accounts(line)
            warnings.extend(w)
            reported_total_amount = amt
            reported_total_accounts = acc

    # Hitung Blended & Total Rekening otomatis oleh sistem
    data['blended_amount'] = data['kum_amount'] + data['kur_amount']
    data['total_accounts'] = data['kum_accounts'] + data['kur_accounts']

    # Verifikasi total jika ada baris total dalam teks laporan
    if reported_total_amount is not None and reported_total_amount != data['blended_amount']:
        if not any("Satuan total penagihan tidak konsisten" in warn for warn in warnings):
            warnings.append(
                f"WARNING: Total penagihan laporan ({reported_total_amount} jt) berbeda dari "
                f"hasil perhitungan sistem ({data['blended_amount']} jt). Sistem menggunakan hasil perhitungan."
            )

    return data, warnings
