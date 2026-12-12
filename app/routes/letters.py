from datetime import date, datetime, timezone

from flask import Blueprint, abort, redirect, render_template, request, url_for

from app.database import get_db

letters_bp = Blueprint('letters', __name__)
write_letter_bp = Blueprint('write-letter', __name__)


@letters_bp.route('/write-letter', methods=['GET', 'POST'])
def write_letter():
    if request.method == 'POST':
        form_data = {
            'title': request.form.get('letter-title', '').strip(),
            'receive_date': request.form.get('date', '').strip(),
            'content': request.form.get('letter-content', '').strip(),
        }
        if not all(form_data.values()) or len(form_data['title']) > 120:
            return render_template(
                'pages/write_letter.html',
                form_data=form_data,
                error='Enter a title (up to 120 characters), delivery date, and letter.',
            ), 400

        try:
            parsed_date = date.fromisoformat(form_data['receive_date'])
        except ValueError:
            return render_template(
                'pages/write_letter.html',
                form_data=form_data,
                error='Please enter a valid delivery date.',
            ), 400
        if parsed_date.isoformat() != form_data['receive_date']:
            return render_template(
                'pages/write_letter.html',
                form_data=form_data,
                error='Please enter a valid delivery date.',
            ), 400

        db = get_db()
        db.execute(
            'INSERT INTO letters (title, receive_date, content, created_at) '
            'VALUES (?, ?, ?, ?)',
            (
                form_data['title'],
                form_data['receive_date'],
                form_data['content'],
                datetime.now(timezone.utc).isoformat(timespec='seconds'),
            ),
        )
        db.commit()
        return redirect(url_for('letters.letters', saved='1'))

    return render_template('pages/write_letter.html', form_data={})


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
        conditions.append('receive_date > ?')
        parameters.append(date.today().isoformat())
    elif status == 'ready':
        conditions.append('receive_date <= ? AND opened_at IS NULL')
        parameters.append(date.today().isoformat())
    elif status == 'opened':
        conditions.append('opened_at IS NOT NULL')

    query = 'SELECT id, title, receive_date, content, opened_at FROM letters'
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY receive_date DESC, created_at DESC'
    letters = get_db().execute(query, parameters).fetchall()
    today = date.today().isoformat()
    letter_items = [
        {
            **dict(letter),
            'status': (
                'opened' if letter['opened_at']
                else 'ready' if letter['receive_date'] <= today
                else 'upcoming'
            ),
        }
        for letter in letters
    ]

    return render_template(
        'pages/letters.html',
        letters=letter_items,
        search=search,
        status=status,
        saved=request.args.get('saved') == '1',
    )


@letters_bp.route('/my-letters/<int:letter_id>')
def view_letter(letter_id):
    letter = get_db().execute(
        'SELECT id, title, receive_date, content, created_at '
        'FROM letters WHERE id = ?',
        (letter_id,),
    ).fetchone()
    if letter is None:
        abort(404)
    if letter['receive_date'] > date.today().isoformat():
        abort(403)

    db = get_db()
    db.execute(
        'UPDATE letters SET opened_at = ? WHERE id = ? AND opened_at IS NULL',
        (datetime.now(timezone.utc).isoformat(timespec='seconds'), letter_id),
    )
    db.commit()

    return render_template(
        'pages/view_letter.html',
        letter=letter,
        status='opened',
    )

