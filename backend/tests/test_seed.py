import pytest
from sqlalchemy.exc import IntegrityError

from models import Lesson, User, Word, WordGroup
from services.seed import seed_database
from services.words_data import WORDS


def test_restart_keeps_accounts(db):
    db.add(User(nom="Doe", prenom="Jane", email="jane@example.com", password="x"))
    db.commit()

    seed_database(db)  # Startup sync must not remove existing accounts.

    assert db.query(User).filter(User.email == "jane@example.com").count() == 1


def test_seeded_words_come_only_from_the_dictionary(db):
    assert {word.word for word in db.query(Word).all()} == {
        entry["label"] for entry in WORDS
    }


def test_seed_does_not_create_users(db):
    assert db.query(User).count() == 0


def test_seed_contains_the_six_complete_a1_lessons(db):
    lessons = {lesson.id: lesson for lesson in db.query(Lesson).all()}
    words = {word.id: word.word for word in db.query(Word).all()}
    lesson_words = {
        lesson_id: [words[word_id] for word_id in lesson.words]
        for lesson_id, lesson in lessons.items()
    }

    assert len(lessons) == 6
    assert lesson_words[1] == [
        "Bonjour", "Salut", "Au revoir", "Merci", "S'il te plaît", "Oui", "Non",
    ]
    assert lesson_words[2] == [
        "Encore", "Comprendre", "Répéter", "Lentement", "Signer", "Parler", "Pardon",
    ]
    assert lesson_words[3] == ["Moi", "Toi", "Lui/Elle", "Nous", "Vous", "Nom", "Prénom", "Âge"]
    assert lesson_words[4] == [
        "Personne", "Homme", "Femme", "Enfant", "Être", "S'appeler", "Habiter", "Venir",
    ]
    assert lesson_words[5] == ["France", "Ville", "Pays", "Ici", "Là-bas", "Où", "Chez", "Maison"]
    assert lesson_words[6] == [
        "Appartement", "Vivre", "Habiter", "Venir", "Partir", "Arriver", "Paris",
    ]
    assert all("ne-pas-comprendre" not in words for words in lesson_words.values())


def test_word_cannot_reference_an_unknown_group(db):
    db.add(Word(word="Test", video_url="https://example.com/test.mp4", group_id=999))

    with pytest.raises(IntegrityError):
        db.commit()


def test_group_with_words_cannot_be_deleted(db):
    with pytest.raises(IntegrityError):
        db.query(WordGroup).filter(WordGroup.trueLabel == "bonjour/merci").delete()
