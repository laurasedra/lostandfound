"""FindIt (Lost & Found) backend — Flask + MySQL.

Run:  flask --app app run --port 5001 --debug
Set your MySQL password first (see README.md).
"""
import os
import uuid
from datetime import datetime
from functools import wraps
from pathlib import Path

import pymysql
from flask import Flask, g, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / 'static' / 'uploads'
UPLOADS.mkdir(parents=True, exist_ok=True)
CATEGORIES = {'Electronics', 'Keys', 'Wallets & Bags', 'Clothing', 'Documents', 'Other'}

# ---------- MySQL connection settings (change with environment variables) ----------
MYSQL = dict(
    host=os.environ.get('MYSQL_HOST', 'localhost'),
    port=int(os.environ.get('MYSQL_PORT', 3306)),
    user=os.environ.get('MYSQL_USER', 'root'),
    password=os.environ.get('MYSQL_PASSWORD', ''),
)
DATABASE = os.environ.get('MYSQL_DATABASE', 'findit')

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-only-change-me'),
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # 5 MB photos
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE') == '1',
)


# ---------- Database helpers ----------

def connect(database=DATABASE):
    return pymysql.connect(**MYSQL, database=database, charset='utf8mb4',
                           cursorclass=pymysql.cursors.DictCursor, autocommit=True)


def get_db():
    """One connection per request, closed automatically afterwards."""
    if 'db' not in g:
        g.db = connect()
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop('db', None)
    if db:
        db.close()


def query(sql, args=(), one=False):
    """Run a SELECT and return a list of rows (or one row)."""
    with get_db().cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone() if one else cur.fetchall()


def execute(sql, args=()):
    """Run INSERT/UPDATE/DELETE and return the new row id."""
    with get_db().cursor() as cur:
        cur.execute(sql, args)
        return cur.lastrowid


def init_db():
    """Create the database and tables from schema.sql if they don't exist yet."""
    conn = connect(database=None)
    try:
        with conn.cursor() as cur:
            cur.execute(f'CREATE DATABASE IF NOT EXISTS `{DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
            cur.execute(f'USE `{DATABASE}`')
            sql = (ROOT / 'schema.sql').read_text(encoding='utf-8')
            sql = '\n'.join(line for line in sql.splitlines() if not line.strip().startswith('--'))
            for statement in sql.split(';'):
                s = statement.strip()
                if s and not s.upper().startswith(('CREATE DATABASE', 'USE ')):
                    cur.execute(s)
    finally:
        conn.close()


# ---------- Login helpers ----------

def current_user():
    if 'user' not in g:
        uid = session.get('user_id')
        g.user = query('SELECT id, name, email FROM users WHERE id = %s', (uid,), one=True) if uid else None
    return g.user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return jsonify(error='Please log in.'), 401
        return fn(*args, **kwargs)
    return wrapper


def serialize_post(p):
    return dict(id=p['id'], user_id=p['user_id'], user_name=p['user_name'], type=p['type'], title=p['title'],
                category=p['category'], location=p['location'], date=p['date'].isoformat(),
                description=p['description'], status=p['status'],
                image_url='/static/uploads/' + p['image_filename'] if p['image_filename'] else None,
                created_at=p['created_at'].isoformat())


POST_SELECT = 'SELECT p.*, u.name AS user_name FROM posts p JOIN users u ON u.id = p.user_id'


# ---------- Pages ----------

@app.get('/')
def login_page():
    return render_template('index.html')


@app.get('/register')
def register_page():
    return render_template('register.html')


@app.get('/create-post')
def create_page():
    return render_template('create-post.html')


@app.get('/messages')
def messages_page():
    return render_template('messages.html')


@app.get('/explore')
def explore_page():
    return render_template('explore.html')


# ---------- Accounts ----------

@app.post('/api/register')
def register():
    data = request.get_json(silent=True) or {}
    name = str(data.get('name', '')).strip()
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    if not name or len(name) > 80 or '@' not in email or len(email) > 255 or len(password) < 8:
        return jsonify(error='Enter a name, valid email and password of at least 8 characters.'), 400
    if query('SELECT id FROM users WHERE email = %s', (email,), one=True):
        return jsonify(error='Email already registered.'), 409
    user_id = execute('INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)',
                      (name, email, generate_password_hash(password)))
    session.clear()
    session['user_id'] = user_id
    return jsonify(id=user_id, name=name, email=email), 201


@app.post('/api/login')
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get('email', '')).strip().lower()
    user = query('SELECT * FROM users WHERE email = %s', (email,), one=True)
    if not user or not check_password_hash(user['password_hash'], str(data.get('password', ''))):
        return jsonify(error='Invalid email or password.'), 401
    session.clear()
    session['user_id'] = user['id']
    return jsonify(id=user['id'], name=user['name'], email=user['email'])


