"""Reports and moderation (ModerationControl): report a post, review reports, remove posts, ban users."""
from db import execute, query
from models import PostStatus, Report, ReportStatus, Role
from services.interfaces import (IModerationService, INotificationService, IPostService, IAuthService,
                                 ServiceError)


def _require_moderator(user):
    if not user or user.role != Role.MODERATOR:
        raise ServiceError('Moderators only.', 403)


class ModerationService(IModerationService):

    def __init__(self, posts: IPostService, auth: IAuthService, notifications: INotificationService):
        self.posts = posts
        self.auth = auth
        self.notifications = notifications

    # ----- Anyone signed in -----

    def report_post(self, reporter, post_id, reason, evidence=''):
        post = self.posts.get_post(post_id)
        if not post or post.status == PostStatus.REMOVED:
            raise ServiceError('Post not found.', 404)
        if post.author_id == reporter.id:
            raise ServiceError("You can't report your own post.")
        reason, evidence = str(reason or '').strip(), str(evidence or '').strip()
        if not reason or len(reason) > 500:
            raise ServiceError('Tell us what’s wrong (up to 500 characters).')
        if len(evidence) > 5000:
            raise ServiceError('Evidence is limited to 5000 characters.')
        if query('SELECT id FROM reports WHERE post_id = %s AND reporter_id = %s AND status = %s',
                 (post_id, reporter.id, ReportStatus.OPEN.value), one=True):
            raise ServiceError('You already reported this post. A moderator will review it.', 409)

        report_id = execute('INSERT INTO reports (reporter_id, post_id, reason, evidence) VALUES (%s, %s, %s, %s)',
                            (reporter.id, post_id, reason, evidence or None))
        return self._get(report_id)

    # ----- Moderators only -----

    def list_reports(self, moderator, status=ReportStatus.OPEN):
        _require_moderator(moderator)
        sql, args = 'SELECT * FROM reports', []
        if status:
            sql += ' WHERE status = %s'
            args.append(ReportStatus(status).value)
        rows = query(sql + ' ORDER BY created_at DESC, id DESC LIMIT 200', args)
        return [Report.from_row(row) for row in rows]

    def close_report(self, moderator, report_id, status):
        _require_moderator(moderator)
        report = self._get(report_id)
        if not report:
            raise ServiceError('Report not found.', 404)
        status = ReportStatus(status)
        if status == ReportStatus.OPEN:
            raise ServiceError('Choose resolved or dismissed.')
        execute('UPDATE reports SET status = %s WHERE id = %s', (status.value, report_id))

        outcome = 'action was taken' if status == ReportStatus.RESOLVED else 'no rules were broken'
        self.notifications.send(report.reporter_id, f'A moderator reviewed your report: {outcome}.',
                                f'/items/{report.post_id}')
        return self._get(report_id)

    def remove_post(self, moderator, post_id):
        _require_moderator(moderator)
        post = self.posts.get_post(post_id)
        if not post:
            raise ServiceError('Post not found.', 404)
        execute('UPDATE posts SET status = %s WHERE id = %s', (PostStatus.REMOVED.value, post_id))
        self.notifications.send(post.author_id, f'Your post “{post.title}” was removed by a moderator.')
        return self.posts.get_post(post_id)

    def ban_user(self, moderator, user_id, reason):
        _require_moderator(moderator)
        user = self.auth.get_user(user_id)
        if not user:
            raise ServiceError('User not found.', 404)
        if user.role == Role.MODERATOR:
            raise ServiceError("Moderators can't be banned here.")
        reason = str(reason or '').strip()
        if not reason or len(reason) > 255:
            raise ServiceError('Give a short reason for the ban (up to 255 characters).')
        execute('UPDATE users SET is_banned = TRUE, ban_reason = %s WHERE id = %s', (reason, user_id))
        return self.auth.get_user(user_id)

    def get_chat_logs(self, moderator, post_id):
        _require_moderator(moderator)
        # Privacy: moderators only see chats about a post someone has reported (section 3.7)
        if not query('SELECT id FROM reports WHERE post_id = %s LIMIT 1', (post_id,), one=True):
            raise ServiceError('Chats can only be read for posts that have been reported.', 403)
        conversations = query('SELECT c.id, u.username AS responder_username FROM conversations c '
                              'JOIN users u ON u.id = c.responder_id WHERE c.post_id = %s ORDER BY c.id', (post_id,))
        logs = []
        for c in conversations:
            rows = query('SELECT m.body, m.created_at, u.username FROM messages m JOIN users u ON u.id = m.sender_id '
                         'WHERE m.conversation_id = %s ORDER BY m.id', (c['id'],))
            logs.append(dict(conversation_id=c['id'], responder_username=c['responder_username'],
                             messages=[dict(username=r['username'], body=r['body'],
                                            created_at=r['created_at'].isoformat()) for r in rows]))
        return logs

    def _get(self, report_id):
        row = query('SELECT * FROM reports WHERE id = %s', (report_id,), one=True)
        return Report.from_row(row) if row else None
