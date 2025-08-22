import os
import secrets
from werkzeug.utils import secure_filename
from flask import current_app

ALLOWED = {"png", "jpg", "jpeg", "gif", "webp"}

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED

def save_upload(file_storage, subfolder: str) -> str | None:
    """Sauver un fichier upload et renvoyer le nom stocké (ou None)."""
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_file(file_storage.filename):
        return None
    filename = secure_filename(file_storage.filename)
    # éviter collisions
    rand = secrets.token_hex(8)
    ext = filename.rsplit(".", 1)[1].lower()
    new_name = f"{rand}.{ext}"
    target_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    os.makedirs(target_dir, exist_ok=True)
    file_storage.save(os.path.join(target_dir, new_name))
    return new_name
