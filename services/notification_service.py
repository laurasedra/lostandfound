"""Notifications: 'someone messaged you', 'they replied', 'your report was reviewed' (section 3.9)."""
from db import execute, query
from models import Notification
from services.interfaces import INotificationService


class NotificationService(INotificationService):

    def send(self, user_id, text, link=None):
        # Don't pile up the same alert: if an unread one already points at this link, just freshen it
        existing = query('SELECT id FROM notifications WHERE user_id = %s AND link <=> %s AND is_read = FALSE',
                         (user_id, link), one=True)
        if existing:
            execute('UPDATE notifications SET text = %s, created_at = NOW() WHERE id = %s', (text[:255], existing['id']))
        else:
            execute('INSERT INTO notifications (user_id, text, link) VALUES (%s, %s, %s)', (user_id, text[:255], link))

    def list_for(self, user, limit=20):
        rows = query('SELECT * FROM notifications WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT %s',
                     (user.id, limit))
        return [Notification.from_row(row) for row in rows]

    def unread_count(self, user):
        row = query('SELECT COUNT(*) AS n FROM notifications WHERE user_id = %s AND is_read = FALSE', (user.id,), one=True)
        return row['n']

    def mark_read(self, user, link=None):
        if link is None:
            execute('UPDATE notifications SET is_read = TRUE WHERE user_id = %s', (user.id,))
        else:
            execute('UPDATE notifications SET is_read = TRUE WHERE user_id = %s AND link = %s', (user.id, link))
