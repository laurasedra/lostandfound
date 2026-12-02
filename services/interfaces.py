"""Service interfaces: what each control object in the design can do.

These match the control objects in the sequence diagrams (PostControl, MessageControl,
ModerationControl). Routes only talk to these methods, never to the database directly,
so a teammate can change how a service works without touching the routes.

Each interface is an abstract class. A concrete service (e.g. PostService in
post_service.py) inherits from it and must implement every method, or Python
refuses to create it.

When something goes wrong in a way the user should hear about (wrong password,
post not found, not your post), a service raises ServiceError with a message and
an HTTP status. app.py turns that into a JSON error response. An optional `code`
gives the browser something to check, e.g. 'unverified' sends people to /verify.
"""
from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Optional

from models import Conversation, Message, Notification, Post, PostStatus, PostType, Report, ReportStatus, User


class ServiceError(Exception):
    def __init__(self, message, status=400, code=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code


class IAuthService(ABC):
    @abstractmethod
    def register(self, username: str, email: str, password: str) -> User:
        """Create an account. Raises ServiceError if anything is invalid or taken."""

    @abstractmethod
    def login(self, email: str, password: str) -> User:
        """Check the password. Locks the account after repeated failures; refuses banned users."""

    @abstractmethod
    def get_user(self, user_id: int) -> Optional[User]:
        """The user with this id, or None."""

    @abstractmethod
    def send_verification_code(self, user: User) -> None:
        """verifyEmail() step 1: email a 6-digit code to the user's campus address."""

    @abstractmethod
    def verify_email(self, user: User, code: str) -> User:
        """verifyEmail() step 2: check the code and mark the account verified."""

    @abstractmethod
    def request_password_reset(self, email: str) -> None:
        """resetPassword() step 1: email a 6-digit reset code. Does nothing (and says nothing)
        if no account has that email, so the form can't be used to find out who's signed up."""

    @abstractmethod
    def reset_password(self, email: str, code: str, new_password: str) -> User:
        """resetPassword() step 2: check the code and set the new password."""


class INotificationService(ABC):
    @abstractmethod
    def send(self, user_id: int, text: str, link: Optional[str] = None) -> None:
        """send(): add a notification for a user."""

    @abstractmethod
    def list_for(self, user: User, limit: int = 20) -> list[Notification]:
        """The user's most recent notifications, newest first."""

    @abstractmethod
    def unread_count(self, user: User) -> int:
        """How many unread notifications the user has (the number on the bell)."""

    @abstractmethod
    def mark_read(self, user: User, link: Optional[str] = None) -> None:
        """markRead(): all of the user's notifications, or only those pointing at `link`."""


class IImageStorage(ABC):
    @abstractmethod
    def save(self, upload) -> str:
        """Check and store an uploaded photo (a werkzeug FileStorage). Returns the stored filename."""

    @abstractmethod
    def delete(self, filename: str) -> None:
        """Remove a stored photo. Does nothing if it's already gone."""


class IPostService(ABC):
    @abstractmethod
    def list_posts(self, q: str = '', type: Optional[PostType] = None, category: str = '',
                   building: str = '', oldest_first: bool = False) -> list[Post]:
        """Open posts for the campus board, filtered and sorted."""

    @abstractmethod
    def get_post(self, post_id: int) -> Optional[Post]:
        """One post, or None."""

    @abstractmethod
    def create_post(self, author: User, type: PostType, title: str, category: str, building: str,
                    date: date, description: str, photo=None, drop_off_id: Optional[int] = None) -> Post:
        """createPost(): validate and save a new post, with an optional photo.
        Found posts can say which drop-off location the item was left at."""

    @abstractmethod
    def set_status(self, post_id: int, user: User, status: PostStatus) -> Post:
        """markResolved() / reopen. Only the author may do this."""

    @abstractmethod
    def delete_post(self, post_id: int, user: User) -> None:
        """deletePost(). Only the author may do this."""


class IMessageService(ABC):
    @abstractmethod
    def start_conversation(self, post_id: int, user: User) -> tuple[Conversation, bool]:
        """foundReply() / sendDM(): open a conversation with the post's author.
        Returns (conversation, created). If one already exists, returns it with created=False."""

    @abstractmethod
    def list_conversations(self, user: User) -> list[Conversation]:
        """The user's conversations, most recent activity first."""

    @abstractmethod
    def get_conversation(self, conversation_id: int, user: User) -> Conversation:
        """A conversation the user is part of. Raises ServiceError(404) otherwise."""

    @abstractmethod
    def get_messages(self, conversation: Conversation, after_id: int = 0) -> list[Message]:
        """Messages in order. after_id lets the page fetch only new ones."""

    @abstractmethod
    def send_message(self, conversation: Conversation, sender: User, body: str) -> Message:
        """send()"""

    @abstractmethod
    def arrange_meet(self, conversation: Conversation, user: User, time: datetime, place: str) -> Conversation:
        """arrangeMeet(time, place)"""

    @abstractmethod
    def arrange_drop(self, conversation: Conversation, user: User, drop_off_id: int) -> Conversation:
        """arrangeDrop(): choose one of the approved drop-off locations."""

    @abstractmethod
    def confirm_return(self, conversation: Conversation, user: User) -> Conversation:
        """confirmReturn(): record this side's confirmation; resolve the post once both confirm."""


class IModerationService(ABC):
    @abstractmethod
    def report_post(self, reporter: User, post_id: int, reason: str, evidence: str = '') -> Report:
        """submit(): file a report about a post."""

    @abstractmethod
    def list_reports(self, moderator: User, status: Optional[ReportStatus] = ReportStatus.OPEN) -> list[Report]:
        """Reports for the moderator screen. Moderators only."""

    @abstractmethod
    def close_report(self, moderator: User, report_id: int, status: ReportStatus) -> Report:
        """review() / close(): mark a report resolved or dismissed."""

    @abstractmethod
    def remove_post(self, moderator: User, post_id: int) -> Post:
        """Take a post off the board (status 'removed')."""

    @abstractmethod
    def ban_user(self, moderator: User, user_id: int, reason: str) -> User:
        """banUser(): block an account from signing in."""

    @abstractmethod
    def get_chat_logs(self, moderator: User, post_id: int) -> list[dict]:
        """investigateReport(): every conversation about a post, with its messages."""