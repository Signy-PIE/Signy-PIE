from sqlalchemy import text
from sqlalchemy.orm import Session

from configs.database import Base
from models import Lesson, User, Word, WordGroup
from services.words_data import WORDS

LESSONS = {
    1: (
        "Bonjour ! — Saluer et être poli",
        ["bonjour", "salut", "au-revoir", "merci", "s-il-te-plait", "oui", "non"],
    ),
    2: (
        "Bonjour ! — Gérer l'échange en LSF",
        ["encore", "comprendre", "repeter", "lentement", "signer", "parler", "pardon"],
    ),
    3: (
        "Moi, toi, nous — Pronoms et identité",
        ["moi", "toi", "lui-elle", "nous", "vous", "nom", "prenom", "age"],
    ),
    4: (
        "Moi, toi, nous — Personnes et présentation",
        ["personne", "homme", "femme", "enfant", "etre", "s-appeler", "habiter", "venir"],
    ),
    5: (
        "D'où viens-tu ? — Pays, villes et repères",
        ["france", "ville", "pays", "ici", "la-bas", "ou", "chez", "maison"],
    ),
    6: (
        "D'où viens-tu ? — Logement et déplacements",
        ["appartement", "vivre", "habiter", "venir", "partir", "arriver", "paris"],
    ),
}

# Declare only signs shared by multiple dictionary words.
WORD_GROUPS = {
    "bonjour/merci": ["bonjour", "merci"],
}


def seed_database(db: Session, force: bool = False) -> None:
    has_existing_data = any(
        db.query(model).first() is not None
        for model in (Lesson, Word, WordGroup, User)
    )
    if not force and has_existing_data:
        sync_words(db)
        sync_curriculum(db)
        return

    # Clear previous seed data to ensure key alignment across all tables.
    db.query(Lesson).delete()
    db.query(Word).delete()
    db.query(WordGroup).delete()
    db.query(User).delete()
    db.commit()

    sync_words(db)
    sync_curriculum(db)


def sync_curriculum(db: Session) -> None:
    dictionary = {entry["id"]: entry for entry in WORDS}
    words = {word.word: word for word in db.query(Word).all()}
    groups = {group.trueLabel: group for group in db.query(WordGroup).all()}

    for group in groups.values():
        if group.trueLabel not in WORD_GROUPS:
            for word in group.words:
                word.group_id = None
            db.delete(group)
    for word in words.values():
        word.group_id = None
    db.flush()

    groups = {group.trueLabel: group for group in db.query(WordGroup).all()}
    for label in WORD_GROUPS:
        if label not in groups:
            group = WordGroup(trueLabel=label)
            db.add(group)
            groups[label] = group
    db.flush()

    for group_label, word_ids in WORD_GROUPS.items():
        for word_id in word_ids:
            word = words[dictionary[word_id]["label"]]
            word.group_id = groups[group_label].id

    for lesson_id, (title, word_ids) in LESSONS.items():
        lesson = db.get(Lesson, lesson_id)
        if lesson is None:
            lesson = Lesson(id=lesson_id, title=title, words=[])
            db.add(lesson)
        lesson.title = title
        lesson.words = [words[dictionary[word_id]["label"]].id for word_id in word_ids]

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
