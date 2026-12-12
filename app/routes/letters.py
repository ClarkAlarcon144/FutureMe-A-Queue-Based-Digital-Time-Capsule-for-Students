from flask import Blueprint, render_template, request

letters_bp = Blueprint('letters', __name__)
write_letter_bp = Blueprint('write-letter', __name__)

@letters_bp.route('/write-letter', methods=['POST','GET'])
def write_letter():
    if request.method == 'POST':
        letter_title = request.form.get('letter-title','')
        date = request.form.get('date','')
        letter_content = request.form.get('letter-content','')
        image = request.form.get('image-upload','')
    
    return render_template('pages/write_letter.html')

@letters_bp.route('/my-letters')
def letters():
    return render_template('pages/letters.html')

