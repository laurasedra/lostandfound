"""Posts: the campus board, creating posts, closing and deleting them (PostControl)."""
from datetime import date as Date

from db import execute, query
from models import BUILDINGS, CATEGORIES, Post, PostStatus, PostType
from services.interfaces import IImageStorage, IPostService, ServiceError

POST_SELECT = 'SELECT p.*, u.username AS author_username FROM posts p JOIN users u ON u.id = p.author_id'


class PostService(IPostService):

    def __init__(self, images: IImageStorage):
        self.images = images

    def list_posts(self, q='', type=None, category='', building='', oldest_first=False):
        sql, args = POST_SELECT + ' WHERE p.status = %s', [PostStatus.OPEN.value]

        if type:
            sql += ' AND p.type = %s'
            args.append(PostType(type).value)
        if category in CATEGORIES:
            sql += ' AND p.category = %s'
            args.append(category)
        if building in BUILDINGS:
            sql += ' AND p.building = %s'
            args.append(building)

        q = str(q or '').strip()[:100]
        if q:
            sql += ' AND (p.title LIKE %s OR p.building LIKE %s OR p.description LIKE %s)'
            args += [f'%{q}%'] * 3

        order = 'ASC' if oldest_first else 'DESC'
        sql += f' ORDER BY p.created_at {order}, p.id {order} LIMIT 100'
        return [Post.from_row(row) for row in query(sql, args)]

    def get_post(self, post_id):
        row = query(POST_SELECT + ' WHERE p.id = %s', (post_id,), one=True)
        return Post.from_row(row) if row else None

    def create_post(self, author, type, title, category, building, date, description, photo=None, drop_off_id=None):
        title, description = str(title).strip(), str(description).strip()
        try:
            type = PostType(type)
            date = Date.fromisoformat(str(date))
        except ValueError:
            raise ServiceError('Please complete all fields correctly.')
        if (category not in CATEGORIES or building not in BUILDINGS or not title or len(title) > 80
                or not description or len(description) > 5000):
            raise ServiceError('Please complete all fields correctly.')

        if drop_off_id in ('', None) or type != PostType.FOUND:
            drop_off_id = None
        elif not query('SELECT id FROM drop_off_locations WHERE id = %s', (drop_off_id,), one=True):
            raise ServiceError('Choose one of the approved drop-off locations.')

        filename = self.images.save(photo) if photo and photo.filename else None
        post_id = execute('INSERT INTO posts (author_id, type, title, category, building, date, description, '
                          'image_filename, drop_off_id) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)',
                          (author.id, type.value, title, category, building, date, description, filename, drop_off_id))
        return self.get_post(post_id)

    def _own_post(self, post_id, user):
        post = self.get_post(post_id)
        if not post:
            raise ServiceError('Post not found.', 404)
        if post.author_id != user.id:
            raise ServiceError('Not authorized.', 403)
        return post

    def set_status(self, post_id, user, status):
        post = self._own_post(post_id, user)
        if post.status == PostStatus.REMOVED:
            raise ServiceError('This post was removed by a moderator.', 403)
        try:
            status = PostStatus(status)
        except ValueError:
            raise ServiceError('Invalid status.')
        if status == PostStatus.REMOVED:
            raise ServiceError('Only moderators can remove posts.', 403)
        execute('UPDATE posts SET status = %s WHERE id = %s', (status.value, post_id))
        return self.get_post(post_id)
    
    def delete_post(self, post_id, user):
        post = self._own_post(post_id, user)
        execute('DELETE FROM posts WHERE id = %s', (post_id,))
        self.images.delete(post.image_filename)