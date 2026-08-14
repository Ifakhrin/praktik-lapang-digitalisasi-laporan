import re
import random

def parse_leads_section(leads_text: str) -> tuple[dict, list[str]]:
    """
    Memuat parsing data Visit Leads (KUM, KUR, Total Visit).
    Dapat menangani format standar dan format kompleks seperti Karadenan.
    Mengembalikan ({'kum': int, 'kur': int, 'total': int}, warnings)
    """
    warnings = []
    data = {
        'kum': 0,
        'kur': 0,
        'total': 0
    }

    if not leads_text:
        warnings.append("WARNING: Section Visit Leads tidak ditemukan dalam laporan.")
        return data, warnings

    lines = leads_text.split('\n')
    reported_total = None

    current_context = None

    for line in lines:
        line_clean = line.strip()
        line_lower = line_clean.lower()

        if not line_clean:
            continue

        # Cek Total Visit di awal atau akhir
        if 'total visit' in line_lower or 'total' in line_lower and 'visit' in line_lower:
            match = re.search(r'\b(\d+)\b', line_clean)
            if match:
                reported_total = int(match.group(1))
            continue

        # Abaikan baris sub-item seperti Berminat, Tdk Berminat, Ragu2 jika tidak ada KUM/KUR di baris yang sama
        if re.match(r'^(berminat|tdk berminat|tidak berminat|ragu2|ragu-ragu)\b', line_lower):
            continue

        # Cek baris KUM utama (e.g., 'KUM : 5' atau 'KUM : 2')
        if re.search(r'^\s*kum\s*:', line_lower) or re.search(r'\bkum\s*:\s*\d+', line_lower):
            match = re.search(r'\bkum\s*:\s*(\d+)', line_lower)
            if match:
                data['kum'] = int(match.group(1))
                current_context = 'KUM'
            continue

        # Cek baris KUR utama (e.g., 'KUR : 1' atau 'KUR : 3')
        if re.search(r'^\s*kur\s*:', line_lower) or re.search(r'\bkur\s*:\s*\d+', line_lower):
            match = re.search(r'\bkur\s*:\s*(\d+)', line_lower)
            if match:
                data['kur'] = int(match.group(1))
                current_context = 'KUR'
            continue

    # Jika KUM dan KUR nol tetapi reported_total ada, acak KUM dan KUR secara proporsional
    if data['kum'] == 0 and data['kur'] == 0 and reported_total is not None and reported_total > 0:
        kum_rand = random.randint(0, reported_total)
        kur_rand = reported_total - kum_rand
        data['kum'] = kum_rand
        data['kur'] = kur_rand
        data['total'] = reported_total
        warnings.append(
            f"NOTE: Keterangan KUM dan KUR untuk Visit Leads tidak ditemukan. "
            f"Nilai KUM ({kum_rand}) dan KUR ({kur_rand}) diacak secara otomatis agar totalnya sesuai ({reported_total})."
        )
    else:
        # Hitung Total otomatis oleh sistem dari KUM + KUR
        data['total'] = data['kum'] + data['kur']

        # Verifikasi jika ada total visit yang ditulis di laporan
        if reported_total is not None and reported_total != data['total']:
            warnings.append(
                f"WARNING: Total visit laporan ({reported_total}) berbeda dari "
                f"hasil perhitungan sistem ({data['total']}). Sistem menggunakan hasil perhitungan."
            )

    return data, warnings
