
from datetime import date
from app import create_app
from app.extensions import db
from app.models.unit import Unit
from app.models.user import User
from app.models.daily_report import DailyReport
from config import Config
class ManualInputTestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SECRET_KEY = 'kunci-khusus-pengujian'
    WTF_CSRF_ENABLED = False
    LOGIN_DISABLED = False
def test_input_rencana_dan_realisasi():
    app = create_app(ManualInputTestConfig)
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        unit = Unit(code='13301A', official_name='Unit Pengujian', display_order=1)
        db.session.add(unit)
        db.session.flush()
        sgp = User(username='sgp_pengujian', role='SGP', unit_id=unit.id, is_active=True)
        sgp.set_password('password-khusus-test')
        db.session.add(sgp)
        db.session.commit()
        client = app.test_client()
        login = client.post('/auth/login', data={'username': 'sgp_pengujian', 'password': 'password-khusus-test'})
        assert login.status_code == 302
        data_rencana = {
            'report_date': '2026-11-12',
            'plan_booking_kum': '10',
            'plan_booking_kur': '20',
            'plan_collection_kum': '30',
            'plan_collection_kur': '40',
            'plan_restru_accounts': '2',
            'plan_restru_bade': '5',
            'plan_restru_notes': 'Data fiktif'
        }
        response = client.post('/rencana/input-langsung', data=data_rencana)
        assert response.status_code == 302
        assert client.get('/rencana/input-langsung/preview').status_code == 200
        response = client.post('/rencana/input-langsung/simpan')
        assert response.status_code == 302
        laporan = DailyReport.query.filter_by(unit_id=unit.id, report_date=date(2026, 11, 12)).one()
        assert laporan.has_plan_submitted is True
        assert laporan.has_real_submitted is False
        assert laporan.plan_booking_blended_amount == 30
        assert laporan.plan_collection_blended_amount == 70
        data_realisasi = {
            'report_date': '2026-11-12',
            'real_booking_kum': '100',
            'real_booking_kur': '200',
            'real_collection_kum': '50',
            'real_collection_kur': '60',
            'real_leads_kum': '3',
            'real_leads_kur': '4',
            'real_restru_accounts': '1',
            'real_restru_bade': '2',
            'real_restru_notes': 'Data fiktif'
        }
        response = client.post('/realisasi/input-langsung', data=data_realisasi)
        assert response.status_code == 302
        assert client.get('/realisasi/input-langsung/preview').status_code == 200
        response = client.post('/realisasi/input-langsung/simpan')
        assert response.status_code == 302
        db.session.expire_all()
        laporan = DailyReport.query.filter_by(unit_id=unit.id, report_date=date(2026, 11, 12)).one()
        assert laporan.has_plan_submitted is True
        assert laporan.has_real_submitted is True
        assert laporan.plan_booking_blended_amount == 30
        assert laporan.plan_collection_blended_amount == 70
        assert laporan.booking_blended_amount == 300
        assert laporan.collection_blended_amount == 110
        assert laporan.leads_total == 7
        laporan.real_validation_status = 'validated'
        db.session.commit()
        data_realisasi['real_booking_kum'] = '999'
        response = client.post('/realisasi/input-langsung', data=data_realisasi)
        assert response.status_code == 302
        db.session.expire_all()
        laporan = DailyReport.query.filter_by(unit_id=unit.id, report_date=date(2026, 11, 12)).one()

        assert laporan.booking_kum_amount == 100
        from app.models.report_revision import ReportRevision
        laporan.real_validation_status = 'pending'
        db.session.commit()
        response = client.post('/realisasi/input-langsung', data=data_realisasi)
        assert response.status_code == 302
        assert client.get('/realisasi/input-langsung/preview').status_code == 200
        response = client.post('/realisasi/input-langsung/simpan')
        assert response.status_code == 302
        db.session.expire_all()
        laporan = DailyReport.query.filter_by(unit_id=unit.id, report_date=date(2026, 11, 12)).one()
        assert laporan.booking_kum_amount == 100
        assert ReportRevision.query.filter_by(daily_report_id=laporan.id).count() == 0
        response = client.post('/realisasi/input-langsung/simpan', data={'replace_existing': 'yes'})
        assert response.status_code == 302
        db.session.expire_all()
        laporan = DailyReport.query.filter_by(unit_id=unit.id, report_date=date(2026, 11, 12)).one()
        assert laporan.booking_kum_amount == 999
        assert laporan.plan_booking_blended_amount == 30
        assert ReportRevision.query.filter_by(daily_report_id=laporan.id).count() == 1

        unit_lain = Unit(code='13301B', official_name='Unit Pengujian Kedua', display_order=2)
        db.session.add(unit_lain)
        db.session.flush()
        sgp_lain = User(username='sgp_pengujian_kedua', role='SGP', unit_id=unit_lain.id, is_active=True)
        sgp_lain.set_password('password-khusus-test-kedua')
        db.session.add(sgp_lain)
        db.session.commit()
        logout_pertama = client.get('/auth/logout')
        assert logout_pertama.status_code == 302
        client_lain = app.test_client()
        login_lain = client_lain.post('/auth/login', data={'username': 'sgp_pengujian_kedua', 'password': 'password-khusus-test-kedua'})
        assert login_lain.status_code == 302
        with client_lain.session_transaction() as sesi:
            assert sesi.get('_user_id') == str(sgp_lain.id), 'Login SGP kedua tidak berhasil'
        data_rencana_lain = dict(data_rencana)
        data_rencana_lain['unit_id'] = str(unit.id)
        response = client_lain.post('/rencana/input-langsung', data=data_rencana_lain)
        assert response.status_code == 302
        response = client_lain.post('/rencana/input-langsung/simpan')
        print('STATUS SIMPAN UNIT KEDUA:', response.status_code)
        print('ARAH REDIRECT:', response.headers.get('Location'))
        with client_lain.session_transaction() as sesi:
            print('PESAN APLIKASI:', sesi.get('_flashes'))
            print('PREVIEW MASIH ADA:', bool(sesi.get('manual_plan_preview')))
        print('ID UNIT PERTAMA:', unit.id)
        print('ID UNIT KEDUA:', unit_lain.id)
        print('DATA LAPORAN:', [(r.unit_id, str(r.report_date)) for r in DailyReport.query.all()])
        assert response.status_code == 302
        db.session.expire_all()
        db.session.expire_all()
        laporan_unit_asli = DailyReport.query.filter_by(unit_id=unit.id, report_date=date(2026, 11, 12)).one()
        laporan_unit_lain = DailyReport.query.filter_by(unit_id=unit_lain.id, report_date=date(2026, 11, 12)).one()
        assert laporan_unit_asli.plan_booking_blended_amount == 30
        assert laporan_unit_lain.plan_booking_blended_amount == 30
        data_realisasi_lain = dict(data_realisasi)
        data_realisasi_lain['unit_id'] = str(unit.id)
        response = client_lain.post('/realisasi/input-langsung', data=data_realisasi_lain)
        assert response.status_code == 302
        assert client_lain.get('/realisasi/input-langsung/preview').status_code == 200
        response = client_lain.post('/realisasi/input-langsung/simpan')
        assert response.status_code == 302
        db.session.expire_all()
        laporan_unit_asli = DailyReport.query.filter_by(unit_id=unit.id, report_date=date(2026, 11, 12)).one()
        laporan_unit_lain = DailyReport.query.filter_by(unit_id=unit_lain.id, report_date=date(2026, 11, 12)).one()
        assert laporan_unit_asli.booking_kum_amount == 999
        assert laporan_unit_lain.booking_kum_amount == 999
        assert DailyReport.query.filter_by(report_date=date(2026, 11, 12)).count() == 2
        db.session.remove()

