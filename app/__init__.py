import os
from flask import Flask
from config import Config
from app.extensions import db, migrate
from app.commands import seed_units_command
from app.errors import register_error_handlers

def _auto_migrate_schema(app):
    with app.app_context():
        try:
            db.create_all()
            from sqlalchemy import inspect, text
            from app.models.unit import Unit
            from app.commands import MASTER_UNITS

            # Auto Seed Master Units jika belum ada
            for u_data in MASTER_UNITS:
                unit = Unit.query.filter_by(code=u_data["code"]).first()
                if not unit:
                    db.session.add(Unit(
                        code=u_data["code"],
                        official_name=u_data["official_name"],
                        display_order=u_data["display_order"],
                        is_active=True
                    ))
            db.session.commit()

            inspector = inspect(db.engine)
            if 'daily_reports' in inspector.get_table_names():
                existing_cols = [c['name'] for c in inspector.get_columns('daily_reports')]
                new_cols = [
                    ('plan_booking_kum_amount', 'INTEGER NOT NULL DEFAULT 0'),
                    ('plan_booking_kur_amount', 'INTEGER NOT NULL DEFAULT 0'),
                    ('plan_booking_blended_amount', 'INTEGER NOT NULL DEFAULT 0'),
                    ('plan_collection_kum_amount', 'INTEGER NOT NULL DEFAULT 0'),
                    ('plan_collection_kur_amount', 'INTEGER NOT NULL DEFAULT 0'),
                    ('plan_collection_blended_amount', 'INTEGER NOT NULL DEFAULT 0'),
                    ('plan_restru_accounts', 'INTEGER'),
                    ('plan_restru_bade', 'INTEGER'),
                    ('plan_restru_notes', 'TEXT'),
                    ('has_plan_submitted', 'BOOLEAN NOT NULL DEFAULT 0'),
                    ('has_real_submitted', 'BOOLEAN NOT NULL DEFAULT 0'),
                ]
                with db.engine.connect() as conn:
                    for col_name, col_type in new_cols:
                        if col_name not in existing_cols:
                            conn.execute(text(f"ALTER TABLE daily_reports ADD COLUMN {col_name} {col_type}"))
                    conn.commit()
        except Exception:
            pass

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure instance folder exists
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Auto migrate schema for missing columns
    _auto_migrate_schema(app)

    # Register CLI commands
    app.cli.add_command(seed_units_command)

    # Register error handlers
    register_error_handlers(app)

    # Register Blueprints
    from app.reports.routes import reports_bp
    from app.recap.routes import recap_bp
    from app.dashboard.routes import dashboard_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(recap_bp)

    return app
