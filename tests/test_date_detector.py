from app.parser.date_detector import detect_report_date

def test_detect_date_formats():
    # Slash format: DD/MM/YYYY
    d1, w1 = detect_report_date("LAPORAN Jambu 27/07/2026")
    assert d1 == "2026-07-27"

    # Dash format: DD-MM-YYYY
    d2, w2 = detect_report_date("LAPORAN Ciluar 27-07-2026")
    assert d2 == "2026-07-27"

    # Indonesian text month format: DD Month YYYY
    d3, w3 = detect_report_date("Senin tanggal 27 Juli 2026")
    assert d3 == "2026-07-27"

def test_missing_date():
    d, w = detect_report_date("LAPORAN Jambu tanpa tanggal")
    assert d is None
    assert any("WARNING: Tanggal laporan tidak ditemukan" in warn for warn in w)
