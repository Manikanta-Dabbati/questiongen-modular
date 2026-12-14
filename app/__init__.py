from flask import Flask
from flask_bootstrap import Bootstrap
from config import config_by_name
from .database import init_db

bootstrap = Bootstrap()

def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    bootstrap.init_app(app)

    with app.app_context():
        init_db(app)

    # Register Blueprints
    from .routes.auth import auth_bp
    from .routes.core import core_bp
    from .routes.user import user_bp
    from .routes.mcq import mcq_bp
    from .routes.contest import contest_bp
    from .routes.admin import admin_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(core_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(mcq_bp)
    app.register_blueprint(contest_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')

    return app