from flask import Blueprint, render_template

home_bp = Blueprint('home', __name__)

@home_bp.route('/')
def home():
    opened_memories = []

    return render_template(
        'pages/home.html',
        letters_created=0,
        upcoming_letters=0,
        opened_letters=0,
        opened_memories=opened_memories,
        dashboard={
            'letters_created': 0,
            'upcoming_letters': 0,
            'opened_letters': 0,
        },
    )