import os
import re
import uuid
from datetime import date, datetime

from flask import (
    Blueprint, abort, current_app, redirect, render_template, request,
    send_from_directory, url_for,
)

from app.database import get_db
from app.routes.letters import get_letter_images

profile_bp = Blueprint('profile', __name__)

NAME_MAX = 60
BIO_MAX = 160
ADDRESS_MAX = 150
PRONOUNS_MAX = 20
CIVIL_STATUSES = ('Single', 'In a relationship', 'Married', 'Separated', 'Divorced', 'Widowed')
USERNAME_RE = re.compile(r'^[A-Za-z0-9_.]{3,30}$')
MAX_IMAGE_BYTES = 3 * 1024 * 1024

# Ready-made avatars shown in the "Edit avatar" window, in display order.
# To add one: put <id>.png (336px) and <id>-thumb.png (168px) in
# app/static/images/avatars/ and add a line here.
AVATAR_PRESETS = (
    ('bow', 'Girl with a pink bow'),
    ('strawberry', 'Girl holding a strawberry'),
    ('headphones', 'Girl with headphones'),
    ('glasses', 'Girl with glasses'),
    ('curly', 'Boy with curly hair'),
    ('serious', 'Boy with a serious look'),
)
PRESET_PREFIX = 'preset:'
UPLOAD_NAME_RE = re.compile(r'[0-9a-f]{32}\.(png|jpg|gif|webp)')
PHOTO_NAME_RE = re.compile(r'[A-Za-z0-9_-]+\.(png|jpe?g|gif|webp)', re.IGNORECASE)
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


def _preset_ids():
    return [preset_id for preset_id, _ in AVATAR_PRESETS]


def _current_preset(avatar):
    if avatar.startswith(PRESET_PREFIX) and avatar[len(PRESET_PREFIX):] in _preset_ids():
        return avatar[len(PRESET_PREFIX):]
    return None


def _avatar_url(avatar):
    preset = _current_preset(avatar)
    if preset:
        return url_for('static', filename=f'images/avatars/{preset}.png')
    if avatar.startswith(PRESET_PREFIX):
        return None  # a preset that no longer exists: fall back to initials
    return _upload_url(avatar)


@profile_bp.app_context_processor
def inject_navbar_avatar():
    profile = _get_profile()
    return {
        'navbar_avatar_url': _avatar_url(profile['avatar']) if profile else None,
    }


def _avatar_choices(avatar):
    selected = _current_preset(avatar)
    return [
        {
            'id': preset_id,
            'label': label,
            'thumb_url': url_for('static', filename=f'images/avatars/{preset_id}-thumb.png'),
            'selected': preset_id == selected,
        }
        for preset_id, label in AVATAR_PRESETS
    ]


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
        if (
            parsed.isoformat() != data['birthday']
            or parsed.year < 1900
            or parsed > date.today()
        ):
            return data, 'Please enter a valid birthday.'
    return data, None


def _letter_photos():
    rows = get_db().execute(
        'SELECT id, title, image FROM letters WHERE image IS NOT NULL '
        'ORDER BY created_at DESC, id DESC'
    ).fetchall()
    folder = os.path.join(current_app.root_path, 'static', 'uploads')
    photos = []
    for row in rows:
        for name in get_letter_images(row['image']):
            if not isinstance(name, str) or not PHOTO_NAME_RE.fullmatch(name):
                continue
            if os.path.isfile(os.path.join(folder, name)):
                photos.append({
                    'url': url_for('static', filename=f'uploads/{name}'),
                    'title': row['title'],
                })
    return photos


def _render_profile(profile, editing=False, picking_avatar=False, form_data=None,
                    error=None, status=200):
    tab = 'photos' if request.args.get('tab') == 'photos' else 'about'
    return render_template(
        'pages/profile.html',
        profile=profile,
        initials=_initials(profile['display_name']),
        avatar_url=_avatar_url(profile['avatar']),
        avatar_choices=_avatar_choices(profile['avatar']) if picking_avatar else [],
        picking_avatar=picking_avatar,
        cover_url=_upload_url(profile['cover']),
        birthday_display=_format_birthday(profile['birthday']),
        tab=tab,
        photos=_letter_photos() if tab == 'photos' else [],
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


def _replace_profile_image(column, new_value):
    """Point the profile at a new image and delete the old upload, if there was one."""
    db = get_db()
    previous = db.execute(f'SELECT {column} FROM profile WHERE id = 1').fetchone()[column]
    db.execute(f'UPDATE profile SET {column} = ? WHERE id = 1', (new_value,))
    db.commit()

    if previous and UPLOAD_NAME_RE.fullmatch(previous):
        try:
            os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], previous))
        except OSError:
            pass


def _save_profile_image(field, column, picking_avatar=False):
    def fail(message):
        return _render_profile(
            _get_profile(), picking_avatar=picking_avatar, error=message, status=400,
        )

    upload = request.files.get(field)
    if upload is None or not upload.filename:
        return fail('Please choose an image to upload.')

    data = upload.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        return fail('That image is too large (3 MB maximum).')
    extension = _image_type(data)
    if extension is None:
        return fail('Please upload a PNG, JPG, GIF or WebP image.')

    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)
    filename = f'{uuid.uuid4().hex}.{extension}'
    with open(os.path.join(folder, filename), 'wb') as saved:
        saved.write(data)

    _replace_profile_image(column, filename)
    return redirect(url_for('profile.profile', updated='1'))


@profile_bp.route('/profile/avatar', methods=['GET', 'POST'])
def choose_avatar():
    if request.method == 'GET':
        return _render_profile(_get_profile(), picking_avatar=True)

    if 'preset' in request.form:
        preset_id = request.form['preset']
        if preset_id not in _preset_ids():
            return _render_profile(
                _get_profile(), picking_avatar=True,
                error='Please choose one of the avatars.', status=400,
            )
        _replace_profile_image('avatar', PRESET_PREFIX + preset_id)
        return redirect(url_for('profile.profile', updated='1'))

    return _save_profile_image('avatar', 'avatar', picking_avatar=True)


@profile_bp.route('/profile/cover', methods=['POST'])
def upload_cover():
    return _save_profile_image('cover', 'cover')


@profile_bp.route('/uploads/<filename>')
def uploaded_file(filename):
    if not re.fullmatch(r'[0-9a-f]{32}\.(png|jpg|gif|webp)', filename):
        abort(404)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)
