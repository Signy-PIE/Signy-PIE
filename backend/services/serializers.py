from sqlalchemy.orm import Session

from models import Lesson, User, Video, Word, WordCorespondance
from schemas import (
    AuthUser,
    LessonDetail,
    LessonListItem,
    VideoDetail,
    WordCorespondanceDetail,
    WordDetail,
)


def serialize_word(word: Word) -> WordDetail:
    return WordDetail(id=word.id, string=word.string, video=word.video.url)


def serialize_lesson(lesson: Lesson) -> LessonListItem:
    return LessonListItem(
        id=lesson.id,
        title=lesson.title,
        words=[serialize_word(word) for word in lesson.words],
    )


def serialize_lesson_detail(lesson: Lesson) -> LessonDetail:
    return LessonDetail(
        id=lesson.id,
        title=lesson.title,
        words=[serialize_word(word) for word in lesson.words],
    )


def serialize_video(video: Video) -> VideoDetail:
    return VideoDetail(id=video.id, url=video.url)


def serialize_corespondance(item: WordCorespondance, db: Session) -> WordCorespondanceDetail:
    matched = item.get_words(db)
    return WordCorespondanceDetail(
        id=item.id,
        label=item.label,
        words=item.words,
        matched_words=[serialize_word(w) for w in matched],
    )


def serialize_auth_user(user: User) -> AuthUser:
    return AuthUser(
        id=user.id,
        email=user.email,
        firstName=user.prenom,
        lastName=user.nom,
        avatarUrl=None,
        provider="email",
    )
