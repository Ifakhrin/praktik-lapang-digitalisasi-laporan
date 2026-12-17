import pytest
from app import create_app, db
from app.models.user import User
from app.models.unit import Unit
from app.models.daily_report import DailyReport
from config import Config
from datetime import date

class AuthTestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SECRET_KEY = 'test-auth-secret-key'
    WTF_CSRF_ENABLED = False
    LOGIN_DISABLED = False  # Aktifkan proteksi login penuh untuk pengujian autentikasi

@pytest.fixture
def auth_app():
    app = create_app(AuthTestingConfig)
    with app.app_context():
        db.create_all()
        # Seed 2 Master Units
        unit_muslihat = Unit(code="13301A", official_name="Bogor Kapten Muslihat 1", display_order=1)
        unit_jambu = Unit(code="13308A", official_name="Bogor Warung Jambu 1", display_order=2)
        db.session.add_all([unit_muslihat, unit_jambu])
        db.session.commit()

        # Seed Demo Users
        sgp_user = User(username="sgp_muslihat", full_name="SGP Muslihat", role="SGP", unit_id=unit_muslihat.id, is_active=True)
        sgp_user.set_password("password123")

        sgp_jambu = User(username="sgp_jambu", full_name="SGP Jambu", role="SGP", unit_id=unit_jambu.id, is_active=True)
        sgp_jambu.set_password("password123")

        cao_user = User(username="cao_cluster", full_name="CAO Bogor 2", role="CAO", unit_id=None, is_active=True)
        cao_user.set_password("password123")

        mbcm_user = User(username="mbcm_cluster", full_name="MBCM Bogor 2", role="MBCM", unit_id=None, is_active=True)
        mbcm_user.set_password("password123")

        inactive_user = User(username="user_nonaktif", full_name="User Nonaktif", role="SGP", unit_id=unit_muslihat.id, is_active=False)
        inactive_user.set_password("password123")

        db.session.add_all([sgp_user, sgp_jambu, cao_user, mbcm_user, inactive_user])
        db.session.commit()

        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def auth_client(auth_app):
    return auth_app.test_client()


# -------------------------------------------------------------------------
# 1. PENGUJIAN PASSWORD HASHING
# -------------------------------------------------------------------------
def test_password_hashing(auth_app):
    with auth_app.app_context():
        user = User.query.filter_by(username="sgp_muslihat").first()
        assert user.password_hash != "password123"
        assert user.password_hash.startswith("scrypt:") or user.password_hash.startswith("pbkdf2:")
        assert user.check_password("password123") is True
        assert user.check_password("wrongpassword") is False


# -------------------------------------------------------------------------
# 2. PENGUJIAN LOGIN BERHASIL, GAGAL, DAN USER NONAKTIF
# -------------------------------------------------------------------------
def test_login_success_and_logout(auth_client):
    # Login berhasil
    resp = auth_client.post('/auth/login', data={'username': 'sgp_muslihat', 'password': 'password123'}, follow_redirects=True)
    assert resp.status_code == 200
    assert "Selamat datang kembali, SGP Muslihat" in resp.get_data(as_text=True)

    # Logout berhasil
    logout_resp = auth_client.post('/auth/logout', follow_redirects=True)
    assert logout_resp.status_code == 200
    assert "Anda telah berhasil keluar dari sistem" in logout_resp.get_data(as_text=True)

def test_login_invalid_password(auth_client):
    resp = auth_client.post('/auth/login', data={'username': 'sgp_muslihat', 'password': 'passwordsalah'}, follow_redirects=True)
    assert resp.status_code == 200
    assert "Username atau password tidak sesuai" in resp.get_data(as_text=True)

def test_login_nonexistent_user(auth_client):
    resp = auth_client.post('/auth/login', data={'username': 'user_tidak_ada', 'password': 'password123'}, follow_redirects=True)
    assert resp.status_code == 200
    assert "Username atau password tidak sesuai" in resp.get_data(as_text=True)

def test_login_inactive_user(auth_client):
    resp = auth_client.post('/auth/login', data={'username': 'user_nonaktif', 'password': 'password123'}, follow_redirects=True)
    assert resp.status_code == 200
    assert "Akun Anda sedang dinonaktifkan" in resp.get_data(as_text=True)


# -------------------------------------------------------------------------
# 3. PENGUJIAN AKSES TANPA LOGIN (PROTEKSI REDIRECT KE /auth/login)
# -------------------------------------------------------------------------
def test_unauthenticated_access_redirects_to_login(auth_client):
    # Akses dashboard tanpa login dialihkan ke login
    resp = auth_client.get('/', follow_redirects=False)
    assert resp.status_code == 302
    assert '/auth/login' in resp.headers['Location']

    # Akses recap tanpa login dialihkan ke login
    resp_recap = auth_client.get('/recap', follow_redirects=False)
    assert resp_recap.status_code == 302
    assert '/auth/login' in resp_recap.headers['Location']

    # Akses input rencana tanpa login dialihkan ke login
    resp_ren = auth_client.get('/rencana', follow_redirects=False)
    assert resp_ren.status_code == 302
    assert '/auth/login' in resp_ren.headers['Location']


