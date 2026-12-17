import json

from datetime import date, datetime

from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from app.database import get_db

from .letter_queue import LetterQueue

from pathlib import Path
from uuid import uuid4

from flask import current_app
from werkzeug.utils import secure_filename

letters_bp = Blueprint('letters', __name__)
write_letter_bp = Blueprint('write-letter', __name__)

MAX_LETTER_IMAGES = 4


def _letter_form_data():
    receive_date = request.form.get('date', '').strip()

    form_data = {
        'title': request.form.get('letter-title', '').strip(),
        'receive_date': receive_date,
        'content': request.form.get('letter-content', '').strip(),
    }

    if not all(form_data.values()) or len(form_data['title']) > 120:
        return form_data, 'Enter a title (up to 120 characters), delivery date and time, and letter.'

    try:
        if 'T' in form_data['receive_date']:
            parsed_datetime = datetime.strptime(
                form_data['receive_date'], '%Y-%m-%dT%H:%M'
            )
        else:
            parsed_date = datetime.strptime(
                form_data['receive_date'], '%Y-%m-%d'
            ).date()
            if parsed_date == datetime.now().date():
                parsed_datetime = datetime.now().replace(second=0, microsecond=0)
            else:
                parsed_datetime = datetime.combine(parsed_date, datetime.min.time())
    except ValueError:
        return form_data, 'Please enter a valid delivery date and time.'

    if 'T' in form_data['receive_date'] and parsed_datetime < datetime.now().replace(second=0, microsecond=0):
        return form_data, 'You cannot choose a date or time in the past.'

    form_data['receive_date'] = parsed_datetime.isoformat(timespec='minutes')

    return form_data, None

def get_letter_images(image_data):
    if not image_data:
        return []

    try:
        images = json.loads(image_data)

        if isinstance(images, list):
            return images

    except (json.JSONDecodeError, TypeError):
        pass

    # Support older letters containing only one filename
    return [image_data]

@letters_bp.route('/write-letter', methods=['GET', 'POST'])
def write_letter():
    now = datetime.now().strftime('%Y-%m-%dT%H:%M')

    if request.method == 'POST':
        form_data, error = _letter_form_data()

        if error:
            return render_template(
                'pages/write_letter.html',
                form_data=form_data,
                error=error,
                now=now
            ), 400
        # Handle multiple optional image uploads
        images = request.files.getlist('image-content')
        valid_images = [image for image in images if image and image.filename]

        if len(valid_images) > MAX_LETTER_IMAGES:
            return render_template(
                'pages/write_letter.html',
                form_data=form_data,
                error=f'You can attach up to {MAX_LETTER_IMAGES} images only.',
                now=now
            ), 400

        image_filenames = []

        allowed_extensions = {'png', 'jpg', 'jpeg', 'webp'}

        upload_folder = Path(current_app.root_path) / 'static' / 'uploads'
        upload_folder.mkdir(parents=True, exist_ok=True)

        # Validate all images before saving any
        for image in images:
            if not image or not image.filename:
                continue

            original_filename = secure_filename(image.filename)

            if (
                not original_filename
                or '.' not in original_filename
                or original_filename.rsplit('.', 1)[1].lower() not in allowed_extensions
            ):
                return render_template(
                    'pages/write_letter.html',
                    form_data=form_data,
                    error='Please upload only PNG, JPG, JPEG, or WEBP images.',
                    now=now
                ), 400

        # Save the images
        for image in images:
            if not image or not image.filename:
                continue

            original_filename = secure_filename(image.filename)
            extension = original_filename.rsplit('.', 1)[1].lower()

            image_filename = f'{uuid4().hex}.{extension}'

            image.save(upload_folder / image_filename)
            image_filenames.append(image_filename)

        # Store filenames as JSON
        form_data['image'] = json.dumps(image_filenames) if image_filenames else None
        
        db = get_db()
        queue = LetterQueue(db)
    
        queue.enqueue(form_data)

        return redirect(url_for('letters.letters', saved='1'))

    return render_template(
        'pages/write_letter.html',
        form_data={},
        now=now
    )

@letters_bp.route('/my-letters/<int:letter_id>/delete', methods=['POST'])
def delete_letter(letter_id):
    db = get_db()
    letter = db.execute(
        'SELECT id FROM letters WHERE id = ?',
        (letter_id,),
    ).fetchone()
    if letter is None:
        abort(404)

    db.execute('DELETE FROM letters WHERE id = ?', (letter_id,))
    db.commit()
    return redirect(url_for('letters.letters', deleted='1'))


