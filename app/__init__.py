import os
from flask import Flask
from .models import db, seed_if_empty
from .routes import bp

def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")

    # Config
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "SQLALCHEMY_DATABASE_URI", "sqlite:///../data/app.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = os.getenv("UPLOAD_FOLDER", "/app/uploads")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "ingredients"), exist_ok=True)
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "recipes"), exist_ok=True)

    # Init DB
    db.init_app(app)
    with app.app_context():
        db.create_all()
        seed_if_empty()

    # Blueprints / routes
    app.register_blueprint(bp)

    return app
