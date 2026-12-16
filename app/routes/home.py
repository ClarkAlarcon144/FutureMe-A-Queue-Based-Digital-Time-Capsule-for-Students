import json

from datetime import date, datetime

from flask import Blueprint, render_template, url_for

from app.database import get_db

home_bp = Blueprint('home', __name__)

@home_bp.route('/')
def home():
    db = get_db()
    opened_rows = db.execute(
        'SELECT id, title, content, opened_at, image '
        'FROM letters '
        'WHERE opened_at IS NOT NULL '
        'ORDER BY opened_at DESC, id DESC'
    ).fetchall()
    opened_memories = []
    for letter in opened_rows:
        preview = letter['content'].strip().replace('\r', ' ').replace('\n', ' ')
        if len(preview) > 140:
            preview = preview[:137].rstrip() + '...'
        opened_at = datetime.fromisoformat(letter['opened_at'])

        images = []

        if letter['image']:
            try:
                parsed_images = json.loads(letter['image'])
                if isinstance(parsed_images, list):
                    images = parsed_images
            except (json.JSONDecodeError, TypeError):
                images = [letter['image']]

        opened_memories.append({
            'id': letter['id'],
            'title': letter['title'],
            'opened_at': opened_at.strftime('%B %d, %Y'),
            'preview': preview,
            'image_url': (url_for('static', filename='uploads/' + images[0])if images else None),
            'images': images,
        })

    counts = get_db().execute(
        'SELECT COUNT(*) AS total, '
        'SUM(CASE WHEN receive_date > ? THEN 1 ELSE 0 END) AS upcoming, '
        'SUM(CASE WHEN opened_at IS NOT NULL THEN 1 ELSE 0 END) AS opened '
        'FROM letters',
        (datetime.now().strftime('%Y-%m-%dT%H:%M'),),
    ).fetchone()

    return render_template(
        'pages/home.html',
        letters_created=counts['total'],
        upcoming_letters=counts['upcoming'] or 0,
        opened_letters=counts['opened'] or 0,
        opened_memories=opened_memories,
        dashboard={
            'letters_created': counts['total'],
            'upcoming_letters': counts['upcoming'] or 0,
            'opened_letters': counts['opened'] or 0,
        },
    )