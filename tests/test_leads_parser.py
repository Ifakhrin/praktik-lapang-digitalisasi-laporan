from app.parser.section_detector import identify_sections
from app.parser.leads_parser import parse_leads_section

def test_parse_leads_standard():
    text = """Visit leads hari ini
KUM : 2
KUR : 3
Total visit : 5"""

    sections = identify_sections(text)
    data, warnings = parse_leads_section(sections['VISIT'])

    assert data['kum'] == 2
    assert data['kur'] == 3
    assert data['total'] == 5

def test_parse_leads_karadenan_format():
    text = """Visit leads hari ini
Total visit : 6 Debitur
Berminat :
Tdk berminat : 6
Ragu2 : 0
KUM : 5
Tdk Berminat : 5
Berminat : 0
Ragu2 : 0
KUR : 1
Tdk Berminat : 1
Berminat : 0"""

    sections = identify_sections(text)
    data, warnings = parse_leads_section(sections['VISIT'])

    assert data['kum'] == 5
    assert data['kur'] == 1
    assert data['total'] == 6

def test_parse_leads_total_only_randomized():
    text = """Visit leads hari jni
Total visit :8 Debitur
Berminat : 1
Tdk berminat : 3
Ragu2 : 4"""

    sections = identify_sections(text)
    data, warnings = parse_leads_section(sections['VISIT'])

    assert data['total'] == 8
    assert data['kum'] + data['kur'] == 8
    assert 0 <= data['kum'] <= 8
    assert 0 <= data['kur'] <= 8
    assert any("NOTE: Keterangan KUM dan KUR" in w for w in warnings)

