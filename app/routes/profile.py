import os
import re
import uuid
from datetime import date

from flask import (
    Blueprint, abort, current_app, redirect, render_template, request,
    send_from_directory, url_for,
)

from app.database import get_db

profile_bp = Blueprint('profile', __name__)

NAME_MAX = 60
BIO_MAX = 160
ADDRESS_MAX = 150
PRONOUNS_MAX = 20
CIVIL_STATUSES = ('Single', 'In a relationship', 'Married', 'Separated', 'Divorced', 'Widowed')
USERNAME_RE = re.compile(r'^[A-Za-z0-9_.]{3,30}$')
MAX_IMAGE_BYTES = 3 * 1024 * 1024
PROFILE_FIELDS = (
    'display_name', 'username', 'bio', 'address', 'birthday',
    'civil_status', 'pronouns', 'avatar', 'cover', 'created_at',
)


def _get_profile():
    return get_db().execute(
        f'SELECT {", ".join(PROFILE_FIELDS)} FROM profile WHERE id = 1'
    ).fetchone()


def _initials(name):
    parts = name.split()
    if not parts:
        return '?'
    return ''.join(part[0] for part in parts[:2]).upper()


def _format_birthday(value):
    if not value:
        return ''
    parsed = date.fromisoformat(value)
    return f'{parsed:%B} {parsed.day}, {parsed.year}'


def _upload_url(filename):
    return url_for('profile.uploaded_file', filename=filename) if filename else None


def _profile_form_data():
    form = request.form
    data = {
        'display_name': form.get('display-name', '').strip(),
        'username': form.get('username', '').strip().lstrip('@'),
        'bio': form.get('bio', '').strip(),
        'address': form.get('address', '').strip(),
        'birthday': form.get('birthday', '').strip(),
        'civil_status': form.get('civil-status', '').strip(),
        'pronouns': form.get('pronouns', '').strip(),
    }
    if not data['display_name']:
        return data, 'Please enter your name.'
    if len(data['display_name']) > NAME_MAX:
        return data, f'Name can be up to {NAME_MAX} characters.'
    if data['username'] and not USERNAME_RE.match(data['username']):
        return data, 'Username must be 3-30 characters: letters, numbers, underscores or periods.'
    if len(data['bio']) > BIO_MAX:
        return data, f'Bio can be up to {BIO_MAX} characters.'
    if len(data['address']) > ADDRESS_MAX:
        return data, f'Address can be up to {ADDRESS_MAX} characters.'
    if len(data['pronouns']) > PRONOUNS_MAX:
        return data, f'Pronouns can be up to {PRONOUNS_MAX} characters.'
    if data['civil_status'] and data['civil_status'] not in CIVIL_STATUSES:
        return data, 'Please choose a civil status from the list.'
    if data['birthday']:
        try:
            parsed = date.fromisoformat(data['birthday'])
        except ValueError:
            return data, 'Please enter a valid birthday.'
        if parsed.isoformat() != data['birthday'] or parsed.year < 1900 or parsed > date.today():
            return data, 'Please enter a valid birthday.'
    return data, None


def _render_profile(profile, editing=False, form_data=None, error=None, status=200):
    tab = 'photos' if request.args.get('tab') == 'photos' else 'about'
    return render_template(
        'pages/profile.html',
        profile=profile,
        initials=_initials(profile['display_name']),
        avatar_url=_upload_url(profile['avatar']),
        cover_url=_upload_url(profile['cover']),
        birthday_display=_format_birthday(profile['birthday']),
        tab=tab,
        editing=editing,
        form_data=form_data or {},
        error=error,
        updated=request.args.get('updated') == '1',
        civil_statuses=CIVIL_STATUSES,
        limits={'name': NAME_MAX, 'bio': BIO_MAX, 'address': ADDRESS_MAX, 'pronouns': PRONOUNS_MAX},
    ), status


@profile_bp.route('/profile')
def profile():
    return _render_profile(_get_profile())


@profile_bp.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    current = _get_profile()

    if request.method == 'POST':
        form_data, error = _profile_form_data()
        if error:
            return _render_profile(
                current, editing=True, form_data=form_data, error=error, status=400,
            )

        db = get_db()
        db.execute(
            'UPDATE profile SET display_name = ?, username = ?, bio = ?, address = ?, '
            'birthday = ?, civil_status = ?, pronouns = ? WHERE id = 1',
            (
                form_data['display_name'], form_data['username'], form_data['bio'],
                form_data['address'], form_data['birthday'], form_data['civil_status'],
                form_data['pronouns'],
            ),
        )
        db.commit()
        return redirect(url_for('profile.profile', updated='1'))

    return _render_profile(current, editing=True, form_data=dict(current))


def _image_type(data):
    """Identify an image by its first bytes, not by the filename the browser sent."""
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if data.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return 'gif'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'webp'
    return None


def _save_profile_image(field, column):
    upload = request.files.get(field)
    if upload is None or not upload.filename:
        return _render_profile(
            _get_profile(), error='Please choose an image to upload.', status=400,
        )

    data = upload.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        return _render_profile(
            _get_profile(), error='That image is too large (3 MB maximum).', status=400,
        )
    extension = _image_type(data)
    if extension is None:
        return _render_profile(
            _get_profile(), error='Please upload a PNG, JPG, GIF or WebP image.', status=400,
        )

    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)
    filename = f'{uuid.uuid4().hex}.{extension}'
    with open(os.path.join(folder, filename), 'wb') as saved:
        saved.write(data)

    db = get_db()
    previous = db.execute(f'SELECT {column} FROM profile WHERE id = 1').fetchone()[column]
    db.execute(f'UPDATE profile SET {column} = ? WHERE id = 1', (filename,))
    db.commit()

    if previous:
        try:
            os.remove(os.path.join(folder, os.path.basename(previous)))
        except OSError:
            pass
    return redirect(url_for('profile.profile', updated='1'))


@profile_bp.route('/profile/avatar', methods=['POST'])
def upload_avatar():
    return _save_profile_image('avatar', 'avatar')


@profile_bp.route('/profile/cover', methods=['POST'])
def upload_cover():
    return _save_profile_image('cover', 'cover')


@profile_bp.route('/uploads/<filename>')
def uploaded_file(filename):
    if not re.fullmatch(r'[0-9a-f]{32}\.(png|jpg|gif|webp)', filename):
        abort(404)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)
