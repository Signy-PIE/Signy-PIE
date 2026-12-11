from datetime import datetime

from pydantic import BaseModel

# ── Word ──────────────────────────────────────────────────────────────────────

class WordListItem(BaseModel):
    id: int
    string: str
    video: str


class WordDetail(BaseModel):
    id: int
    string: str
    video: str


# ── Lesson ────────────────────────────────────────────────────────────────────

class LessonListItem(BaseModel):
    id: int
    title: str
    words: list[WordDetail]


class LessonDetail(LessonListItem):
    id: int
    title: str
    words: list[WordDetail]


# ── User ──────────────────────────────────────────────────────────────────────

class UserListItem(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str
    premium: bool
    creation_date: datetime
    lessons_done: list[LessonListItem]


class UserDetail(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str
    premium: bool
    creation_date: datetime
    lessons_done: list[LessonListItem]


# ── Auth ─────────────────────────────────────────────────────────────────────

class AuthUser(BaseModel):
    id: int
    email: str
    firstName: str
    lastName: str
    avatarUrl: str | None = None
    provider: str = "email"


class AuthLoginCredentials(BaseModel):
    email: str
    password: str


class AuthRegisterCredentials(BaseModel):
    firstName: str
    lastName: str
    email: str
    password: str


# ── Video ─────────────────────────────────────────────────────────────────────
class VideoListItem(BaseModel):
    id: int
    url: str


class VideoDetail(VideoListItem):
    id: int
    url: str


# ── Word Corespondance ────────────────────────────────────────────────────────

class WordCorespondanceListItem(BaseModel):
    id: int
    label: str
    words: list[int]


class WordCorespondanceDetail(BaseModel):
    id: int
    label: str
    words: list[int]
    matched_words: list[WordDetail] = []


# ── AI ────────────────────────────────────────────────────────────────────────

class AIWordResponse(BaseModel):
    word: str
    confidence: float | None = None
    label: str
    true_label: str | None = None
    matched_word_ids: list[int] = []
    matched_words: list[str] = []
    is_valid: bool = True
    tested_word: str | None = None
    message: str | None = None