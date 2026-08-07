import re

UNIT_ALIASES = {
    "13301A": ["bogor kapten muslihat 1", "bogor kapten muslihat", "kapten muslihat 1", "kapten muslihat", "km", 'kamus'],
    "13308A": ["bogor warung jambu 1", "bogor warung jambu", "warung jambu 1", "warung jambu", "wr jambu", "w. jambu", "jambu", "wj"],
    "13315A": ["bogor pasar anyar 1", "bogor pasar anyar", "pasar anyar 1", "pasar anyar", "pa"],
    "13316A": ["bogor ciluar 1", "bogor ciluar", "ciluar 1", "ciluar", "ciluer", "cl"],
    "13317A": ["bogor soleh iskandar 1", "bogor sholeh iskandar 1", "bogor soleh iskandar", "bogor sholeh iskandar", "sholeh iskandar", "soleh iskandar", "solis", "si"],
    "13382A": ["bogor bojong gede 1", "bogor bojong gede", "bojong gede 1", "bojong gede", "bojong", "bg"],
    "13392A": ["bogor karadenan 1", "bogor karadenan", "karadenan 1", "karadenan", "kr"],
}

UNIT_OFFICIAL_NAMES = {
    "13301A": "Bogor Kapten Muslihat 1",
    "13308A": "Bogor Warung Jambu 1",
    "13315A": "Bogor Pasar Anyar 1",
    "13316A": "Bogor Ciluar 1",
    "13317A": "Bogor Soleh Iskandar 1",
    "13382A": "Bogor Bojong Gede 1",
    "13392A": "Bogor Karadenan 1",
}

def detect_unit(text_block: str) -> tuple[dict | None, list[str]]:
    """
    Mendeteksi unit perbankan dari blok teks laporan.
    Mengembalikan (unit_dict, warnings).
    """
    warnings = []
    if not text_block:
        return None, ["ERROR: Teks laporan kosong."]

    text_lower = text_block.lower()
    # Bersihkan tanda baca ringan untuk pencocokan
    text_clean = re.sub(r'[^\w\s]', ' ', text_lower)
    text_clean = re.sub(r'\s+', ' ', text_clean)

    matched_code = None

    # Iterasi dari alias yang lebih panjang/spesifik terlebih dahulu
    for code, aliases in UNIT_ALIASES.items():
        # Urutkan alias dari yang terpanjang ke terpendek
        sorted_aliases = sorted(aliases, key=len, reverse=True)
        for alias in sorted_aliases:
            # Gunakan regex word boundary
            pattern = r'\b' + re.escape(alias) + r'\b'
            if re.search(pattern, text_clean):
                matched_code = code
                break
        if matched_code:
            break

    if matched_code:
        unit_info = {
            "code": matched_code,
            "official_name": UNIT_OFFICIAL_NAMES[matched_code]
        }
        return unit_info, warnings
    else:
        return None, ["ERROR: Unit tidak dikenali dari teks laporan."]
