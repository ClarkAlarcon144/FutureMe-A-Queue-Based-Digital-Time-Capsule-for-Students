from flask import Blueprint, render_template

letters_bp = Blueprint('letters', __name__)

@letters_bp.route('/')
def letters():
    return render_template('pages/letters.html')

