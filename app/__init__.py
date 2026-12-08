from flask import Flask
from config import Config
from .extensions import db, login_manager, csrf

def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    from . import models
    from .routes import main, auth
    app.register_blueprint(main)
    app.register_blueprint(auth)
    from datetime import date
    @app.context_processor
    def inject_globals():
        return {"today": date.today().isoformat()}
    with app.app_context():
        db.create_all()
        from .seed import seed
        seed()
    return app