def test_cao_dan_mbcm_tidak_bisa_input_langsung():
    app = create_app(ManualInputTestConfig)
    with app.app_context():
        db.create_all()
        for role in ('CAO', 'MBCM'):
            username = f'pengujian_{role.lower()}'
            user = User(username=username, role=role, is_active=True)
            user.set_password('password-khusus-pengujian')
            db.session.add(user)
        db.session.commit()
        for role in ('CAO', 'MBCM'):
            client = app.test_client()
            username = f'pengujian_{role.lower()}'
            login = client.post('/auth/login', data={'username': username, 'password': 'password-khusus-pengujian'})
            assert login.status_code == 302
            halaman = (
                '/rencana/input-langsung',
                '/rencana/input-langsung/preview',
                '/realisasi/input-langsung',
                '/realisasi/input-langsung/preview'
            )
            for url in halaman:
                response = client.get(url)
                assert response.status_code == 403, f'{role} dapat membuka {url}'
            proses = (
                '/rencana/input-langsung',
                '/rencana/input-langsung/simpan',
                '/realisasi/input-langsung',
                '/realisasi/input-langsung/simpan'
            )
            for url in proses:
                response = client.post(url, data={})
                assert response.status_code == 403, f'{role} dapat mengirim data ke {url}'
        db.session.remove()
