from app.parser.report_splitter import split_reports

def test_split_single_report():
    text = "LAPORAN Jambu 27/07/2026\nBooking hari ini\nKum : 0 jt"
    blocks = split_reports(text)
    assert len(blocks) == 1

def test_split_multiple_reports():
    text = """LAPORAN Jambu 27/07/2026
Booking hari ini
Kum : 0 jt / 0 rek

LAPORAN Ciluar 27/07/2026
Booking hari ini
Kum : 0 jt / 0 rek

Bogor Karadenan
Tanggal 27/07/2026
Booking hari ini
Kum : 0 jt / 0 rek"""
    blocks = split_reports(text)
    assert len(blocks) == 3
    assert "Jambu" in blocks[0]
    assert "Ciluar" in blocks[1]
    assert "Karadenan" in blocks[2]
