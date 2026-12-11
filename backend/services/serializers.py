from sqlalchemy.orm import Session

from configs.database import get_by_ids
from models import Lesson, User, Word, WordGroup
from schemas import (
    AuthUser,
    LessonDetail,
    LessonListItem,
    VideoDetail,
    WordCorespondanceDetail,
    WordDetail,
)


def serialize_word(word: Word) -> WordDetail:
    # Clients prefix `video` with the API base URL, so external videos go through our redirect.
    return WordDetail(id=word.id, string=word.word, video=f"/videos/{word.id}.mp4")


def serialize_lesson(lesson: Lesson, db: Session) -> LessonListItem:
    return LessonListItem(
        id=lesson.id,
        title=lesson.title,
        words=[serialize_word(word) for word in get_by_ids(db, Word, lesson.words)],
    )


def serialize_lesson_detail(lesson: Lesson, db: Session) -> LessonDetail:
    return LessonDetail(
        id=lesson.id,
        title=lesson.title,
        words=[serialize_word(word) for word in get_by_ids(db, Word, lesson.words)],
    )


def serialize_video(word: Word) -> VideoDetail:
    return VideoDetail(id=word.id, url=word.video_url)


def serialize_corespondance(item: WordGroup) -> WordCorespondanceDetail:
    return WordCorespondanceDetail(
        id=item.id,
        label=item.trueLabel,
        words=[w.id for w in item.words],
        matched_words=[serialize_word(w) for w in item.words],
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
