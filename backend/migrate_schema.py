"""One-off migration from the old 8-table schema to users / lessons / words / word_groups.

Run it from backend/ with the server stopped: python migrate_schema.py
"""
import shutil

from sqlalchemy import Connection, MetaData, inspect

from configs.database import Base, engine
from models import Lesson, User, Word, WordGroup

# Children first, so that foreign keys never block a drop.
OLD_TABLES = [
    "user_lessons_done",
    "lesson_words",
    "word_corespondance_words",
    "word_corespondance",
    "words",
    "videos",
    "lessons",
    "users",
]


def migrate(conn: Connection) -> None:
    if conn.dialect.name == "sqlite":
        # sqlite3 does not open a transaction for DROP/CREATE by itself.
        conn.exec_driver_sql("BEGIN IMMEDIATE")

    old = MetaData()
    old.reflect(conn, only=OLD_TABLES)
    rows = {name: conn.execute(old.tables[name].select()).mappings().all() for name in OLD_TABLES}

    # Coiffeur has no video: leave it out, along with its word group.
    removed = {row["id"] for row in rows["words"] if row["string"] == "Coiffeur"}

    def linked(table: str, owner: str, owner_id: int, target: str) -> list[int]:
        ids = (row[target] for row in rows[table] if row[owner] == owner_id)
        return sorted(i for i in ids if target != "word_id" or i not in removed)

    urls = {row["id"]: row["url"] for row in rows["videos"]}
    group_of: dict[int, int] = {}
    for row in rows["word_corespondance"]:
        linked_ids = linked("word_corespondance_words", "corespondance_id", row["id"], "word_id")
        for word_id in linked_ids or row["words"]:
            if group_of.setdefault(word_id, row["id"]) != row["id"]:
                raise ValueError(f"Word {word_id} is in several groups: keep only one, then retry.")

    # Parents first: words reference their group.
    new_rows = {
        User: [
            {**row, "lessons_done": linked("user_lessons_done", "user_id", row["id"], "lesson_id")}
            for row in rows["users"]
        ],
        Lesson: [
            {**row, "words": linked("lesson_words", "lesson_id", row["id"], "word_id")}
            for row in rows["lessons"]
        ],
        WordGroup: [
            {"id": row["id"], "trueLabel": row["label"]}
            for row in rows["word_corespondance"]
            if not removed.intersection(row["words"])
        ],
        Word: [
            {
                "id": row["id"],
                "word": row["string"],
                "video_url": urls[row["video_id"]],
                "group_id": group_of.get(row["id"]),
            }
            for row in rows["words"]
            if row["id"] not in removed
        ],
    }

    for name in OLD_TABLES:
        old.tables[name].drop(conn)
    Base.metadata.create_all(conn)
    for model, values in new_rows.items():
        if values:
            conn.execute(model.__table__.insert(), values)
        print(f"{model.__tablename__}: {len(values)} rows")


if __name__ == "__main__":
    if not inspect(engine).has_table("videos"):
        print("Nothing to do: the database already uses the new schema.")
    else:
        if engine.dialect.name == "sqlite":
            backup = f"{engine.url.database}.before-migration.db"
            shutil.copy2(engine.url.database, backup)
            print(f"Backup: {backup}")
        with engine.begin() as connection:
            migrate(connection)
