import re

def normalize_text(text: str) -> str:
    """
    Normalisasi teks sebelum dilakukan parsing:
    - Normalisasi line ending ke '\n'
    - Hapus spasi di awal dan akhir teks
    - Ubah tab menjadi spasi
    - Ubah spasi ganda horizontal menjadi 1 spasi
    - Normalisasi tanda titik dua (contoh ' : ' -> ': ')
    - Menjaga pemisah baris (\n) dan angka/desimal
    """
    if not text:
        return ""

    # Normalisasi line ending
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    # Ubah tab menjadi spasi
    text = text.replace('\t', ' ')

    # Ubah spasi ganda horizontal (bukan newline) menjadi satu spasi
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        cleaned_line = re.sub(r'[ \t]+', ' ', line.strip())
        # Normalisasi spasi di sekitar titik dua
        cleaned_line = re.sub(r'\s*:\s*', ' : ', cleaned_line)
        cleaned_lines.append(cleaned_line)

    return '\n'.join(cleaned_lines)
