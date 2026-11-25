"""Conversations and messages. Every conversation is about one post:
its author on one side, the person who responded on the other."""
from datetime import datetime

from flask import Blueprint, jsonify, request

from db import query
from models import DropOffLocation
from routes.common import current_user, login_required, verified_required
from services import messages, notifications
from services.interfaces import ServiceError

bp = Blueprint('messages', __name__, url_prefix='/api')


@bp.post('/posts/<int:post_id>/conversations')
@verified_required
def start(post_id):
    """'I found your item!' / 'I think this is mine!' opens (or reopens) a chat with the author."""
    conversation, created = messages.start_conversation(post_id, current_user())
    return jsonify(id=conversation.id), 201 if created else 200


@bp.get('/conversations')
@login_required
def list_conversations():
    me = current_user()
    return jsonify([c.to_dict(me.id) for c in messages.list_conversations(me)])


@bp.get('/conversations/<int:conversation_id>/messages')
@login_required
def get_messages(conversation_id):
    """Pass ?after=<message id> to only get new messages (the page polls this)."""
    me = current_user()
    conversation = messages.get_conversation(conversation_id, me)
    after = request.args.get('after', 0, type=int)
    if after == 0:
        notifications.mark_read(me, f'/messages?c={conversation_id}')  # opening the chat clears its alerts
    return jsonify(conversation=conversation.to_dict(me.id),
                   messages=[m.to_dict() for m in messages.get_messages(conversation, after)])


@bp.post('/conversations/<int:conversation_id>/messages')
@verified_required
def send(conversation_id):
    me = current_user()
    conversation = messages.get_conversation(conversation_id, me)
    body = (request.get_json(silent=True) or {}).get('body', '')
    return jsonify(messages.send_message(conversation, me, body).to_dict()), 201


@bp.post('/conversations/<int:conversation_id>/confirm')
@login_required
def confirm(conversation_id):
    """Confirm the item was handed back. Once both people confirm, the post is resolved."""
    me = current_user()
    conversation = messages.get_conversation(conversation_id, me)
    return jsonify(messages.confirm_return(conversation, me).to_dict(me.id))


@bp.post('/conversations/<int:conversation_id>/meet')
@login_required
def arrange_meet(conversation_id):
    """Body: {"time": "2026-10-22T14:30", "place": "Campus Center info desk"}"""
    me = current_user()
    conversation = messages.get_conversation(conversation_id, me)
    data = request.get_json(silent=True) or {}
    try:
        time = datetime.fromisoformat(str(data.get('time', '')))
    except ValueError:
        raise ServiceError('Enter a meeting time.')
    return jsonify(messages.arrange_meet(conversation, me, time, data.get('place', '')).to_dict(me.id))


@bp.post('/conversations/<int:conversation_id>/drop')
@login_required
def arrange_drop(conversation_id):
    """Body: {"drop_off_id": 1}"""
    me = current_user()
    conversation = messages.get_conversation(conversation_id, me)
    drop_off_id = (request.get_json(silent=True) or {}).get('drop_off_id')
    return jsonify(messages.arrange_drop(conversation, me, drop_off_id).to_dict(me.id))


@bp.get('/drop-off-locations')
def drop_off_locations():
    rows = query('SELECT * FROM drop_off_locations ORDER BY name')
    return jsonify([DropOffLocation.from_row(row).to_dict() for row in rows])