"""/api/posts: the campus board, creating, closing and deleting posts."""
from flask import Blueprint, jsonify, request

from models import PostStatus, PostType
from routes.common import current_user, login_required, verified_required
from services import moderation, posts

bp = Blueprint('posts', __name__, url_prefix='/api/posts')


@bp.get('')
def board():
    """Public, so people can search before signing in.
    Query params (all optional): q, type (Lost|Found), category, building, sort (newest|oldest)."""
    args = request.args
    kind = args.get('type', '')
    results = posts.list_posts(
        q=args.get('q', ''),
        type=PostType(kind) if kind in ('Lost', 'Found') else None,
        category=args.get('category', ''),
        building=args.get('building', ''),
        oldest_first=args.get('sort', '').lower() == 'oldest',
    )
    return jsonify([p.to_dict() for p in results])


@bp.get('/<int:post_id>')
def get_post(post_id):
    post = posts.get_post(post_id)
    if not post or post.status == PostStatus.REMOVED:
        return jsonify(error='Post not found.'), 404
    return jsonify(post.to_dict())


@bp.post('')
@verified_required
def create():
    form = request.form
    post = posts.create_post(current_user(), form.get('type', ''), form.get('title', ''),
                             form.get('category', ''), form.get('building', ''), form.get('date', ''),
                             form.get('description', ''), request.files.get('photo'),
                             form.get('drop_off_id') or None)
    return jsonify(post.to_dict()), 201


@bp.post('/<int:post_id>/report')
@verified_required
def report(post_id):
    """Body: {"reason": "...", "evidence": "..."}"""
    data = request.get_json(silent=True) or {}
    report = moderation.report_post(current_user(), post_id, data.get('reason', ''), data.get('evidence', ''))
    return jsonify(report.to_dict()), 201


@bp.patch('/<int:post_id>')
@login_required
def set_status(post_id):
    status = (request.get_json(silent=True) or {}).get('status', '')
    return jsonify(posts.set_status(post_id, current_user(), status).to_dict())


@bp.delete('/<int:post_id>')
@login_required
def delete(post_id):
    posts.delete_post(post_id, current_user())
    return jsonify(ok=True)