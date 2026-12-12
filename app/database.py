import sqlite3

from flask import current_app, g


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    get_db().executescript(
        """
        CREATE TABLE IF NOT EXISTS letters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            receive_date TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            opened_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_letters_receive_date
            ON letters (receive_date);
        """
    )
    columns = {row['name'] for row in get_db().execute('PRAGMA table_info(letters)')}
    if 'opened_at' not in columns:
        get_db().execute('ALTER TABLE letters ADD COLUMN opened_at TEXT')


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
