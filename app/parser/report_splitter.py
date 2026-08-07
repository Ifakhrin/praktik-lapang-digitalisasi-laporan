import re
from app.parser.unit_detector import UNIT_ALIASES

def split_reports(raw_text: str) -> list[str]:
    """
    Memisahkan satu textarea yang memuat satu atau beberapa laporan
    menjadi daftar potongan teks (string block) per unit laporan.
    """
    if not raw_text or not raw_text.strip():
        return []

    # Normalisasi line ending
    text = raw_text.replace('\r\n', '\n').replace('\r', '\n').strip()

    # Dapatkan seluruh pola pencetus batas awal laporan baru:
    # 1. "LAPORAN ..."
    # 2. "Bogor [Nama Unit]" atau alias unit di awal baris/setelah baris kosong
    # 3. Baris yang diawali nama unit/alias

    lines = text.split('\n')
    blocks = []
    current_block = []

    def is_header_line(line: str) -> bool:
        line_clean = line.strip().lower()
        if not line_clean:
            return False

        # Cek kata LAPORAN
        if re.match(r'^laporan\b', line_clean):
            return True

        # Cek "bogor [nama unit]"
        if re.match(r'^bogor\s+', line_clean):
            return True

        # Cek apakah baris ini memuat alias unit di bagian paling awal
        line_no_punct = re.sub(r'[^\w\s]', ' ', line_clean)
        line_no_punct = re.sub(r'\s+', ' ', line_no_punct).strip()

        for code, aliases in UNIT_ALIASES.items():
            for alias in aliases:
                if line_no_punct.startswith(alias):
                    return True
        return False

    for i, line in enumerate(lines):
        # Jika ketemu baris header baru dan current_block tidak kosong
        if is_header_line(line) and current_block:
            # Pastikan current_block memang memuat isi laporan sebelum dipisah
            block_content = '\n'.join(current_block).strip()
            if block_content:
                blocks.append(block_content)
                current_block = []

        current_block.append(line)

    if current_block:
        block_content = '\n'.join(current_block).strip()
        if block_content:
            blocks.append(block_content)

    # Fallback: Jika pemisahan menghasilkan 1 block saja, return List 1 element
    return blocks if blocks else [text]
