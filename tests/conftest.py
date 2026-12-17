import pytest
from app import create_app, db
from app.models.unit import Unit
from config import Config

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SECRET_KEY = 'test-secret-key'
    WTF_CSRF_ENABLED = False
    LOGIN_DISABLED = True

MASTER_UNITS = [
    {"code": "13301A", "official_name": "Bogor Kapten Muslihat 1", "display_order": 1},
    {"code": "13308A", "official_name": "Bogor Warung Jambu 1", "display_order": 2},
    {"code": "13315A", "official_name": "Bogor Pasar Anyar 1", "display_order": 3},
    {"code": "13316A", "official_name": "Bogor Ciluar 1", "display_order": 4},
    {"code": "13317A", "official_name": "Bogor Soleh Iskandar 1", "display_order": 5},
    {"code": "13382A", "official_name": "Bogor Bojong Gede 1", "display_order": 6},
    {"code": "13392A", "official_name": "Bogor Karadenan 1", "display_order": 7},
]

@pytest.fixture
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        # Seed 7 master units if not already auto-seeded
        if Unit.query.count() == 0:
            for u in MASTER_UNITS:
                unit = Unit(code=u["code"], official_name=u["official_name"], display_order=u["display_order"])
                db.session.add(unit)
            db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()
