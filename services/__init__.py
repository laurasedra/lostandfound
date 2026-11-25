"""The one shared instance of each service. Routes import from here:

    from services import posts
    posts.list_posts(...)

To swap an implementation (say, store photos somewhere else), change it here only.
"""
from services.auth_service import AuthService
from services.image_storage import LocalImageStorage
from services.message_service import MessageService
from services.moderation_service import ModerationService
from services.notification_service import NotificationService
from services.post_service import PostService

images = LocalImageStorage()
notifications = NotificationService()
auth = AuthService()
posts = PostService(images)
messages = MessageService(notifications)
moderation = ModerationService(posts, auth, notifications)