import re
from datetime import datetime

MONTH_MAP = {
    'januari': 1, 'jan': 1,
    'februari': 2, 'feb': 2,
    'maret': 3, 'mar': 3,
    'april': 4, 'apr': 4,
    'mei': 5,
    'juni': 6, 'jun': 6,
    'juli': 7, 'jul': 7,
    'agustus': 8, 'agu': 8, 'agt': 8,
    'september': 9, 'sep': 9,
    'oktober': 10, 'okt': 10,
    'november': 11, 'nov': 11,
    'desember': 12, 'des': 12
}

def detect_report_date(text_block: str) -> tuple[str | None, list[str]]:
    """
    Mendeteksi tanggal laporan dari teks.
    Mengembalikan (formatted_date_str_YYYY-MM-DD, warnings).
    """
    warnings = []
    if not text_block:
        return None, ["WARNING: Tanggal tidak ditemukan (teks kosong)."]

    text_lower = text_block.lower()

    # Pattern 1: DD/MM/YYYY atau DD-MM-YYYY (e.g. 27/07/2026, 27-07-2026)
    match_numeric = re.search(r'\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})\b', text_lower)
    if match_numeric:
        day = int(match_numeric.group(1))
        month = int(match_numeric.group(2))
        year = int(match_numeric.group(3))
        try:
            date_obj = datetime(year, month, day)
            return date_obj.strftime('%Y-%m-%d'), warnings
        except ValueError:
            warnings.append(f"WARNING: Tanggal numerik tidak valid ({match_numeric.group(0)}).")

    # Pattern 2: DD Month YYYY (e.g. 27 Juli 2026, 27 Jul 2026)
    month_names_pattern = '|'.join(MONTH_MAP.keys())
    pattern_textual = r'\b(\d{1,2})\s+(' + month_names_pattern + r')\s+(\d{4})\b'
    match_textual = re.search(pattern_textual, text_lower)
    if match_textual:
        day = int(match_textual.group(1))
        month_str = match_textual.group(2)
        year = int(match_textual.group(3))
        month = MONTH_MAP.get(month_str)
        if month:
            try:
                date_obj = datetime(year, month, day)
                return date_obj.strftime('%Y-%m-%d'), warnings
            except ValueError:
                warnings.append(f"WARNING: Tanggal teks tidak valid ({match_textual.group(0)}).")

    warnings.append("WARNING: Tanggal laporan tidak ditemukan dalam teks.")
    return None, warnings
