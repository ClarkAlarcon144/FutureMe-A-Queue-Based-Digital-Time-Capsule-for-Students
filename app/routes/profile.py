import os
import uuid

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)

from app.routes.auth import get_db


profile_bp = Blueprint('profile', __name__)

ALLOWED_IMAGE_SIGNATURES = {
    ".gif": (b"GIF87a", b"GIF89a"),
    ".jpeg": (b"\xff\xd8\xff",),
    ".jpg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".webp": (b"RIFF",),
}
MAX_PROFILE_IMAGE_SIZE = 5 * 1024 * 1024


@profile_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    account = get_db().execute(
        "SELECT profile_image FROM users WHERE email = ?",
        (session["user_email"],),
    ).fetchone()
    if account is None:
        return "Account not found.", 404

    if request.method == "POST":
        image = request.files.get("profile_image")
        extension = os.path.splitext(image.filename)[1].lower() if image else ""
        if image is None or not image.filename:
            flash("Choose an image to upload.", "error")
            return redirect(url_for("profile.profile"))
        if extension not in ALLOWED_IMAGE_SIGNATURES:
            flash("Choose a PNG, JPG, GIF, or WEBP image.", "error")
            return redirect(url_for("profile.profile"))

        image.stream.seek(0, os.SEEK_END)
        image_size = image.stream.tell()
        image.stream.seek(0)
        signature = image.stream.read(12)
        image.stream.seek(0)
        valid_signature = any(
            signature.startswith(allowed)
            for allowed in ALLOWED_IMAGE_SIGNATURES[extension]
        )
        if extension == ".webp":
            valid_signature = valid_signature and signature[8:12] == b"WEBP"
        if image_size > MAX_PROFILE_IMAGE_SIZE or not valid_signature:
            flash("Choose a valid image no larger than 5 MB.", "error")
            return redirect(url_for("profile.profile"))

        filename = f"{uuid.uuid4().hex}{extension}"
        upload_directory = current_app.config["PROFILE_UPLOAD_FOLDER"]
        os.makedirs(upload_directory, exist_ok=True)
        image.save(os.path.join(upload_directory, filename))

        get_db().execute(
            "UPDATE users SET profile_image = ? WHERE email = ?",
            (filename, session["user_email"]),
        )
        get_db().commit()
        session["profile_image"] = filename

        previous_image = account["profile_image"]
        if previous_image:
            previous_path = os.path.join(upload_directory, previous_image)
            if os.path.isfile(previous_path):
                os.remove(previous_path)

        flash("Profile picture updated.", "success")
        return redirect(url_for("profile.profile"))

    return render_template(
        'pages/profile.html',
        profile_image=account["profile_image"],
    )


@profile_bp.route("/profile/photo/<filename>")
def profile_photo(filename):
    return send_from_directory(
        current_app.config["PROFILE_UPLOAD_FOLDER"],
        filename,
    )
