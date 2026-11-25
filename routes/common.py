"""Helpers every Blueprint uses: who is signed in, and requiring sign-in / a verified email."""
from functools import wraps

from flask import g, jsonify, session

from services import auth


def current_user():
    """The signed-in User, or None. Banned users are signed out."""
    if 'user' not in g:
        user = auth.get_user(session['user_id']) if 'user_id' in session else None
        if user and user.is_banned:
            session.clear()
            user = None
        g.user = user
    return g.user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return jsonify(error='Please sign in.'), 401
        return fn(*args, **kwargs)
    return wrapper


def verified_required(fn):
    """Signed in AND has confirmed their campus email (section 3.1). The page sends them to /verify."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify(error='Please sign in.'), 401
        if not user.is_verified:
            return jsonify(error='Confirm your campus email first.', code='unverified'), 403
        return fn(*args, **kwargs)
    return wrapper
