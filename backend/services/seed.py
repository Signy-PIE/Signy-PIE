from sqlalchemy.orm import Session

from models import (
    Lesson,
    User,
    Video,
    Word,
    WordCorespondance,
    lesson_words,
    user_lessons_done,
    word_corespondance_words,
)
from services.auth import hash_password
from services.correspondance import normalize_label


def seed_database(db: Session, force: bool = False) -> None:
    age_corresp = db.query(WordCorespondance).filter(WordCorespondance.label == "age").first()
    bj_corresp = db.query(WordCorespondance).filter(WordCorespondance.label == "bonjour-merci").first()
    if bj_corresp is None:
        bj_corresp = (
            db.query(WordCorespondance)
            .filter(WordCorespondance.label == "bonjour/merci")
            .first()
        )
        if bj_corresp is not None:
            bj_corresp.label = "bonjour-merci"
            db.commit()
    word_1 = db.query(Word).filter(Word.id == 1).first()
    has_all_corresp = db.query(WordCorespondance).count() >= 6
    is_aligned = (
        age_corresp is not None
        and 1 in (age_corresp.words or [])
        and bj_corresp is not None
        and word_1 is not None
        and normalize_label(word_1.string) == "age"
        and has_all_corresp
    )

    if not force and is_aligned:
        return

    # Clear previous seed data to ensure key alignment across all tables
    db.query(user_lessons_done).delete()
    db.query(lesson_words).delete()
    db.query(word_corespondance_words).delete()
    db.query(WordCorespondance).delete()
    db.query(Lesson).delete()
    db.query(Word).delete()
    db.query(Video).delete()
    db.query(User).delete()
    db.commit()

    # 1. Videos (aligned with model_meta.json classes 0..5)
    videos = {
        1: Video(id=1, url="/videos/age.mp4"),
        2: Video(id=2, url="/videos/bonjour.mp4"),
        3: Video(id=3, url="/videos/coiffeur.mp4"),
        4: Video(id=4, url="/videos/habiter.mp4"),
        5: Video(id=5, url="/videos/non.mp4"),
        6: Video(id=6, url="/videos/prenom.mp4"),
    }
    db.add_all(videos.values())

    # 2. Words (IDs 1..6 match video IDs 1..6 and model classes; ID 7 is Merci sharing Video 2 with Bonjour)
    words = {
        1: Word(id=1, string="Âge", video=videos[1]),
        2: Word(id=2, string="Bonjour", video=videos[2]),
        3: Word(id=3, string="Coiffeur", video=videos[3]),
        4: Word(id=4, string="Habiter", video=videos[4]),
        5: Word(id=5, string="Non", video=videos[5]),
        6: Word(id=6, string="Prénom", video=videos[6]),
        7: Word(id=7, string="Merci", video=videos[2]),
    }
    db.add_all(words.values())

    # 3. Word Correspondance table (word_corespondance)
    # IDs 1..6 match Videos 1..6, Words 1..6, and model classes; Bonjour maps to words [2, 7]
    corespondances = [
        WordCorespondance(id=1, label="age", words=[1], word_items=[words[1]]),
        WordCorespondance(id=2, label="bonjour-merci", words=[2, 7], word_items=[words[2], words[7]]),
        WordCorespondance(id=3, label="coiffeur", words=[3], word_items=[words[3]]),
        WordCorespondance(id=4, label="habiter", words=[4], word_items=[words[4]]),
        WordCorespondance(id=5, label="non", words=[5], word_items=[words[5]]),
        WordCorespondance(id=6, label="prenom", words=[6], word_items=[words[6]]),
    ]
    db.add_all(corespondances)

    # 4. Lessons
    lessons = {
        1: Lesson(id=1, title="Les salutations", words=[words[2], words[7]]),
        2: Lesson(id=2, title="Les bases", words=[words[4], words[5]]),
        3: Lesson(id=3, title="Les expressions utiles", words=[words[1], words[6]]),
    }
    db.add_all(lessons.values())

    # 5. Users
    users = {
        1: User(
            id=1,
            nom="Dupont",
            prenom="Alice",
            email="alice@example.com",
            password=hash_password("password123"),
            premium=True,
            lessons_done=[lessons[1]],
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