@app.post('/api/logout')
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get('/api/me')
@login_required
def me():
    return jsonify(current_user())


@app.get('/api/users')
@login_required
def users():
    q = str(request.args.get('q', '')).strip()[:80]
    sql, args = 'SELECT id, name, email FROM users WHERE id != %s', [current_user()['id']]
    if q:
        sql += ' AND (name LIKE %s OR email LIKE %s)'
        args += [f'%{q}%', f'%{q}%']
    return jsonify(query(sql + ' ORDER BY name LIMIT 200', args))


# ---------- Posts ----------

@app.get('/api/posts')
@login_required
def posts():
    sql, args = POST_SELECT + ' WHERE 1=1', []
    kind = request.args.get('type', '')
    q = str(request.args.get('q', '')).strip()[:100]
    if kind in ('Lost', 'Found'):
        sql += ' AND p.type = %s'
        args.append(kind)
    if q:
        sql += ' AND (p.title LIKE %s OR p.location LIKE %s OR p.description LIKE %s)'
        args += [f'%{q}%'] * 3
    sql += ' ORDER BY p.created_at DESC, p.id DESC LIMIT 100'
    return jsonify([serialize_post(p) for p in query(sql, args)])


@app.post('/api/posts')
@login_required
def add_post():
    data = request.form
    kind = data.get('type', '')
    title = data.get('title', '').strip()
    category = data.get('category', '')
    location = data.get('location', '').strip()
    date = data.get('date', '')
    description = data.get('description', '').strip()
    try:
        datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        return jsonify(error='Invalid date.'), 400
    if (kind not in ('Lost', 'Found') or category not in CATEGORIES or not title or len(title) > 80
            or not location or len(location) > 180 or not description or len(description) > 5000):
        return jsonify(error='Please complete all fields correctly.'), 400

    filename = None
    file = request.files.get('photo')
    if file and file.filename:
        from PIL import Image, UnidentifiedImageError
        try:
            Image.open(file.stream).verify()  # is it a real image?
            file.stream.seek(0)
            image = Image.open(file.stream)
            if image.format not in ('PNG', 'JPEG'):
                return jsonify(error='Only PNG or JPEG images are allowed.'), 400
            ext = '.png' if image.format == 'PNG' else '.jpg'
            filename = uuid.uuid4().hex + ext
            image.save(UPLOADS / filename, format=image.format)  # re-saving removes hidden metadata
        except (UnidentifiedImageError, OSError, ValueError):
            return jsonify(error='Invalid image.'), 400

    post_id = execute('INSERT INTO posts (user_id, type, title, category, location, date, description, image_filename) '
                      'VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
                      (current_user()['id'], kind, title, category, location, date, description, filename))
    return jsonify(serialize_post(query(POST_SELECT + ' WHERE p.id = %s', (post_id,), one=True))), 201


@app.patch('/api/posts/<int:post_id>')
@login_required
def update_post(post_id):
    p = query('SELECT user_id FROM posts WHERE id = %s', (post_id,), one=True)
    if not p:
        return jsonify(error='Post not found.'), 404
    if p['user_id'] != current_user()['id']:
        return jsonify(error='Not authorized.'), 403
    status = (request.get_json(silent=True) or {}).get('status')
    if status not in ('open', 'resolved'):
        return jsonify(error='Invalid status.'), 400
    execute('UPDATE posts SET status = %s WHERE id = %s', (status, post_id))
    return jsonify(serialize_post(query(POST_SELECT + ' WHERE p.id = %s', (post_id,), one=True)))


