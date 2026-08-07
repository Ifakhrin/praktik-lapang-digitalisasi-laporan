# Form helper functions for report submission
def validate_raw_input(raw_text: str) -> tuple[bool, str]:
    if not raw_text or not raw_text.strip():
        return False, "Pesan kesalahan: Teks laporan tidak boleh kosong. Silakan tempelkan laporan ke dalam textarea."
    return True, ""
