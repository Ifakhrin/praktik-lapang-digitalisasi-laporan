def test_root_route_opens_dashboard(client):
    response = client.get('/')
    assert response.status_code == 200
    assert "Dashboard Monitoring" in response.get_data(as_text=True)

def test_index_route(client):
    response = client.get('/recap')
    assert response.status_code == 200
    assert "Sistem Rekap Laporan Harian" in response.get_data(as_text=True)
    assert "Tempel Laporan" in response.get_data(as_text=True)

def test_parse_and_confirm_flow(client):
    raw_text = """LAPORAN Jambu 27/07/2026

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

    # 1. Parse Laporan (POST /parse)
    response = client.post('/parse', data={'raw_report_text': raw_text}, follow_redirects=True)
    assert response.status_code == 200
    assert "Hasil Pembacaan Laporan" in response.get_data(as_text=True)
    assert "Bogor Warung Jambu 1" in response.get_data(as_text=True)

    # 2. Confirm and Save (POST /confirm)
    confirm_resp = client.post('/confirm', data={
        'booking_kum_0': 0,
        'booking_kur_0': 100,
        'collection_kum_0': 414,
        'collection_kur_0': 0,
        'leads_kum_0': 1,
        'leads_kur_0': 10,
        'report_date_0': '2026-07-27'
    }, follow_redirects=True)
    assert confirm_resp.status_code == 200
    assert "Rekap Laporan Harian" in confirm_resp.get_data(as_text=True)
    assert "414" in confirm_resp.get_data(as_text=True)

def test_excel_export(client):
    # Parse and save first
    raw_text = "LAPORAN Jambu 27/07/2026\nBooking hari ini\nKum : 0 jt\nKur : 100 jt"
    client.post('/parse', data={'raw_report_text': raw_text}, follow_redirects=True)
    client.post('/confirm', data={'booking_kum_0': 0, 'booking_kur_0': 100, 'report_date_0': '2026-07-27'}, follow_redirects=True)

    # Export Excel
    response = client.get('/recap/2026-07-27/export-excel')
    assert response.status_code == 200
    assert response.mimetype == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "Rekap_Laporan_Bogor2_2026-07-27.xlsx" in response.headers.get("Content-Disposition", "")

def test_export_excel_all(client):
    # Parse and save two different dates
    raw_text_1 = "LAPORAN Jambu 27/07/2026\nBooking hari ini\nKum : 0 jt\nKur : 100 jt"
    client.post('/parse', data={'raw_report_text': raw_text_1}, follow_redirects=True)
    client.post('/confirm', data={'booking_kum_0': 0, 'booking_kur_0': 100, 'report_date_0': '2026-07-27'}, follow_redirects=True)

    raw_text_2 = "LAPORAN Ciluar 28/07/2026\nBooking hari ini\nKum : 50 jt\nKur : 50 jt"
    client.post('/parse', data={'raw_report_text': raw_text_2}, follow_redirects=True)
    client.post('/confirm', data={'booking_kum_0': 50, 'booking_kur_0': 50, 'report_date_0': '2026-07-28'}, follow_redirects=True)

    # Export All Recaps Excel
    response = client.get('/recap/export-excel-all')
    assert response.status_code == 200
    assert response.mimetype == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "Rekap_Laporan_Bogor2_Semua_Tanggal.xlsx" in response.headers.get("Content-Disposition", "")

def test_delete_recap_routes(client):
    raw_text = "LAPORAN Jambu 27/07/2026\nBooking hari ini\nKum : 0 jt\nKur : 100 jt"
    client.post('/parse', data={'raw_report_text': raw_text}, follow_redirects=True)
    client.post('/confirm', data={'booking_kum_0': 0, 'booking_kur_0': 100, 'report_date_0': '2026-07-27'}, follow_redirects=True)

    # Delete All for date
    del_resp = client.post('/recap/2026-07-27/delete-all', follow_redirects=True)
    assert del_resp.status_code == 200
    assert "telah dihapus dari database" in del_resp.get_data(as_text=True)

def test_reset_route(client):
    client.post('/parse', data={'raw_report_text': 'LAPORAN Jambu 27/07/2026\nBooking hari ini\nKum : 0 jt'}, follow_redirects=True)
    response = client.post('/reset', follow_redirects=True)
    assert response.status_code == 200
    assert "Hasil parsing sementara telah dihapus" in response.get_data(as_text=True)

def test_wa_text_export(client):
    raw_text = "LAPORAN Jambu 27/07/2026\nBooking hari ini\nKum : 25 jt"
    client.post('/parse', data={'raw_report_text': raw_text}, follow_redirects=True)
    client.post('/confirm', data={'booking_kum_0': 25, 'report_date_0': '2026-07-27'}, follow_redirects=True)

    resp = client.get('/recap/2026-07-27/wa-text')
    assert resp.status_code == 200
    json_data = resp.get_json()
    assert 'text' in json_data
    assert "REKAP LAPORAN HARIAN BOGOR 2" in json_data['text']
    assert "2026-07-27" in json_data['text']

def test_backup_database_route(client):
    resp = client.get('/recap/backup-db')
    assert resp.status_code in (200, 302)

def test_edit_single_unit_report_route(client):
    from app.models.daily_report import DailyReport
    # 1. Parse and confirm initial report
    raw_text = "LAPORAN Jambu 27/07/2026\nBooking hari ini\nKum : 0 jt\nKur : 100 jt"
    client.post('/parse', data={'raw_report_text': raw_text}, follow_redirects=True)
    client.post('/confirm', data={'booking_kum_0': 0, 'booking_kur_0': 100, 'report_date_0': '2026-07-27'}, follow_redirects=True)

    report = DailyReport.query.first()
    assert report is not None

    # 2. Edit report via POST /recap/report/<id>/edit
    edit_resp = client.post(f'/recap/report/{report.id}/edit', data={
        'booking_kum_amount': 50,
        'booking_kur_amount': 150,
        'collection_kum_amount': 20,
        'collection_kur_amount': 30,
        'leads_kum': 5,
        'leads_kur': 15,
        'restru_accounts': 2,
        'restru_bade': 180,
        'restru_notes': "KUR 60/2A\nKUR 120/2B"
    }, follow_redirects=True)

    assert edit_resp.status_code == 200
    assert "telah diperbarui" in edit_resp.get_data(as_text=True)

    # 3. Check updated report fields
    updated_report = DailyReport.query.get(report.id)
    assert updated_report.booking_kum_amount == 50
    assert updated_report.booking_kur_amount == 150
    assert updated_report.booking_blended_amount == 200
    assert updated_report.restru_accounts == 2
    assert updated_report.restru_bade == 180
    assert updated_report.restru_notes == "KUR 60/2A\nKUR 120/2B"

    # 4. Check revision history recorded
    assert updated_report.revisions.count() == 1


def test_plan_and_multisheet_excel(client):
    from openpyxl import load_workbook
    import io

    raw_text = """LAPORAN Jambu 27/07/2026

