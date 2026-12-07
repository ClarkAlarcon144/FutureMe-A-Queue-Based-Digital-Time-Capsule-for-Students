from flask import Blueprint, render_template

letters_bp = Blueprint('letters', __name__)
write_letter_bp = Blueprint('write-letter', __name__)

@letters_bp.route('/write-letter')
def write_letter():
    
    return render_template('pages/write_letter.html')

@letters_bp.route('/my-letters')
def letters():
    return render_template('pages/letters.html')

