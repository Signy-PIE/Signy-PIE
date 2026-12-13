"""Run on a freshly seeded database and, read-only, on the one the app uses (DATABASE_URL or signy.db)."""
from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from configs.database import engine
from models import Lesson, User, Word, WordGroup
from services.seed import WORD_GROUPS
from services.words_data import WORDS

WORD_LABELS_BY_ID = {entry["id"]: entry["label"] for entry in WORDS}

COLUMNS = {
    "users": {"id", "nom", "prenom", "email", "password", "lessons_done", "creation_date", "premium"},
    "lessons": {"id", "title", "words"},
    "words": {"id", "word", "video_url", "group_id"},
    "word_groups": {"id", "trueLabel"},
}


@pytest.fixture(params=["seeded", "app"])
def any_db(request):
    if request.param == "seeded":
        yield request.getfixturevalue("db")
        return
    if engine.dialect.name == "sqlite" and not Path(engine.url.database).exists():
        pytest.skip("The app has no database yet")
    with Session(engine) as session:
        yield session


def test_tables_and_columns(any_db):
    inspector = inspect(any_db.connection())

    columns = {table: inspector.get_columns(table) for table in inspector.get_table_names()}

    assert {table: {c["name"] for c in cols} for table, cols in columns.items()} == COLUMNS
    optional = {(table, c["name"]) for table, cols in columns.items() for c in cols if c["nullable"]}
    assert optional == {("words", "group_id")}


def test_keys_and_unique_columns(any_db):
    inspector = inspect(any_db.connection())

    for table in COLUMNS:
        assert inspector.get_pk_constraint(table)["constrained_columns"] == ["id"], table
    [key] = inspector.get_foreign_keys("words")
    assert (key["constrained_columns"], key["referred_table"], key["referred_columns"]) == (
        ["group_id"], "word_groups", ["id"],
    )
    for table, column in (("users", "email"), ("word_groups", "trueLabel")):
        unique = [index["column_names"] for index in inspector.get_indexes(table) if index["unique"]]
        assert [column] in unique, table


def test_words_are_in_the_right_groups(any_db):
    assert all(len(word_ids) >= 2 for word_ids in WORD_GROUPS.values())

    groups = {
        group.trueLabel: {word.word for word in group.words}
        for group in any_db.query(WordGroup)
    }
    expected_groups = {
        label: {WORD_LABELS_BY_ID[word_id] for word_id in word_ids}
        for label, word_ids in WORD_GROUPS.items()
    }

    assert groups == expected_groups


def test_every_reference_exists(any_db):
    words = {word.id: word for word in any_db.query(Word)}
    group_ids = {group.id for group in any_db.query(WordGroup)}
    lessons = any_db.query(Lesson).all()
    lesson_ids = {lesson.id for lesson in lessons}

    assert [w.word for w in words.values() if w.group_id is not None and w.group_id not in group_ids] == []
    assert [
        (lesson.title, word_id)
        for lesson in lessons
        for word_id in lesson.words
        if word_id not in words
    ] == []
    assert [user.id for user in any_db.query(User) if not set(user.lessons_done) <= lesson_ids] == []


def test_words_are_unique_and_have_a_video(any_db):
    words = any_db.query(Word).all()

    assert len({word.word for word in words}) == len(words)
    assert [word.word for word in words if not word.video_url] == []
