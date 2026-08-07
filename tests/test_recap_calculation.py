import os
from app.parser.validator import parse_single_report_block
from app.reports.services import save_confirmed_report
from app.recap.services import build_recap_data

def test_five_fixtures_recap_calculation(app):
    fixtures_dir = os.path.join(os.path.dirname(__file__), 'fixtures')
    fixture_files = ['warung_jambu.txt', 'ciluar.txt', 'soleh_iskandar.txt', 'bojong_gede.txt', 'karadenan.txt']

    # Process and save all 5 report fixtures for 27/07/2026
    for filename in fixture_files:
        filepath = os.path.join(fixtures_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            raw_text = f.read()

        parsed = parse_single_report_block(raw_text)
        assert parsed['parse_status'] in ['BERHASIL', 'PERLU_KONFIRMASI']

        report_obj, status_msg = save_confirmed_report(parsed, overwrite=True)
        assert report_obj is not None

    # Fetch recap data for 2026-07-27
    recap = build_recap_data('2026-07-27')
    assert recap['error'] is None if 'error' in recap else True

    summary = recap['cluster_summary']
    assert summary is not None

    # Verify BOGOR 2 cluster total row
    assert summary['booking_kum'] == 25
    assert summary['booking_kur'] == 1060
    assert summary['booking_blended'] == 1085

    assert summary['collection_kum'] == 1234
    assert summary['collection_kur'] == 1994
    assert summary['collection_blended'] == 3228

    assert summary['leads_kum'] == 12
    assert summary['leads_kur'] == 26
    assert summary['leads_total'] == 38

    # Verify fixed 7 unit rows
    unit_rows = recap['unit_rows']
    assert len(unit_rows) == 7

    rows_by_code = {r['code']: r for r in unit_rows}

    # Kapten Muslihat (13301A) - Belum melapor
    km = rows_by_code['13301A']
    assert km['has_report'] is False
    assert km['booking_blended'] is None

    # Warung Jambu (13308A)
    wj = rows_by_code['13308A']
    assert wj['has_report'] is True
    assert wj['booking_kum'] == 0
    assert wj['booking_kur'] == 100
    assert wj['booking_blended'] == 100
    assert wj['collection_kum'] == 414
    assert wj['collection_kur'] == 0
    assert wj['collection_blended'] == 414
    assert wj['leads_kum'] == 1
    assert wj['leads_kur'] == 10
    assert wj['leads_total'] == 11

    # Pasar Anyar (13315A) - Belum melapor
    pa = rows_by_code['13315A']
    assert pa['has_report'] is False

    # Ciluar (13316A)
    cl = rows_by_code['13316A']
    assert cl['has_report'] is True
    assert cl['booking_blended'] == 100
    assert cl['collection_blended'] == 71
    assert cl['leads_total'] == 8

    # Soleh Iskandar (13317A)
    si = rows_by_code['13317A']
    assert si['has_report'] is True
    assert si['booking_blended'] == 0
    assert si['collection_blended'] == 896
    assert si['leads_total'] == 8

    # Bojong Gede (13382A)
    bg = rows_by_code['13382A']
    assert bg['has_report'] is True
    assert bg['booking_blended'] == 375
    assert bg['collection_blended'] == 1471
    assert bg['leads_total'] == 5

    # Karadenan (13392A)
    kr = rows_by_code['13392A']
    assert kr['has_report'] is True
    assert kr['booking_blended'] == 510
    assert kr['collection_blended'] == 376
    assert kr['leads_total'] == 6

    # Verify available_dates list
    assert 'available_dates' in recap
    assert '2026-07-27' in recap['available_dates']

