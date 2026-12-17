import os
from flask import Flask
from flask_login import current_user
from config import Config
from app.extensions import db, migrate, login_manager, csrf
from app.commands import seed_units_command, seed_demo_users_command, create_user_command
from app.errors import register_error_handlers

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
    csrf.init_app(app)

    # Configure Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Silakan masuk terlebih dahulu untuk mengakses sistem.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return db.session.get(User, int(user_id))

    # Pastikan current_user tersedia di seluruh template Jinja2
    @app.context_processor
    def inject_current_user():
        return {'current_user': current_user}

    # Register CLI commands
    app.cli.add_command(seed_units_command)
    app.cli.add_command(seed_demo_users_command)
    app.cli.add_command(create_user_command)

    # Register error handlers
    register_error_handlers(app)

    # Register Blueprints
    from app.auth import auth_bp
    from app.reports.routes import reports_bp
    from app.recap.routes import recap_bp
    from app.dashboard.routes import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(recap_bp)

    return app
