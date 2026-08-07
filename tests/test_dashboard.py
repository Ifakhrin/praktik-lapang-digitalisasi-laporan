from datetime import date, datetime
from app.dashboard.services import format_rupiah, format_indonesian_date, get_dashboard_data, to_wib

def test_format_rupiah_and_date():
    assert format_rupiah(0) == "Rp 0"
    assert format_rupiah(None) == "Rp 0"
    assert format_rupiah(2350) == "Rp 2.350.000.000"
    assert format_rupiah(1780) == "Rp 1.780.000.000"
    assert format_rupiah(420) == "Rp 420.000.000"

    d = date(2026, 8, 6)
    assert format_indonesian_date(d) == "06 Agustus 2026"
    assert format_indonesian_date(None) == "-"

def test_wib_timezone_conversion():
    # Test converting UTC 01:17 to WIB 08:17
    utc_dt = datetime(2026, 8, 6, 1, 17, 0)
    wib_dt = to_wib(utc_dt)
    assert wib_dt.hour == 8
    assert wib_dt.minute == 17
    assert wib_dt.strftime('%H:%M WIB') == "08:17 WIB"

def test_dashboard_route(client):
    response = client.get('/dashboard')
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Dashboard Monitoring" in html
    assert "Progress Laporan Rencana" in html
    assert "Progress Laporan Realisasi" in html

def test_dashboard_no_data(client):
    data = get_dashboard_data("2026-01-01")
    assert data['plan_submitted_count'] == 0
    assert data['plan_unsubmitted_count'] == 7
    assert data['plan_progress_percentage'] == 0.0

    assert data['real_submitted_count'] == 0
    assert data['real_unsubmitted_count'] == 7
    assert data['real_progress_percentage'] == 0.0

    assert data['plan_booking_formatted'] == "Rp 0"
    assert data['real_booking_formatted'] == "Rp 0"
    assert data['last_update'] is None

def test_dashboard_separate_plan_and_real_reports(client):
    # Step 1: Submit Rencana ONLY for Jambu
    raw_plan = "LAPORAN RENCANA BOOKING Jambu 15/08/2026\nRenbook: KUM 100, KUR 200"
    client.post('/parse', data={'source_page': 'rencana', 'raw_plan_text': raw_plan}, follow_redirects=True)
    client.post('/confirm', data={
        'plan_booking_kum_0': 100,
        'plan_booking_kur_0': 200,
        'report_date_0': '2026-08-15'
    }, follow_redirects=True)

    dash1 = get_dashboard_data("2026-08-15")
    assert dash1['plan_submitted_count'] == 1
    assert dash1['real_submitted_count'] == 0
    assert dash1['plan_booking_raw'] == 300
    assert dash1['plan_booking_formatted'] == "Rp 300.000.000"
    assert dash1['real_booking_raw'] == 0
    assert dash1['real_booking_formatted'] == "Rp 0"

    jambu_unit = next(u for u in dash1['unit_progress'] if u['code'] == '13308A')
    assert jambu_unit['has_plan'] is True
    assert jambu_unit['has_real'] is False

    # Step 2: Submit Realisasi ONLY for Ciluar
    raw_real = "LAPORAN Ciluar 15/08/2026\nBooking hari ini\nKum : 500 jt\nKur : 500 jt"
    client.post('/parse', data={'source_page': 'realisasi', 'raw_report_text': raw_real}, follow_redirects=True)
    client.post('/confirm', data={
        'booking_kum_0': 500,
        'booking_kur_0': 500,
        'report_date_0': '2026-08-15'
    }, follow_redirects=True)

    dash2 = get_dashboard_data("2026-08-15")
    assert dash2['plan_submitted_count'] == 1
    assert dash2['real_submitted_count'] == 1
    assert dash2['plan_booking_raw'] == 300
    assert dash2['real_booking_raw'] == 1000
    assert dash2['real_booking_formatted'] == "Rp 1.000.000.000"

    ciluar_unit = next(u for u in dash2['unit_progress'] if u['code'] == '13316A')
    assert ciluar_unit['has_plan'] is False
    assert ciluar_unit['has_real'] is True