@letters_bp.route('/my-letters')
def letters():
    status = request.args.get('status', 'all')
    if status not in {'all', 'upcoming', 'ready', 'opened'}:
        abort(400)

    search = request.args.get('q', '').strip()
    conditions = []
    parameters = []
    if search:
        conditions.append('(title LIKE ? OR content LIKE ?)')
        search_pattern = f'%{search}%'
        parameters.extend((search_pattern, search_pattern))
    if status == 'upcoming':
        conditions.append('receive_date > ? AND opened_at IS NULL')
        parameters.append(datetime.now().isoformat(timespec='minutes'))

    elif status == 'ready':
        conditions.append('receive_date <= ? AND opened_at IS NULL')
        parameters.append(datetime.now().isoformat(timespec='minutes'))

    elif status == 'opened':
        conditions.append('opened_at IS NOT NULL')

    query = 'SELECT id, title, receive_date, content, created_at, opened_at FROM letters'
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY receive_date ASC, created_at ASC'
    db = get_db()
    has_letters = db.execute('SELECT 1 FROM letters LIMIT 1').fetchone() is not None
    letters = db.execute(query, parameters).fetchall()
    now = datetime.now().isoformat(timespec='minutes')
    letter_items = [
        {
            **dict(letter),
            'receive_label': datetime.fromisoformat(
                letter['receive_date']
            ).strftime('%B %d, %Y at %I:%M %p'),
            'word_count': len((letter['content'] or '').split()),
            'status': (
                'opened' if letter['opened_at']
                else 'ready' if letter['receive_date'] <= now
                else 'upcoming'
            ),
        }
        for letter in letters
    ]
    active_letters = [
        letter for letter in letter_items if letter['status'] != 'opened'
    ]
    opened_letters = [
        letter for letter in letter_items if letter['status'] == 'opened'
    ]

    return render_template(
        'pages/letters.html',
        active_letters=active_letters,
        opened_letters=opened_letters,
        has_letters=has_letters,
        search=search,
        status=status,
        saved=request.args.get('saved') == '1',
        deleted=request.args.get('deleted') == '1',
    )

@letters_bp.route('/my-letters/<int:letter_id>')
def view_letter(letter_id):
    db = get_db()

    letter = db.execute(
        'SELECT id, title, receive_date, content, created_at, opened_at, image '
        'FROM letters WHERE id = ?',
        (letter_id,),
    ).fetchone()

    if letter is None:
        abort(404)

    images = get_letter_images(letter['image'])

    # Prevent opening letters before their delivery date
    if letter['receive_date'] > datetime.now().isoformat(timespec='minutes'):
        abort(403)

    # Only dequeue if the letter hasn't been opened yet
    if letter['opened_at'] is None:
        queue = LetterQueue(db)
        letter = queue.dequeue(letter_id)

        if letter is None:
            abort(409)

    created_date = datetime.fromisoformat(
        letter['created_at']
    ).strftime('%B %d, %Y')
    receive_label = datetime.fromisoformat(
        letter['receive_date']
    ).strftime('%B %d, %Y at %I:%M %p')
    profile = db.execute(
        'SELECT display_name FROM profile WHERE id = 1'
    ).fetchone()
    word_count = len((letter['content'] or '').split())

    return render_template(
        'pages/view_letter.html',
        letter=letter,
        created_date=created_date,
        receive_label=receive_label,
        word_count=word_count,
        revealed=False,
        images=images,
        status='opened',
    )


@letters_bp.route('/my-letters/<int:letter_id>/capsule')
def view_capsule(letter_id):
    db = get_db()
    letter = db.execute(
        'SELECT id, title, receive_date, content, created_at, opened_at, image '
        'FROM letters WHERE id = ?',
        (letter_id,),
    ).fetchone()

    if letter is None:
        abort(404)

    images = get_letter_images(letter['image'])

    if letter['receive_date'] > datetime.now().isoformat(timespec='minutes'):
        abort(403)

    if letter['opened_at'] is None:
        queue = LetterQueue(db)
        letter = queue.dequeue(letter_id)
        if letter is None:
            abort(409)

    created_date = datetime.fromisoformat(
        letter['created_at']
    ).strftime('%B %d, %Y')
    receive_label = datetime.fromisoformat(
        letter['receive_date']
    ).strftime('%B %d, %Y at %I:%M %p')
    profile = db.execute(
        'SELECT display_name FROM profile WHERE id = 1'
    ).fetchone()

    return render_template(
        'pages/view_letter.html',
        letter=letter,
        created_date=created_date,
        receive_label=receive_label,
        word_count=len((letter['content'] or '').split()),

        revealed=True,
        images=images,
        status='opened',
    )
