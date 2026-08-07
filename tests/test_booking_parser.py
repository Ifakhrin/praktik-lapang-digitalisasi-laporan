from app.parser.section_detector import identify_sections
from app.parser.booking_parser import parse_booking_section

def test_parse_booking_standard_and_renbook_exclusion():
    text = """LAPORAN Bojong Gede 27/07/2026

Booking hari ini
Kum : 25 jt / 1 rek
Kur : 350 jt / 2 rek
Total : 375 jt / 3 rek

Renbook besok
Kum : 100 jt / 2 rek
Kur : 500 jt / 5 rek"""

    sections = identify_sections(text)
    data, warnings = parse_booking_section(sections['BOOKING'])

    assert data['kum_amount'] == 25
    assert data['kum_accounts'] == 1
    assert data['kur_amount'] == 350
    assert data['kur_accounts'] == 2
    assert data['blended_amount'] == 375
    assert data['total_accounts'] == 3

    # Ensure Renbook values (100 KUM, 500 KUR) were NOT parsed into Booking
    assert data['kum_amount'] != 125
    assert data['kur_amount'] != 850


def test_bojong_gede_booking_with_detail_line():
    text = """Rencana Booking
- KUM : 0 jt / 0 rek
- KUR : 500 jt / 1 rek
1. Laila Hikmah Batubara / 500 juta / KUR KPP / Heriadi
- Blended : 500 jt / 1 rek"""

    data, warnings = parse_booking_section(text)
    assert data['kum_amount'] == 0
    assert data['kur_amount'] == 500
    assert data['kur_accounts'] == 1
    assert data['blended_amount'] == 500
    assert data['total_accounts'] == 1

