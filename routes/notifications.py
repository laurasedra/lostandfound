"""/api/notifications: the bell in the header."""
from flask import Blueprint, jsonify, request

from routes.common import current_user, login_required
from services import notifications

bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')


@bp.get('')
@login_required
def list_notifications():
    me = current_user()
    return jsonify(unread=notifications.unread_count(me),
                   items=[n.to_dict() for n in notifications.list_for(me)])


@bp.post('/read')
@login_required
def mark_read():
    """Body: {"link": "/messages?c=3"} marks just those; an empty body marks everything read."""
    link = (request.get_json(silent=True) or {}).get('link')
    notifications.mark_read(current_user(), link)
    return jsonify(ok=True)
