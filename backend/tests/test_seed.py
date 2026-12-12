import pytest
from sqlalchemy.exc import IntegrityError

from models import User, Word, WordGroup
from services.seed import seed_database


def test_restart_keeps_accounts(db):
    db.add(User(nom="Doe", prenom="Jane", email="jane@example.com", password="x"))
    db.commit()

    seed_database(db)  # Runs at every startup; a misaligned check would wipe all tables.

    assert db.query(User).filter(User.email == "jane@example.com").count() == 1


def test_word_cannot_reference_an_unknown_group(db):
    db.add(Word(word="Test", video_url="https://example.com/test.mp4", group_id=999))

    with pytest.raises(IntegrityError):
        db.commit()


def test_group_with_words_cannot_be_deleted(db):
    with pytest.raises(IntegrityError):
        db.query(WordGroup).filter(WordGroup.id == 2).delete()