Booking hari ini
Kum : 0 jt / 0 rek
Kur : 100 jt / 1 rek

Renbook besok
Kum : 50 jt / 1 rek
Kur : 200 jt / 2 rek

Upgrade penagihan hari ini
Kum : 10 jt / 1 rek
Kur : 20 jt / 2 rek"""

    client.post('/parse', data={'raw_report_text': raw_text}, follow_redirects=True)
    client.post('/confirm', data={
        'booking_kum_0': 0,
        'booking_kur_0': 100,
        'collection_kum_0': 10,
        'collection_kur_0': 20,
        'plan_booking_kum_0': 50,
        'plan_booking_kur_0': 200,
        'report_date_0': '2026-07-27'
    }, follow_redirects=True)

    # Test export excel has 2 sheets
    response = client.get('/recap/2026-07-27/export-excel')
    assert response.status_code == 200
    wb = load_workbook(io.BytesIO(response.data))
    sheet_names = wb.sheetnames
    assert "Rencana" in sheet_names
    assert "Realisasi" in sheet_names
    assert sheet_names[0] == "Rencana"
    assert sheet_names[1] == "Realisasi"


def test_dual_side_by_side_input_fields(client):
    raw_plan = """LAPORAN RENCANA BOOKING Jambu 27/07/2026
Renbook:
KUM: 50
KUR: 100"""

    raw_real = """LAPORAN Jambu 27/07/2026
