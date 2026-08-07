from app.parser.validator import parse_single_report_block

def test_parse_single_report_success():
    text = """LAPORAN Jambu 27/07/2026
Booking hari ini
Kum : 0 jt / 0 rek
Kur : 100 jt / 1 rek
Total : 100 jt / 1 rek

Visit leads hari ini
KUM : 1
KUR : 10
Total visit : 11

Upgrade (penagihan) hari ini
Kum : 414 jt / 5 rekening
Kur : 0 jt / 0 rekening
Total : 414 jt / 5 rekening"""

    res = parse_single_report_block(text)
    assert res['unit_code'] == "13308A"
    assert res['report_date'] == "2026-07-27"
    assert res['booking']['kum_amount'] == 0
    assert res['booking']['kur_amount'] == 100
    assert res['booking']['blended_amount'] == 100
    assert res['collection']['kum_amount'] == 414
    assert res['collection']['kur_amount'] == 0
    assert res['collection']['blended_amount'] == 414
    assert res['leads']['kum'] == 1
    assert res['leads']['kur'] == 10
    assert res['leads']['total'] == 11
    assert res['parse_status'] in ['BERHASIL', 'PERLU_KONFIRMASI']


def test_parse_rencana_laporan_ug_kapten_muslihat():
    text = """Laporan booking dan UG Kapten Muslihat 05/08/2026

Rencana Booking
- KUM : 0 jt / 0 rek
- KUR : 200 jt / 1 rek / Ricka / SG Dendi
- Blended : 200 jt / 1 rek

Rencana laporan UG 2A
- KUM : 0 jt
- KUR : 50 jt
- Blended : 50 jt

Restru : 
- NIHIL"""

    res = parse_single_report_block(text)
    assert res['unit_code'] == '13301A'
    assert res['report_date'] == '2026-08-05'
    assert res['plan_booking']['kum_amount'] == 0
    assert res['plan_booking']['kur_amount'] == 200
    assert res['plan_booking']['blended_amount'] == 200
    assert res['plan_collection']['kum_amount'] == 0
    assert res['plan_collection']['kur_amount'] == 50
    assert res['plan_collection']['blended_amount'] == 50
    assert res['has_plan_submitted'] is True
    assert res['has_real_submitted'] is False


def test_decoupled_plan_and_realization_flags():
    plan_only = """Laporan Rencana Booking Jambu 05/08/2026
Renbook: KUM 100, KUR 200"""
    res_plan = parse_single_report_block(plan_only)
    assert res_plan['has_plan_submitted'] is True
    assert res_plan['has_real_submitted'] is False

    real_only = """LAPORAN Jambu 05/08/2026
Booking: KUM 50, KUR 100"""
    res_real = parse_single_report_block(real_only)
    assert res_real['has_plan_submitted'] is False
    assert res_real['has_real_submitted'] is True


