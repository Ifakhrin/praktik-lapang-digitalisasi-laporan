from app.parser.unit_detector import detect_unit

def test_detect_official_names_and_aliases():
    # Warung Jambu
    unit, warnings = detect_unit("LAPORAN Jambu 27/07/2026")
    assert unit is not None
    assert unit['code'] == "13308A"
    assert unit['official_name'] == "Bogor Warung Jambu 1"

    # Soleh Iskandar
    unit, warnings = detect_unit("LAPORAN Sholeh Iskandar 27/07/2026")
    assert unit is not None
    assert unit['code'] == "13317A"

    # Ciluar
    unit, warnings = detect_unit("LAPORAN Ciluer 27/07/2026")
    assert unit is not None
    assert unit['code'] == "13316A"

    # Karadenan
    unit, warnings = detect_unit("Bogor Karadenan\nTanggal 27/07/2026")
    assert unit is not None
    assert unit['code'] == "13392A"

    # Kapten Muslihat (KM)
    unit, warnings = detect_unit("LAPORAN KM 27/07/2026")
    assert unit is not None
    assert unit['code'] == "13301A"

    # Pasar Anyar (PA)
    unit, warnings = detect_unit("LAPORAN PA 27/07/2026")
    assert unit is not None
    assert unit['code'] == "13315A"

    # Bojong Gede (BG)
    unit, warnings = detect_unit("LAPORAN BG 27/07/2026")
    assert unit is not None
    assert unit['code'] == "13382A"

def test_unrecognized_unit():
    unit, warnings = detect_unit("LAPORAN Unit antah berantah 27/07/2026")
    assert unit is None
    assert any("ERROR: Unit tidak dikenali" in w for w in warnings)
