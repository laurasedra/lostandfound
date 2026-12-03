"""SUNY Old Westbury Campus Lost & Found.

Run:  flask --app app run --debug    (set MYSQL_PASSWORD first, see README.md)
Make someone a moderator:  flask --app app make-moderator <username>

Where things live:
  models.py           entity classes and enumerations (class diagram)
  services/           the logic: interfaces.py says what each service does, the other files do it
  routes/             URLs, one Blueprint per area (pages, auth, posts, messages, notifications, moderation)
  db.py               MySQL connection and query helpers
  schema.sql          the tables
"""
import os
import click
import pymysql
from flask import Flask, jsonify

import db
import seed
from routes import auth, messages, moderation, notifications, pages, posts
from services.interfaces import ServiceError

# Approved drop-off locations (DropOffLocation). Added on startup if missing.
# PLACEHOLDERS: confirm the real places and hours with campus before the demo.
DROP_OFF_LOCATIONS = [
    ('Campus Center Information Desk', 'Campus Center', 'Mon–Fri 9am–5pm'),
    ('Library Circulation Desk', 'Library', 'Mon–Thu 8am–10pm, Fri 8am–5pm'),
    ('University Police', 'Campus Center', 'Open 24/7'),
]


def add_drop_off_locations():
    conn = db.connect()
    try:
        with conn.cursor() as cur:
            cur.executemany('INSERT IGNORE INTO drop_off_locations (name, building, hours) VALUES (%s, %s, %s)',
                            DROP_OFF_LOCATIONS)
    finally:
        conn.close()


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-only-change-me'),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # 5 MB photos
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE') == '1',
    )

    for blueprint in (pages.bp, auth.bp, posts.bp, messages.bp, notifications.bp, moderation.bp):
        app.register_blueprint(blueprint)

    app.teardown_appcontext(db.close_db)

    @app.errorhandler(ServiceError)
    def service_error(e):
        body = dict(error=e.message)
        if e.code:
            body['code'] = e.code
        return jsonify(body), e.status

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error='Upload exceeds 5 MB.'), 413

    @app.errorhandler(pymysql.err.OperationalError)
    def db_down(e):
        app.logger.error('MySQL error: %s', e)
        return jsonify(error='Cannot reach the database. Is MySQL running?'), 503

    @app.cli.command('make-moderator')
    @click.argument('username')
    def make_moderator(username):
        """Give an existing account moderator access (and mark it verified)."""
        conn = db.connect()
        try:
            with conn.cursor() as cur:
                changed = cur.execute("UPDATE users SET role = 'moderator', is_verified = TRUE WHERE username = %s",
                                      (username.lstrip('@').lower(),))
        finally:
            conn.close()
        click.echo(f'@{username} is now a moderator.' if changed else f'No account called @{username}.')

    seed.register(app)    

    try:
        db.init_db()
        add_drop_off_locations()
    except pymysql.err.OperationalError as e:
        raise SystemExit(
            f'\n*** Could not connect to MySQL as "{db.MYSQL["user"]}" on {db.MYSQL["host"]}:{db.MYSQL["port"]}.\n'
            f'*** {e.args[-1]}\n'
            '*** Make sure MySQL is running and MYSQL_PASSWORD is set (see README.md).\n')

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True)