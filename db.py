"""MySQL connection and small query helpers. Every service uses these."""
import os
from pathlib import Path

import pymysql
from flask import g

ROOT = Path(__file__).resolve().parent

# Change these with environment variables (see README.md)
MYSQL = dict(
    host=os.environ.get('MYSQL_HOST', 'localhost'),
    port=int(os.environ.get('MYSQL_PORT', 3306)),
    user=os.environ.get('MYSQL_USER', 'root'),
    password=os.environ.get('MYSQL_PASSWORD', ''),
)
DATABASE = os.environ.get('MYSQL_DATABASE', 'lostandfound')


def connect(database=DATABASE):
    return pymysql.connect(**MYSQL, database=database, charset='utf8mb4',
                           cursorclass=pymysql.cursors.DictCursor, autocommit=True)


def get_db():
    """One connection per request, closed automatically afterwards (see close_db)."""
    if 'db' not in g:
        g.db = connect()
    return g.db


def close_db(_=None):
    db = g.pop('db', None)
    if db:
        db.close()


def query(sql, args=(), one=False):
    """Run a SELECT and return a list of rows (or one row, or None)."""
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
            cur.execute(f'CREATE DATABASE IF NOT EXISTS `{DATABASE}` '
                        'CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
            cur.execute(f'USE `{DATABASE}`')
            sql = (ROOT / 'schema.sql').read_text(encoding='utf-8')
            # Drop comments (whole lines and the "-- ..." at the end of a line) before splitting on ;
            lines = [line.split('--')[0] for line in sql.splitlines()]
            for statement in '\n'.join(lines).split(';'):
                s = statement.strip()
                if s and not s.upper().startswith(('CREATE DATABASE', 'USE ')):
                    cur.execute(s)
    finally:
        conn.close()
