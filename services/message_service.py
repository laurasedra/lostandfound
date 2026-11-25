"""Private conversations about a post (MessageControl)."""
from db import execute, query
from models import Conversation, DropOffLocation, Message, Post, PostStatus, PostType
from services.interfaces import IMessageService, INotificationService, ServiceError

# One conversation with its post, both usernames and the latest message
CONVERSATION_SELECT = '''
    SELECT c.*,
           p.author_id, p.type, p.title, p.category, p.building, p.date, p.description,
           p.image_filename, p.drop_off_id AS post_drop_off_id, p.status, p.created_at AS post_created_at,
           author.username AS author_username, responder.username AS responder_username,
           (SELECT body FROM messages WHERE conversation_id = c.id ORDER BY id DESC LIMIT 1) AS last_message,
           (SELECT created_at FROM messages WHERE conversation_id = c.id ORDER BY id DESC LIMIT 1) AS last_at
    FROM conversations c
    JOIN posts p ON p.id = c.post_id
    JOIN users author ON author.id = p.author_id
    JOIN users responder ON responder.id = c.responder_id
'''


def _conversation(row):
    post = Post.from_row(dict(row, id=row['post_id'], drop_off_id=row['post_drop_off_id'],
                              created_at=row['post_created_at']))
    return Conversation(id=row['id'], post=post, responder_id=row['responder_id'],
                        responder_username=row['responder_username'], meeting_time=row['meeting_time'],
                        meeting_place=row['meeting_place'], drop_off_id=row['drop_off_id'],
                        author_confirmed=bool(row['author_confirmed']),
                        responder_confirmed=bool(row['responder_confirmed']),
                        last_message=row['last_message'], last_at=row['last_at'], created_at=row['created_at'])


def _link(conversation_id):
    return f'/messages?c={conversation_id}'


class MessageService(IMessageService):

    def __init__(self, notifications: INotificationService):
        self.notifications = notifications

    def _other_id(self, conversation, user):
        return conversation.responder_id if conversation.post.author_id == user.id else conversation.post.author_id

    def _load(self, conversation_id):
        row = query(CONVERSATION_SELECT + ' WHERE c.id = %s', (conversation_id,), one=True)
        return _conversation(row) if row else None

    def start_conversation(self, post_id, user):
        post = query('SELECT author_id, type, status FROM posts WHERE id = %s', (post_id,), one=True)
        if not post or post['status'] == PostStatus.REMOVED.value:
            raise ServiceError('Post not found.', 404)
        if post['author_id'] == user.id:
            raise ServiceError("You can't message yourself about your own post.")
        if post['status'] != PostStatus.OPEN.value:
            raise ServiceError('This item has already been returned.')

        existing = query('SELECT id FROM conversations WHERE post_id = %s AND responder_id = %s',
                         (post_id, user.id), one=True)
        if existing:
            return self._load(existing['id']), False

        conversation_id = execute('INSERT INTO conversations (post_id, responder_id) VALUES (%s, %s)',
                                  (post_id, user.id))
        opener = 'I found your item!' if post['type'] == PostType.LOST.value else 'I think this is mine!'
        execute('INSERT INTO messages (conversation_id, sender_id, body) VALUES (%s, %s, %s)',
                (conversation_id, user.id, opener))
        conversation = self._load(conversation_id)
        self.notifications.send(post['author_id'],
                                f'@{user.username} messaged you about “{conversation.post.title}”.', _link(conversation_id))
        return conversation, True

    def list_conversations(self, user):
        rows = query(CONVERSATION_SELECT + ' WHERE p.author_id = %s OR c.responder_id = %s', (user.id, user.id))
        conversations = [_conversation(row) for row in rows]
        conversations.sort(key=lambda c: c.last_at or c.created_at, reverse=True)
        return conversations

    def get_conversation(self, conversation_id, user):
        conversation = self._load(conversation_id)
        if not conversation or not conversation.includes(user.id):
            raise ServiceError('Conversation not found.', 404)
        return conversation

    def get_messages(self, conversation, after_id=0):
        rows = query('SELECT * FROM messages WHERE conversation_id = %s AND id > %s ORDER BY id LIMIT 500',
                     (conversation.id, after_id))
        return [Message.from_row(row) for row in rows]

    def send_message(self, conversation, sender, body):
        body = str(body or '').strip()
        if not body or len(body) > 2000:
            raise ServiceError('Messages must be 1–2000 characters.')
        message_id = execute('INSERT INTO messages (conversation_id, sender_id, body) VALUES (%s, %s, %s)',
                             (conversation.id, sender.id, body))
        self.notifications.send(self._other_id(conversation, sender),
                                f'@{sender.username} replied about “{conversation.post.title}”.', _link(conversation.id))
        return Message.from_row(query('SELECT * FROM messages WHERE id = %s', (message_id,), one=True))

    def arrange_meet(self, conversation, user, time, place):
        place = str(place or '').strip()
        if not place or len(place) > 120:
            raise ServiceError('Enter a meeting place.')
        execute('UPDATE conversations SET meeting_time = %s, meeting_place = %s, drop_off_id = NULL WHERE id = %s',
                (time, place, conversation.id))
        # Post it in the chat too, so the other person sees the plan (and gets notified)
        when = f'{time:%a, %b} {time.day} at {time:%I:%M %p}'.replace(' 0', ' ')
        self.send_message(conversation, user, f'Meetup planned: {place}, {when}.')
        return self._load(conversation.id)

    def arrange_drop(self, conversation, user, drop_off_id):
        row = query('SELECT * FROM drop_off_locations WHERE id = %s', (drop_off_id,), one=True)
        if not row:
            raise ServiceError('Choose one of the approved drop-off locations.')
        location = DropOffLocation.from_row(row)
        execute('UPDATE conversations SET drop_off_id = %s, meeting_time = NULL, meeting_place = NULL WHERE id = %s',
                (location.id, conversation.id))
        self.send_message(conversation, user, f'Drop-off planned: {location.name} ({location.hours}).')
        return self._load(conversation.id)

    def confirm_return(self, conversation, user):
        column = 'author_confirmed' if conversation.post.author_id == user.id else 'responder_confirmed'
        execute(f'UPDATE conversations SET {column} = TRUE WHERE id = %s', (conversation.id,))
        self.notifications.send(self._other_id(conversation, user),
                                f'@{user.username} confirmed “{conversation.post.title}” was returned.', _link(conversation.id))

        conversation = self._load(conversation.id)
        if conversation.both_confirmed and conversation.post.status == PostStatus.OPEN:
            execute('UPDATE posts SET status = %s WHERE id = %s', (PostStatus.RESOLVED.value, conversation.post.id))
            conversation = self._load(conversation.id)
        return conversation