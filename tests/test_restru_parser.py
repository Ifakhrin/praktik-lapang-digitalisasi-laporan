from app.parser.restru_parser import parse_restru_section
from app.parser.validator import parse_single_report_block

def test_restru_chat_format_karadenan():
    text = "Karadenan KUM / 82jt / 2A"
    parsed = parse_single_report_block(text, manual_date="2026-07-27")
    
    assert parsed['unit_code'] == "13392A"
    assert parsed['restru']['accounts'] == 1
    assert parsed['restru']['bade'] == 82
    assert parsed['restru']['notes'] == "KUM/2A"

def test_restru_chat_format_with_explicit_accounts():
    text = "Restru 2 rek / 150 jt / KUR 2B"
    data, warnings = parse_restru_section(text)
    
    assert data['accounts'] == 2
    assert data['bade'] == 150
    assert data['notes'] == "KUR/2B"

def test_restru_section_multiple_lines():
    text = """RESTRU EFEKTIF HARI INI:
1. KUM / 82jt / 2A
2. KUR / 50jt / 2B"""
    data, warnings = parse_restru_section(text)

    assert data['accounts'] == 2
    assert data['bade'] == 132
    assert data['notes'] == "KUM/2A\nKUR/2B"

def test_restru_nihil():
    text = "Restru: Nihil"
    data, warnings = parse_restru_section(text)

    assert data['accounts'] is None
    assert data['bade'] is None
    assert data['notes'] is None
