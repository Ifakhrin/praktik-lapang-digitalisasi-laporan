from app.parser.section_detector import identify_sections
from app.parser.collection_parser import parse_collection_section

def test_parse_collection_upgrade_headings():
    text = """Upgrade (penagihan) hari ini
Kum : 535 jt / 7 rekening
Kur : 936 jt / 16 rekening
Total : 1471 jt / 23 rekening"""

    sections = identify_sections(text)
    data, warnings = parse_collection_section(sections['PENAGIHAN'])

    assert data['kum_amount'] == 535
    assert data['kum_accounts'] == 7
    assert data['kur_amount'] == 936
    assert data['kur_accounts'] == 16
    assert data['blended_amount'] == 1471
    assert data['total_accounts'] == 23

def test_parse_collection_m_suffix():
    text = """Penagihan hari ini
Kum : 535 jt
Kur : 936 jt
Total : 1471 M"""

    sections = identify_sections(text)
    data, warnings = parse_collection_section(sections['PENAGIHAN'])

    assert data['blended_amount'] == 1471
    assert any("Satuan total penagihan tidak konsisten" in w for w in warnings)
