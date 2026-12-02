"""The HTML pages. Most pages load their data from the /api routes with JavaScript."""
from datetime import datetime

from flask import Blueprint, redirect, render_template

from db import query
from models import BUILDINGS, CATEGORIES, DropOffLocation, PostStatus
from routes.common import current_user
from services import posts

bp = Blueprint('pages', __name__)


@bp.app_context_processor
def signed_in_user():
    """Every template can use `me` (None when signed out). The header uses it for the bell,
    sign in / sign out, and the Moderation link."""
    return dict(me=current_user())


@bp.app_template_filter('longdate')
def longdate(iso):
    """'2026-10-21' -> 'October 21, 2026'"""
    d = datetime.strptime(iso[:10], '%Y-%m-%d')
    return f'{d:%B} {d.day}, {d.year}'


def drop_off_locations():
    return [DropOffLocation.from_row(row) for row in query('SELECT * FROM drop_off_locations ORDER BY name')]


@bp.get('/')
def landing():
    return render_template('landing-page.html')


@bp.get('/board')
def board():
    return render_template('campus-board.html', categories=CATEGORIES, buildings=BUILDINGS)


@bp.get('/items/<int:post_id>')
def item(post_id):
    post = posts.get_post(post_id)
    me = current_user()
    # Removed posts are only visible to their author and moderators
    if post and post.status == PostStatus.REMOVED and not (me and (me.id == post.author_id or me.is_moderator)):
        post = None
    if not post:
        return render_template('item.html', post=None), 404
    drop_off = next((d for d in drop_off_locations() if d.id == post.drop_off_id), None)
    return render_template('item.html', post=post.to_dict(), drop_off=drop_off)


@bp.get('/report')
def report():
    return render_template('report-item.html', categories=CATEGORIES, buildings=BUILDINGS,
                           drop_offs=drop_off_locations())


@bp.get('/messages')
def messages():
    return render_template('messages.html')


@bp.get('/sign-in')
def sign_in():
    return render_template('sign-in.html')


@bp.get('/sign-up')
def sign_up():
    return render_template('sign-up.html')


@bp.get('/forgot-password')
def forgot_password():
    return render_template('forgot-password.html')


@bp.get('/verify')
def verify():
    me = current_user()
    if not me:
        return redirect('/sign-in?next=/verify')
    return render_template('verify.html')


@bp.get('/moderation')
def moderation():
    me = current_user()
    if not me:
        return redirect('/sign-in?next=/moderation')
    if not me.is_moderator:
        return render_template('moderation.html', allowed=False), 403
    return render_template('moderation.html', allowed=True)