@app.delete('/api/posts/<int:post_id>')
@login_required
def delete_post(post_id):
    p = query('SELECT user_id, image_filename FROM posts WHERE id = %s', (post_id,), one=True)
    if not p:
        return jsonify(error='Post not found.'), 404
    if p['user_id'] != current_user()['id']:
        return jsonify(error='Not authorized.'), 403
    execute('DELETE FROM posts WHERE id = %s', (post_id,))
    if p['image_filename']:
        (UPLOADS / p['image_filename']).unlink(missing_ok=True)
    return jsonify(ok=True)


# ---------- Messages ----------

@app.get('/api/conversations')
@login_required
def conversations():
    """Everyone you've messaged with, newest first, with the last message."""
    uid = current_user()['id']
    rows = query('SELECT m.*, u.name AS other_name, '
                 '  IF(m.sender_id = %s, m.recipient_id, m.sender_id) AS other_id '
                 'FROM messages m '
                 'JOIN users u ON u.id = IF(m.sender_id = %s, m.recipient_id, m.sender_id) '
                 'WHERE m.sender_id = %s OR m.recipient_id = %s '
                 'ORDER BY m.created_at DESC, m.id DESC', (uid, uid, uid, uid))
    seen, result = set(), []
    for m in rows:
        if m['other_id'] in seen:
            continue
        seen.add(m['other_id'])
        result.append(dict(user_id=m['other_id'], name=m['other_name'], last_message=m['body'],
                           created_at=m['created_at'].isoformat()))
    return jsonify(result)


@app.get('/api/messages/<int:other_id>')
@login_required
def get_messages(other_id):
    uid = current_user()['id']
    if other_id == uid or not query('SELECT id FROM users WHERE id = %s', (other_id,), one=True):
        return jsonify(error='User not found.'), 404
    rows = query('SELECT * FROM messages '
                 'WHERE (sender_id = %s AND recipient_id = %s) OR (sender_id = %s AND recipient_id = %s) '
                 'ORDER BY created_at, id LIMIT 500', (uid, other_id, other_id, uid))
    return jsonify([dict(id=m['id'], sender_id=m['sender_id'], recipient_id=m['recipient_id'], body=m['body'],
                         created_at=m['created_at'].isoformat()) for m in rows])


@app.post('/api/messages')
@login_required
def send_message():
    data = request.get_json(silent=True) or {}
    uid = current_user()['id']
    try:
        recipient = int(data.get('recipient_id'))
    except (TypeError, ValueError):
        return jsonify(error='Invalid recipient.'), 400
    body = str(data.get('body', '')).strip()
    if recipient == uid or not query('SELECT id FROM users WHERE id = %s', (recipient,), one=True):
        return jsonify(error='Recipient not found.'), 404
    if not body or len(body) > 2000:
        return jsonify(error='Message must be 1–2000 characters.'), 400
    message_id = execute('INSERT INTO messages (sender_id, recipient_id, body) VALUES (%s, %s, %s)',
                         (uid, recipient, body))
    m = query('SELECT * FROM messages WHERE id = %s', (message_id,), one=True)
    return jsonify(id=m['id'], sender_id=uid, recipient_id=recipient, body=body,
                   created_at=m['created_at'].isoformat()), 201


# ---------- Errors ----------

@app.errorhandler(413)
def too_large(_):
    return jsonify(error='Upload exceeds 5 MB.'), 413


@app.errorhandler(pymysql.err.OperationalError)
def db_down(e):
    app.logger.error('MySQL error: %s', e)
    return jsonify(error='Cannot reach the database. Is MySQL running?'), 503


try:
    init_db()
except pymysql.err.OperationalError as e:
    raise SystemExit(
        f'\n*** Could not connect to MySQL as "{MYSQL["user"]}" on {MYSQL["host"]}:{MYSQL["port"]}.\n'
        f'*** {e.args[-1]}\n'
        '*** Make sure MySQL is running and MYSQL_PASSWORD is set (see README.md).\n')

if __name__ == '__main__':
    app.run(port=5001, debug=os.environ.get('FLASK_DEBUG') == '1')
