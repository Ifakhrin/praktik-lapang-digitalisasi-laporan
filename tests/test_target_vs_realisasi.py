from datetime import date
from app.extensions import db
from app.models.unit import Unit
from app.models.daily_report import DailyReport
from app.dashboard.services import get_target_vs_realisation_data

def test_1_target_and_realisation_available(app):
    with app.app_context():
        unit = Unit.query.filter_by(code="13392A").first() # Karadenan
        report = DailyReport(
            report_date=date(2026, 8, 7),
            unit_id=unit.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_kum_amount=200,
            plan_booking_kur_amount=300,
            plan_booking_blended_amount=500, # Target 500
            booking_kum_amount=250,
            booking_kur_amount=200,
            booking_blended_amount=450, # Real 450
            raw_report_text="Test Report"
        )
        db.session.add(report)
        db.session.commit()

        data = get_target_vs_realisation_data(period='today', report_date_str='2026-08-07')
        assert data['booking']['target_raw'] == 500
        assert data['booking']['real_raw'] == 450
        assert data['booking']['pct'] == 90.0 # 450/500 * 100
        assert data['booking']['status'] == "Mendekati Target"

def test_2_target_available_realisation_zero(app):
    with app.app_context():
        unit = Unit.query.filter_by(code="13382A").first() # Bojong Gede
        report = DailyReport(
            report_date=date(2026, 8, 8),
            unit_id=unit.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_blended_amount=600,
            booking_blended_amount=0,
            raw_report_text="Test Report"
        )
        db.session.add(report)
        db.session.commit()

        data = get_target_vs_realisation_data(period='today', report_date_str='2026-08-08')
        assert data['booking']['target_raw'] == 600
        assert data['booking']['real_raw'] == 0
        assert data['booking']['pct'] == 0.0
        assert data['booking']['status'] == "Di Bawah Target"

def test_3_target_zero_safe_division(app):
    with app.app_context():
        unit = Unit.query.filter_by(code="13315A").first() # Pasar Anyar
        report = DailyReport(
            report_date=date(2026, 8, 9),
            unit_id=unit.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_blended_amount=0,
            booking_blended_amount=100,
            raw_report_text="Test Report"
        )
        db.session.add(report)
        db.session.commit()

        data = get_target_vs_realisation_data(period='today', report_date_str='2026-08-09')
        assert data['booking']['target_raw'] == 0
        assert data['booking']['pct'] is None
        assert data['booking']['status'] == "Target belum tersedia"

def test_4_no_realisation_submitted(app):
    with app.app_context():
        unit = Unit.query.filter_by(code="13316A").first() # Ciluar
        report = DailyReport(
            report_date=date(2026, 8, 10),
            unit_id=unit.id,
            has_plan_submitted=True,
            has_real_submitted=False, # Plan sent, real NOT sent
            plan_booking_blended_amount=300,
            booking_blended_amount=0,
            raw_report_text="Test Plan"
        )
        db.session.add(report)
        db.session.commit()

        data = get_target_vs_realisation_data(period='today', report_date_str='2026-08-10')
        u_data = next(u for u in data['unit_table'] if u['code'] == '13316A')
        assert u_data['has_real'] is False
        assert u_data['booking_status'] == "Belum Melapor"

def test_5_partial_units_reported(app):
    with app.app_context():
        unit1 = Unit.query.filter_by(code="13301A").first() # Kapten Muslihat
        unit2 = Unit.query.filter_by(code="13308A").first() # Warung Jambu

        # Unit 1 already reported real = 0
        rep1 = DailyReport(
            report_date=date(2026, 8, 11),
            unit_id=unit1.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_blended_amount=100,
            booking_blended_amount=0,
            raw_report_text="Report Unit 1"
        )
        # Unit 2 has NOT reported real
        rep2 = DailyReport(
            report_date=date(2026, 8, 11),
            unit_id=unit2.id,
            has_plan_submitted=True,
            has_real_submitted=False,
            plan_booking_blended_amount=100,
            booking_blended_amount=0,
            raw_report_text="Plan Unit 2"
        )
        db.session.add_all([rep1, rep2])
        db.session.commit()

        data = get_target_vs_realisation_data(period='today', report_date_str='2026-08-11')
        u1 = next(u for u in data['unit_table'] if u['code'] == '13301A')
        u2 = next(u for u in data['unit_table'] if u['code'] == '13308A')

        assert u1['has_real'] is True
        assert u1['booking_status'] == "Di Bawah Target" # Reported real 0
        assert u2['has_real'] is False
        assert u2['booking_status'] == "Belum Melapor" # Not reported

