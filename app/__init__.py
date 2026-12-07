from flask import Flask

def create_app():
    app = Flask(__name__)

    from app.routes.home import home_bp
    from app.routes.auth import auth_bp
    from app.routes.letters import letters_bp, write_letter_bp
    from app.routes.profile import profile_bp

    app.register_blueprint(home_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(letters_bp)
    app.register_blueprint(write_letter_bp)
    app.register_blueprint(profile_bp)

    return app