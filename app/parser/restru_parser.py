import re
from app.parser.number_parser import clean_number_string

def parse_restru_section(restru_text: str, full_block_text: str = '') -> tuple[dict, list[str]]:
    """
    Parsing data Restrukturisasi (Restru).
    Mendukung format chat/laporan seperti:
    - 'Karadenan KUM / 82jt / 2A' -> accounts=1, bade=82, notes='KUM/2A'
    - 'Restru: KUM / 82jt / 2A' -> accounts=1, bade=82, notes='KUM/2A'
    - 'KUR / 150jt / 2B' -> accounts=1, bade=150, notes='KUR/2B'
    - '2 rek / 100 jt / KUM 2A' -> accounts=2, bade=100, notes='KUM/2A'
    - 'Restru: Nihil' / '-' / '0' -> accounts=None, bade=None, notes=None
    """
    warnings = []
    data = {
        'accounts': None,
        'bade': None,
        'notes': None
    }

    text_to_check = restru_text.strip() if restru_text else ""

    # Jika section RESTRU kosong, periksa apakah ada baris yang mengandung indikator restru / 2A / 2B
    if not text_to_check and full_block_text:
        restru_lines = []
        for line in full_block_text.split('\n'):
            line_lower = line.lower()
            if re.search(r'\b(restru|restrukturisasi)\b', line_lower) or \
               (re.search(r'\b(2a|2b|kol\s*2\w?)\b', line_lower) and ('/' in line or 'jt' in line_lower or 'juta' in line_lower)):
                if '2a ke 1' in line_lower and 'restru' not in line_lower:
                    continue
                restru_lines.append(line)
        text_to_check = '\n'.join(restru_lines).strip()

    if not text_to_check:
        return data, warnings

    lines = text_to_check.split('\n')
    total_accounts = 0
    total_bade = 0
    note_parts = []
    found_any = False

    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue

        line_lower = line_clean.lower()

        # Abaikan baris judul seperti "RESTRU EFEKTIF HARI INI:"
        if re.match(r'^(restru|restrukturisasi)(\s+efektif)?(\s+hari\s+ini)?\s*:?\s*$', line_lower):
            continue

        # Cek jika nihil / minus / 0
        if re.search(r'\b(nihil|tidak\s+ada|-|0\s*rek|0\s*jt)\b', line_lower) and not re.search(r'\b[1-9]\d*\s*(jt|juta|rek)\b', line_lower):
            continue

        # 1. Ekstraksi Jumlah Rekening jika ditulis eksplisit ('1 rek', '2 rekening')
        acc = None
        acc_match = re.search(r'\b(\d+)\s*(?:rek|rekening|debitur)\b', line_lower)
        if acc_match:
            acc = int(acc_match.group(1))

        # 2. Ekstraksi Nominal Bade (Juta)
        bade = None
        bade_match = re.search(r'\b(\d+(?:[\.,]\d+)?)\s*(?:jt|juta|m)\b', line_lower)
        if bade_match:
            bade = clean_number_string(bade_match.group(1))

        slash_parts = [p.strip() for p in line_clean.split('/') if p.strip()]

        if bade is None and '/' in line_clean:
            for part in slash_parts:
                part_clean = part.strip().lower()
                if re.search(r'\b(rek|rekening|debitur|kol)\b', part_clean) or re.match(r'^\d+[\.\)]$', part_clean):
                    continue
                m = re.search(r'^\b(\d+(?:[\.,]\d+)?)\b$', part_clean)
                if m and not re.search(r'^\d+[a-zA-Z]$', part_clean):
                    parsed_val = clean_number_string(m.group(1))
                    if parsed_val is not None and parsed_val > 0:
                        bade = parsed_val
                        break

        # 3. Ekstraksi Keterangan Notes
        if '/' in line_clean:
            extracted_notes = []
            for part in slash_parts:
                part_lower = part.lower()

                # Abaikan jika part ini adalah nominal yang kita pakai untuk bade
                if bade is not None and str(bade) in part_lower and re.search(r'^\d+\s*(?:jt|juta|m)?$', part_lower):
                    continue

                # Bersihkan nomor bullet ('1.', '2)'), kata 'rek/rekening', 'restru', dan nama unit
                part_cleaned = re.sub(r'^\s*\d+[\.\)]\s*', '', part, flags=re.IGNORECASE)
                part_cleaned = re.sub(r'\b\d+\s*(?:rek|rekening|debitur)\b', '', part_cleaned, flags=re.IGNORECASE)
                part_cleaned = re.sub(
                    r'\b(bogor|karadenan|ciluar|bojong|gede|pasar|anyar|kapten|muslihat|warung|jambu|soleh|iskandar|restru|restrukturisasi)\b',
                    '', part_cleaned, flags=re.IGNORECASE
                ).strip()

                if part_cleaned:
                    extracted_notes.append(part_cleaned)

            if extracted_notes:
                note_str = '/'.join(extracted_notes).strip()
                note_str = re.sub(r'\s*/\s*', '/', note_str)
                note_str = re.sub(r'\b([a-zA-Z]{2,})\s+([1-5][a-zA-Z]?|kol\s*[1-5]\w?)\b', r'\1/\2', note_str, flags=re.IGNORECASE)
                if note_str:
                    note_parts.append(note_str)
        else:
            # Format tanpa slash (misal "KUM 82jt 2A" atau "Restru KUM 82jt 2A")
            cleaned_line = re.sub(r'^\s*\d+[\.\)]\s*', '', line_clean, flags=re.IGNORECASE)
            cleaned_line = re.sub(r'\b\d+(?:[\.,]\d+)?\s*(?:jt|juta|m|rek|rekening)?\b', '', cleaned_line, flags=re.IGNORECASE)
            cleaned_line = re.sub(
                r'\b(bogor|karadenan|ciluar|bojong|gede|pasar|anyar|kapten|muslihat|warung|jambu|soleh|iskandar|restru|restrukturisasi)\b',
                '', cleaned_line, flags=re.IGNORECASE
            )
            cleaned_line = re.sub(r'[:,\-]', ' ', cleaned_line).strip()
            cleaned_line = re.sub(r'\b([a-zA-Z]{2,})\s+([1-5][a-zA-Z]?|kol\s*[1-5]\w?)\b', r'\1/\2', cleaned_line, flags=re.IGNORECASE)
            cleaned_line = re.sub(r'\s*/\s*', '/', cleaned_line)
            if cleaned_line:
                note_parts.append(cleaned_line)

        if bade is not None and bade > 0:
            found_any = True
            if acc is None:
                acc = 1
            total_accounts += acc
            total_bade += bade

    if found_any:
        data['accounts'] = total_accounts
        data['bade'] = total_bade
        data['notes'] = '\n'.join(note_parts) if note_parts else None

    return data, warnings