def test_6_filter_unit(app):
    with app.app_context():
        unit_km = Unit.query.filter_by(code="13301A").first()
        unit_wj = Unit.query.filter_by(code="13308A").first()

        rep1 = DailyReport(
            report_date=date(2026, 8, 12),
            unit_id=unit_km.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_blended_amount=400,
            booking_blended_amount=400,
            raw_report_text="KM"
        )
        rep2 = DailyReport(
            report_date=date(2026, 8, 12),
            unit_id=unit_wj.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_blended_amount=800,
            booking_blended_amount=800,
            raw_report_text="WJ"
        )
        db.session.add_all([rep1, rep2])
        db.session.commit()

        # Filter KM only
        data_km = get_target_vs_realisation_data(period='today', report_date_str='2026-08-12', selected_unit_id=unit_km.id)
        assert len(data_km['unit_table']) == 1
        assert data_km['unit_table'][0]['code'] == '13301A'
        assert data_km['booking']['target_raw'] == 400
        assert data_km['booking']['real_raw'] == 400

def test_7_filter_period(app):
    with app.app_context():
        unit = Unit.query.filter_by(code="13317A").first() # Soleh Iskandar

        rep_today = DailyReport(
            report_date=date(2026, 8, 13),
            unit_id=unit.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_blended_amount=100,
            booking_blended_amount=120,
            raw_report_text="R1"
        )
        rep_yesterday = DailyReport(
            report_date=date(2026, 8, 12),
            unit_id=unit.id,
            has_plan_submitted=True,
            has_real_submitted=True,
            plan_booking_blended_amount=200,
            booking_blended_amount=200,
            raw_report_text="R2"
        )
        db.session.add_all([rep_today, rep_yesterday])
        db.session.commit()

        # Today filter (2026-08-13)
        data_today = get_target_vs_realisation_data(period='today', report_date_str='2026-08-13')
        assert data_today['booking']['target_raw'] == 100
        assert data_today['booking']['real_raw'] == 120

        # Custom date range filter (2026-08-12 to 2026-08-13)
        data_custom = get_target_vs_realisation_data(
            period='custom',
            start_date_str='2026-08-12',
            end_date_str='2026-08-13'
        )
        assert data_custom['booking']['target_raw'] == 300
        assert data_custom['booking']['real_raw'] == 320

def test_8_and_9_independence_between_plan_and_real(client, app):
    # Step 1: Input Rencana
    raw_plan = "LAPORAN RENCANA BOOKING Karadenan 14/08/2026\nRenbook: KUM 300, KUR 200"
    client.post('/parse', data={'source_page': 'rencana', 'raw_plan_text': raw_plan}, follow_redirects=True)
    client.post('/confirm', data={
        'plan_booking_kum_0': 300,
        'plan_booking_kur_0': 200,
        'report_date_0': '2026-08-14'
    }, follow_redirects=True)

    with app.app_context():
        unit = Unit.query.filter_by(code="13392A").first()
        report = DailyReport.query.filter_by(report_date=date(2026, 8, 14), unit_id=unit.id).first()
        assert report.plan_booking_blended_amount == 500
        assert report.booking_blended_amount == 0 # Realisation unaffected by plan input!

    # Step 2: Input Realisasi
    raw_real = "LAPORAN Karadenan 14/08/2026\nBooking hari ini\nKum : 400 jt\nKur : 200 jt"
    client.post('/parse', data={'source_page': 'realisasi', 'raw_report_text': raw_real}, follow_redirects=True)
    client.post('/confirm', data={
        'booking_kum_0': 400,
        'booking_kur_0': 200,
        'report_date_0': '2026-08-14'
    }, follow_redirects=True)

    with app.app_context():
        report_updated = DailyReport.query.filter_by(report_date=date(2026, 8, 14), unit_id=unit.id).first()
        assert report_updated.plan_booking_blended_amount == 500 # Target unaffected by real input!
        assert report_updated.booking_blended_amount == 600
