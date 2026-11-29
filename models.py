"""The entity classes from the class diagram (section 5.3.1 of the analysis document and figure 4-1, section 4.2 of the design document), plus the enumerations.

Each class mirrors one database table. `from_row` builds an object from a row that
db.query() returned, and `to_dict` turns it into what the browser receives as JSON.
Services create and return these objects; routes call to_dict() on them.
"""
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Optional


# ---------- Enumerations ----------
# str + Enum so the value can go straight into SQL and JSON ('Lost', 'open', ...)

class Role(str, Enum):
    USER = 'user'
    MODERATOR = 'moderator'


class PostType(str, Enum):
    LOST = 'Lost'
    FOUND = 'Found'


class PostStatus(str, Enum):
    OPEN = 'open'
    RESOLVED = 'resolved'   # item returned
    REMOVED = 'removed'     # taken down by a moderator


class ReportStatus(str, Enum):
    OPEN = 'open'
    RESOLVED = 'resolved'   # moderator took action
    DISMISSED = 'dismissed' # no violation found


# Fixed choices shown on the board and the report form
CATEGORIES = ['Electronics', 'Keys & IDs', 'Bottles & bags', 'Clothing', 'Other']
BUILDINGS = ['Campus Center', 'Library', 'New Academic Building', 'Recreation Center', 'Other']


def _iso(value):
    return value.isoformat() if value else None


# ---------- Entities ----------

@dataclass
class User:
    id: int
    username: str
    email: str
    role: Role = Role.USER
    is_verified: bool = False
    is_banned: bool = False
    ban_reason: Optional[str] = None
    failed_logins: int = 0
    locked_until: Optional[datetime] = None
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row):
        return cls(id=row['id'], username=row['username'], email=row['email'], role=Role(row['role']),
                   is_verified=bool(row['is_verified']), is_banned=bool(row['is_banned']),
                   ban_reason=row.get('ban_reason'), failed_logins=row['failed_logins'], locked_until=row['locked_until'],
                   created_at=row['created_at'])

    @property
    def is_moderator(self):
        return self.role == Role.MODERATOR

    def is_locked(self, now=None):
        return self.locked_until is not None and self.locked_until > (now or datetime.now())

    def to_dict(self):
        """What the signed-in user sees about themselves. Never includes the password hash."""
        return dict(id=self.id, username=self.username, email=self.email, role=self.role.value,
                    is_verified=self.is_verified)


@dataclass
class DropOffLocation:
    id: int
    name: str
    building: str
    hours: str

    @classmethod
    def from_row(cls, row):
        return cls(id=row['id'], name=row['name'], building=row['building'], hours=row['hours'])

    def to_dict(self):
        return dict(id=self.id, name=self.name, building=self.building, hours=self.hours)


@dataclass
class Post:
    id: int
    author_id: int
    author_username: str
    type: PostType
    title: str
    category: str
    building: str
    date: date
    description: str
    image_filename: Optional[str] = None
    drop_off_id: Optional[int] = None
    status: PostStatus = PostStatus.OPEN
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row):
        """Expects the post columns plus author_username (see PostService)."""
        return cls(id=row['id'], author_id=row['author_id'], author_username=row['author_username'],
                   type=PostType(row['type']), title=row['title'], category=row['category'],
                   building=row['building'], date=row['date'], description=row['description'],
                   image_filename=row['image_filename'], drop_off_id=row['drop_off_id'],
                   status=PostStatus(row['status']), created_at=row['created_at'])

    @property
    def image_url(self):
        return '/static/uploads/' + self.image_filename if self.image_filename else None

    def to_dict(self):
        return dict(id=self.id, author_id=self.author_id, author_username=self.author_username,
                    type=self.type.value, title=self.title, category=self.category,
                    building=self.building, date=_iso(self.date), description=self.description,
                    image_url=self.image_url, drop_off_id=self.drop_off_id, status=self.status.value,
                    created_at=_iso(self.created_at))

    def summary(self):
        """The short version shown on the item card inside a conversation."""
        return dict(id=self.id, type=self.type.value, title=self.title, category=self.category,
                    building=self.building, date=_iso(self.date), status=self.status.value,
                    image_url=self.image_url)


@dataclass
class Message:
    id: int
    conversation_id: int
    sender_id: int
    body: str
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row):
        return cls(id=row['id'], conversation_id=row['conversation_id'], sender_id=row['sender_id'],
                   body=row['body'], created_at=row['created_at'])

    def to_dict(self):
        return dict(id=self.id, sender_id=self.sender_id, body=self.body, created_at=_iso(self.created_at))


@dataclass
class Conversation:
    id: int
    post: Post
    responder_id: int
    responder_username: str
    meeting_time: Optional[datetime] = None
    meeting_place: Optional[str] = None
    drop_off_id: Optional[int] = None
    author_confirmed: bool = False
    responder_confirmed: bool = False
    last_message: Optional[str] = None
    last_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    def includes(self, user_id):
        return user_id in (self.post.author_id, self.responder_id)

    @property
    def both_confirmed(self):
        return self.author_confirmed and self.responder_confirmed

    def to_dict(self, viewer_id):
        """Seen from one person's side: 'me' is the viewer, 'other' is the person they're talking to."""
        i_am_author = self.post.author_id == viewer_id
        return dict(
            id=self.id,
            other_username=self.responder_username if i_am_author else self.post.author_username,
            i_am_author=i_am_author,
            me_confirmed=self.author_confirmed if i_am_author else self.responder_confirmed,
            them_confirmed=self.responder_confirmed if i_am_author else self.author_confirmed,
            meeting_time=_iso(self.meeting_time),
            meeting_place=self.meeting_place,
            drop_off_id=self.drop_off_id,
            last_message=self.last_message,
            last_at=_iso(self.last_at or self.created_at),
            post=self.post.summary(),
        )


@dataclass
class Report:
    id: int
    reporter_id: int
    post_id: int
    reason: str
    evidence: Optional[str] = None
    status: ReportStatus = ReportStatus.OPEN
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row):
        return cls(id=row['id'], reporter_id=row['reporter_id'], post_id=row['post_id'], reason=row['reason'],
                   evidence=row['evidence'], status=ReportStatus(row['status']), created_at=row['created_at'])

    def to_dict(self):
        return dict(id=self.id, reporter_id=self.reporter_id, post_id=self.post_id, reason=self.reason,
                    evidence=self.evidence, status=self.status.value, created_at=_iso(self.created_at))


@dataclass
class Notification:
    id: int
    user_id: int
    text: str
    link: Optional[str] = None
    is_read: bool = False
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row):
        return cls(id=row['id'], user_id=row['user_id'], text=row['text'], link=row['link'],
                   is_read=bool(row['is_read']), created_at=row['created_at'])

    def to_dict(self):
        return dict(id=self.id, text=self.text, link=self.link, is_read=self.is_read,
                    created_at=_iso(self.created_at))