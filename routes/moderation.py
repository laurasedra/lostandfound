"""/api/moderation: the moderator screen. Every route here checks the user is a moderator
(the service raises a 403 otherwise)."""
from flask import Blueprint, jsonify, request

from models import ReportStatus
from routes.common import current_user, login_required
from services import auth, moderation, posts
from services.interfaces import ServiceError

bp = Blueprint('moderation', __name__, url_prefix='/api/moderation')


def _report_details(report):
    """A report plus what the moderator needs to judge it: the post and both people involved."""
    post = posts.get_post(report.post_id)
    reporter = auth.get_user(report.reporter_id)
    author = auth.get_user(post.author_id) if post else None
    return dict(report.to_dict(),
                reporter_username=reporter.username if reporter else None,
                post=post.to_dict() if post else None,
                author=dict(id=author.id, username=author.username, is_banned=author.is_banned,
                            ban_reason=author.ban_reason) if author else None)


@bp.get('/reports')
@login_required
def list_reports():
    """?status=open (default) | resolved | dismissed | all"""
    status = request.args.get('status', 'open')
    if status == 'all':
        status = None
    elif status not in {s.value for s in ReportStatus}:
        raise ServiceError('Unknown status.')
    return jsonify([_report_details(r) for r in moderation.list_reports(current_user(), status)])


@bp.post('/reports/<int:report_id>/close')
@login_required
def close_report(report_id):
    """Body: {"status": "resolved"} or {"status": "dismissed"}"""
    status = (request.get_json(silent=True) or {}).get('status', '')
    if status not in (ReportStatus.RESOLVED.value, ReportStatus.DISMISSED.value):
        raise ServiceError('Choose resolved or dismissed.')
    return jsonify(_report_details(moderation.close_report(current_user(), report_id, status)))


@bp.post('/posts/<int:post_id>/remove')
@login_required
def remove_post(post_id):
    return jsonify(moderation.remove_post(current_user(), post_id).to_dict())


@bp.post('/users/<int:user_id>/ban')
@login_required
def ban_user(user_id):
    """Body: {"reason": "Repeated fake posts"}"""
    reason = (request.get_json(silent=True) or {}).get('reason', '')
    user = moderation.ban_user(current_user(), user_id, reason)
    return jsonify(id=user.id, username=user.username, is_banned=user.is_banned, ban_reason=user.ban_reason)


@bp.get('/posts/<int:post_id>/conversations')
@login_required
def chat_logs(post_id):
    return jsonify(moderation.get_chat_logs(current_user(), post_id))
