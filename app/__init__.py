from flask import Flask
import os


def create_app(test_config=None):
    app = Flask(__name__)
<<<<<<< HEAD
    app.config.from_mapping(
        DATABASE=os.path.join(app.instance_path, 'futureme.sqlite3'),
        UPLOAD_FOLDER=os.path.join(app.instance_path, 'uploads'),
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)
=======
    app.config["SECRET_KEY"] = "futureme-development-secret"
>>>>>>> 88fce69 (Implemented account creation funtion)

    from app.routes.home import home_bp
    from app.routes.auth import auth_bp, init_db
    from app.routes.letters import letters_bp, write_letter_bp
    from app.routes.profile import profile_bp

    init_db(app)

    app.register_blueprint(home_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(letters_bp)
    app.register_blueprint(write_letter_bp)
    app.register_blueprint(profile_bp)

    from app import database
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    database.init_app(app)

    return app