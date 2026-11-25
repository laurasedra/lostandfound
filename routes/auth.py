"""/api/register, /api/login, /api/logout, /api/me, /api/verify"""
from flask import Blueprint, jsonify, request, session

from routes.common import current_user, login_required
from services import auth

bp = Blueprint('auth', __name__, url_prefix='/api')


def _sign_in(user):
    session.clear()
    session['user_id'] = user.id


@bp.post('/register')
def register():
    data = request.get_json(silent=True) or {}
    user = auth.register(data.get('username', ''), data.get('email', ''), data.get('password', ''))
    _sign_in(user)
    return jsonify(user.to_dict()), 201


@bp.post('/login')
def login():
    data = request.get_json(silent=True) or {}
    user = auth.login(data.get('email', ''), data.get('password', ''))
    _sign_in(user)
    return jsonify(user.to_dict())


@bp.post('/logout')
def logout():
    session.clear()
    return jsonify(ok=True)


@bp.get('/me')
@login_required
def me():
    return jsonify(current_user().to_dict())


@bp.post('/verify')
@login_required
def verify():
    """Body: {"code": "123456"}, the code we emailed at sign-up."""
    code = (request.get_json(silent=True) or {}).get('code', '')
    return jsonify(auth.verify_email(current_user(), code).to_dict())


@bp.post('/verify/resend')
@login_required
def resend_code():
    auth.send_verification_code(current_user())
    return jsonify(ok=True)