# -------------------------------------------------------------------------
# 4. PENGUJIAN PEMBATASAN ROLE MBCM (MONITORING ONLY / TIDAK BISA UBAH DATA)
# -------------------------------------------------------------------------
def test_mbcm_role_permissions(auth_client):
    # Login sebagai MBCM
    auth_client.post('/auth/login', data={'username': 'mbcm_cluster', 'password': 'password123'}, follow_redirects=True)

    # MBCM BISA melihat Dashboard
    dash_resp = auth_client.get('/dashboard')
    assert dash_resp.status_code == 200

    # MBCM BISA melihat Rekap Harian
    recap_resp = auth_client.get('/recap')
    assert recap_resp.status_code == 200

    # MBCM BISA mengunduh Excel
    excel_resp = auth_client.get('/recap/export-excel-all')
    assert excel_resp.status_code == 200

    # MBCM DILARANG mengakses form input Rencana & Realisasi
    ren_resp = auth_client.get('/rencana')
    assert ren_resp.status_code == 403

    real_resp = auth_client.get('/realisasi')
    assert real_resp.status_code == 403

    # MBCM DILARANG melakukan parse laporan
    parse_resp = auth_client.post('/parse', data={'raw_report_text': 'LAPORAN Muslihat 20/10/2026\nBooking hari ini\nKum : 10 jt'})
    assert parse_resp.status_code == 403

    # MBCM DILARANG melakukan confirm laporan
    conf_resp = auth_client.post('/confirm', data={})
    assert conf_resp.status_code == 403

    # MBCM DILARANG melakukan reset session
    reset_resp = auth_client.post('/reset')
    assert reset_resp.status_code == 403


# -------------------------------------------------------------------------
# 5. PENGUJIAN PEMBATASAN UNIT SGP (ISOLASI UNIT)
# -------------------------------------------------------------------------
def test_sgp_unit_isolation(auth_app, auth_client):
    # Buat laporan eksisting untuk unit Jambu di DB
    with auth_app.app_context():
        unit_j = Unit.query.filter_by(code="13308A").first()
        unit_m = Unit.query.filter_by(code="13301A").first()
        rep_jambu = DailyReport(
            report_date=date(2026, 10, 20),
            unit_id=unit_j.id,
            booking_kum_amount=50,
            booking_kur_amount=50,
            booking_blended_amount=100,
            raw_report_text="LAPORAN Jambu",
            has_real_submitted=True
        )
        rep_muslihat = DailyReport(
            report_date=date(2026, 10, 20),
            unit_id=unit_m.id,
            booking_kum_amount=30,
            booking_kur_amount=30,
            booking_blended_amount=60,
            raw_report_text="LAPORAN Muslihat",
            has_real_submitted=True
        )
        db.session.add_all([rep_jambu, rep_muslihat])
        db.session.commit()
        jambu_id = rep_jambu.id
        muslihat_id = rep_muslihat.id

    # Login sebagai SGP Muslihat
    auth_client.post('/auth/login', data={'username': 'sgp_muslihat', 'password': 'password123'}, follow_redirects=True)

    # SGP Muslihat mencoba EDIT laporan unit Jambu -> DITOLAK 403
    edit_resp = auth_client.post(f'/recap/report/{jambu_id}/edit', data={'booking_kum_amount': 999})
    assert edit_resp.status_code == 403

    # SGP Muslihat mencoba DELETE laporan unit Jambu -> DITOLAK 403
    del_resp = auth_client.post(f'/recap/report/{jambu_id}/delete')
    assert del_resp.status_code == 403

    # SGP Muslihat EDIT laporan unit Muslihat sendiri -> DIIZINKAN 302/200
    edit_own = auth_client.post(f'/recap/report/{muslihat_id}/edit', data={'booking_kum_amount': 88}, follow_redirects=True)
    assert edit_own.status_code == 200

    # SGP Muslihat mencoba parse laporan unit Jambu -> DITOLAK status GAGAL di preview
    parse_resp = auth_client.post('/parse', data={
        'raw_report_text': 'LAPORAN Jambu 20/10/2026\nBooking hari ini\nKum : 10 jt'
    }, follow_redirects=True)
    assert "Akses Ditolak: Anda terdaftar sebagai SGP Bogor Kapten Muslihat 1" in parse_resp.get_data(as_text=True)


# -------------------------------------------------------------------------
# 6. PENGUJIAN ENDPOINT TERLARANG (BACKUP DB & DELETE ALL)
# -------------------------------------------------------------------------
def test_dangerous_endpoints_blocked_for_operational_roles(auth_client):
    roles = [
        ('sgp_muslihat', 'password123'),
        ('cao_cluster', 'password123'),
        ('mbcm_cluster', 'password123')
    ]

    for username, pwd in roles:
        auth_client.post('/auth/login', data={'username': username, 'password': pwd}, follow_redirects=True)

        # GET /recap/backup-db DITOLAK 403
        resp_backup = auth_client.get('/recap/backup-db')
        assert resp_backup.status_code == 403, f"backup-db should be 403 for {username}"

        # POST /recap/<date>/delete-all DITOLAK 403
        resp_del_all = auth_client.post('/recap/2026-10-20/delete-all')
        assert resp_del_all.status_code == 403, f"delete-all should be 403 for {username}"

        auth_client.post('/auth/logout', follow_redirects=True)
