from sqlalchemy import text
from sqlalchemy.orm import Session

from configs.database import Base
from models import Lesson, User, Word, WordGroup
from services.auth import hash_password
from services.correspondance import normalize_label
from services.words_data import WORDS


def seed_database(db: Session, force: bool = False) -> None:
    age_corresp = db.query(WordGroup).filter(WordGroup.trueLabel == "age").first()
    bj_corresp = db.query(WordGroup).filter(WordGroup.trueLabel == "bonjour-merci").first()
    if bj_corresp is None:
        bj_corresp = (
            db.query(WordGroup)
            .filter(WordGroup.trueLabel == "bonjour/merci")
            .first()
        )
        if bj_corresp is not None:
            bj_corresp.trueLabel = "bonjour-merci"
            db.commit()
    word_1 = db.query(Word).filter(Word.id == 1).first()
    has_all_corresp = db.query(WordGroup).count() >= 5
    is_aligned = (
        age_corresp is not None
        and bj_corresp is not None
        and word_1 is not None
        and normalize_label(word_1.word) == "age"
        and word_1.group_id == age_corresp.id
        and has_all_corresp
    )

    if not force and is_aligned:
        return

    # Clear previous seed data to ensure key alignment across all tables
    db.query(Lesson).delete()
    db.query(Word).delete()
    db.query(WordGroup).delete()
    db.query(User).delete()
    db.commit()

    # 1. Word groups: one per sign known by the AI model (Bonjour and Merci share the same sign).
    # The model also knows "coiffeur" (ID 3), left out because it has no video.
    db.add_all([
        WordGroup(id=1, trueLabel="age"),
        WordGroup(id=2, trueLabel="bonjour-merci"),
        WordGroup(id=4, trueLabel="habiter"),
        WordGroup(id=5, trueLabel="non"),
        WordGroup(id=6, trueLabel="prenom"),
    ])

    # 2. Words of these groups. Their video comes from sync_words.
    db.add_all([
        Word(id=1, word="Âge", video_url="/videos/age.mp4", group_id=1),
        Word(id=2, word="Bonjour", video_url="/videos/bonjour.mp4", group_id=2),
        Word(id=4, word="Habiter", video_url="/videos/habiter.mp4", group_id=4),
        Word(id=5, word="Non", video_url="/videos/non.mp4", group_id=5),
        Word(id=6, word="Prénom", video_url="/videos/prenom.mp4", group_id=6),
        Word(id=7, word="Merci", video_url="/videos/merci.mp4", group_id=2),
    ])

    # 3. Lessons
    db.add_all([
        Lesson(id=1, title="Les salutations", words=[2, 7]),
        Lesson(id=2, title="Les bases", words=[4, 5]),
        Lesson(id=3, title="Les expressions utiles", words=[1, 6]),
    ])

    # 4. Users
    users = {
        1: User(
            id=1,
            nom="Dupont",
            prenom="Alice",
            email="alice@example.com",
            password=hash_password("password123"),
            premium=True,
            lessons_done=[1],
        ),
        2: User(
            id=2,
            nom="Martin",
            prenom="Bob",
            email="bob@example.com",
            password=hash_password("password123"),
            premium=False,
            lessons_done=[],
        ),
    }
    db.add_all(users.values())
    db.commit()


def sync_words(db: Session) -> None:
    """Add missing WORDS and update their video, without touching other data."""
    sync_id_sequences(db)
    words = {word.word: word for word in db.query(Word).all()}
    for entry in WORDS:
        word = words.get(entry["label"])
        if word is None:
            db.add(Word(word=entry["label"], video_url=entry["video_url"]))
        else:
            word.video_url = entry["video_url"]
    db.commit()


def sync_id_sequences(db: Session) -> None:
    """Seeded rows have explicit ids, which PostgreSQL does not count when it picks the next id."""
    if db.get_bind().dialect.name != "postgresql":
        return
    for table in Base.metadata.tables:
        db.execute(text(
            f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), (SELECT COALESCE(MAX(id), 1) FROM {table}))"
        ))