Booking hari ini:
KUM: 40
KUR: 80"""

    # POST dengan 2 field input bersebelahan (raw_plan_text & raw_report_text)
    response = client.post('/parse', data={
        'raw_plan_text': raw_plan,
        'raw_report_text': raw_real
    }, follow_redirects=True)

    assert response.status_code == 200
    assert "Hasil Pembacaan Laporan" in response.get_data(as_text=True)
    assert "Bogor Warung Jambu 1" in response.get_data(as_text=True)


def test_rencana_and_realisasi_pages(client):
    # Test GET /rencana
    resp_plan = client.get('/rencana')
    assert resp_plan.status_code == 200
    assert "Input Laporan Rencana Booking" in resp_plan.get_data(as_text=True)

    # Test GET /realisasi
    resp_real = client.get('/realisasi')
    assert resp_real.status_code == 200
    assert "Input Laporan Realisasi Booking" in resp_real.get_data(as_text=True)


def test_sequential_plan_then_realization_no_overwrite(client):
    from app.models.daily_report import DailyReport
    from app.models.unit import Unit

    unit = Unit.query.filter_by(code='13308A').first()

    # Step 1: Submit Rencana only
    client.post('/parse', data={
        'source_page': 'rencana',
        'raw_plan_text': 'LAPORAN RENCANA BOOKING Jambu 05/08/2026\nRenbook: KUM 100, KUR 200'
    }, follow_redirects=True)

    client.post('/confirm', data={
        'plan_booking_kum_0': 100,
        'plan_booking_kur_0': 200,
        'plan_collection_kum_0': 0,
        'plan_collection_kur_0': 0,
        'booking_kum_0': 0,
        'booking_kur_0': 0,
        'collection_kum_0': 0,
        'collection_kur_0': 0,
        'leads_kum_0': 0,
        'leads_kur_0': 0,
        'report_date_0': '2026-08-05'
    }, follow_redirects=True)

    report = DailyReport.query.filter_by(unit_id=unit.id, report_date='2026-08-05').first()
    assert report is not None
    assert report.has_plan_submitted is True
    assert report.has_real_submitted is False
    assert report.plan_booking_blended_amount == 300
    assert report.booking_blended_amount == 0

    # Step 2: Submit Realisasi sequentially for the same unit and date
    client.post('/parse', data={
        'source_page': 'realisasi',
        'raw_report_text': 'LAPORAN Jambu 05/08/2026\nBooking: KUM 40, KUR 80'
    }, follow_redirects=True)

    client.post('/confirm', data={
        'plan_booking_kum_0': 0,
        'plan_booking_kur_0': 0,
        'plan_collection_kum_0': 0,
        'plan_collection_kur_0': 0,
        'booking_kum_0': 40,
        'booking_kur_0': 80,
        'collection_kum_0': 0,
        'collection_kur_0': 0,
        'leads_kum_0': 0,
        'leads_kur_0': 0,
        'report_date_0': '2026-08-05'
    }, follow_redirects=True)

    report_updated = DailyReport.query.filter_by(unit_id=unit.id, report_date='2026-08-05').first()
    assert report_updated.has_plan_submitted is True
    assert report_updated.has_real_submitted is True
    # Rencana data must NOT be overwritten!
    assert report_updated.plan_booking_blended_amount == 300
    # Realisasi data must now be saved!
    assert report_updated.booking_blended_amount == 120


def test_realisasi_only_submission_leaves_plan_empty(client):
    from app.models.daily_report import DailyReport
    from app.models.unit import Unit
    from app.recap.services import build_recap_data

    unit = Unit.query.filter_by(code='13392A').first()

    # Submit Realisasi ONLY for Karadenan
    client.post('/parse', data={
        'source_page': 'realisasi',
        'raw_report_text': 'LAPORAN Karadenan 06/08/2026\nBooking: KUM 30, KUR 70'
    }, follow_redirects=True)

    client.post('/confirm', data={
        'booking_kum_0': 30,
        'booking_kur_0': 70,
        'collection_kum_0': 0,
        'collection_kur_0': 0,
        'leads_kum_0': 0,
        'leads_kur_0': 0,
        'report_date_0': '2026-08-06'
    }, follow_redirects=True)

    report = DailyReport.query.filter_by(unit_id=unit.id, report_date='2026-08-06').first()
    assert report is not None
    assert report.has_real_submitted is True
    assert report.has_plan_submitted is False

    recap = build_recap_data('2026-08-06')
    kar_row = next(r for r in recap['unit_rows'] if r['code'] == '13392A')
    assert kar_row['has_real_report'] is True
    assert kar_row['has_plan_report'] is False
    assert kar_row['plan_booking_blended'] is None


def test_realisasi_input_does_not_pollute_parsed_with_db_plan(client):
    from app.models.daily_report import DailyReport
    from app.models.unit import Unit
    from flask import session

    unit = Unit.query.filter_by(code='13308A').first()

    # Step 1: Input Rencana = 150
    client.post('/parse', data={
        'source_page': 'rencana',
        'raw_plan_text': 'LAPORAN RENCANA BOOKING Jambu 10/08/2026\nRenbook: KUM 50, KUR 100'
    }, follow_redirects=True)
    client.post('/confirm', data={
        'plan_booking_kum_0': 50,
        'plan_booking_kur_0': 100,
        'report_date_0': '2026-08-10'
    }, follow_redirects=True)

    report_step1 = DailyReport.query.filter_by(unit_id=unit.id, report_date='2026-08-10').first()
    assert report_step1.has_plan_submitted is True
    assert report_step1.has_real_submitted is False
    assert report_step1.plan_booking_blended_amount == 150

    # Step 2: Input Realisasi = 80
    client.post('/parse', data={
        'source_page': 'realisasi',
        'raw_report_text': 'LAPORAN Jambu 10/08/2026\nBooking: KUM 30, KUR 50'
    }, follow_redirects=True)

    # Verify session preview_items in parse step ONLY contains has_real_submitted=True, has_plan_submitted=False
    with client.session_transaction() as sess:
        preview_items = sess.get('preview_items', [])
        assert len(preview_items) == 1
        item = preview_items[0]
        assert item['has_real_submitted'] is True
        assert item['has_plan_submitted'] is False
        assert item['plan_booking']['blended_amount'] == 0

    client.post('/confirm', data={
        'booking_kum_0': 30,
        'booking_kur_0': 50,
        'report_date_0': '2026-08-10'
    }, follow_redirects=True)

    report_step2 = DailyReport.query.filter_by(unit_id=unit.id, report_date='2026-08-10').first()
    assert report_step2.has_plan_submitted is True
    assert report_step2.has_real_submitted is True
    assert report_step2.plan_booking_blended_amount == 150
    assert report_step2.booking_blended_amount == 80







