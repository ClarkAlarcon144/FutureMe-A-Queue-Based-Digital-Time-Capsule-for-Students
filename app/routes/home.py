from datetime import date

from flask import Blueprint, render_template

from app.database import get_db

home_bp = Blueprint('home', __name__)

@home_bp.route('/')
def home():
    opened_memories = []
    counts = get_db().execute(
        'SELECT COUNT(*) AS total, '
        'SUM(CASE WHEN receive_date > ? THEN 1 ELSE 0 END) AS upcoming, '
        'SUM(CASE WHEN opened_at IS NOT NULL THEN 1 ELSE 0 END) AS opened '
        'FROM letters',
        (date.today().isoformat(),),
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