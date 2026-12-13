import sqlite3
from datetime import datetime, timezone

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

        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            display_name TEXT NOT NULL,
            username TEXT NOT NULL DEFAULT '',
            bio TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            birthday TEXT NOT NULL DEFAULT '',
            civil_status TEXT NOT NULL DEFAULT '',
            pronouns TEXT NOT NULL DEFAULT '',
            avatar TEXT NOT NULL DEFAULT '',
            cover TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        """
    )
    get_db().execute(
        'INSERT OR IGNORE INTO profile (id, display_name, created_at) '
        'VALUES (1, ?, ?)',
        ('Student', datetime.now(timezone.utc).isoformat(timespec='seconds')),
    )
    columns = {row['name'] for row in get_db().execute('PRAGMA table_info(letters)')}
    if 'opened_at' not in columns:
        get_db().execute('ALTER TABLE letters ADD COLUMN opened_at TEXT')
    profile_columns = {row['name'] for row in get_db().execute('PRAGMA table_info(profile)')}
    for column in ('username', 'address', 'birthday', 'civil_status',
                   'pronouns', 'avatar', 'cover'):
        if column not in profile_columns:
            get_db().execute(
                f"ALTER TABLE profile ADD COLUMN {column} TEXT NOT NULL DEFAULT ''"
            )
    if 'image' not in columns:
        get_db().execute('ALTER TABLE letters ADD COLUMN image TEXT')
    get_db().commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
