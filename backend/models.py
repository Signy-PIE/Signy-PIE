from datetime import datetime

from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship

from configs.database import Base

# int[] on PostgreSQL; SQLite has no array type, so it stores the list as JSON.
# Assign a new list to change a value: in-place edits (append...) are not saved.
IntList = JSON().with_variant(ARRAY(Integer), "postgresql")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)
    prenom = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)
    lessons_done = Column(IntList, nullable=False, default=list)  # Lesson ids
    creation_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    premium = Column(Boolean, default=False, nullable=False)


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    words = Column(IntList, nullable=False, default=list)  # Word ids


class Word(Base):
    __tablename__ = "words"

    id = Column(Integer, primary_key=True, index=True)
    word = Column(String, nullable=False)
    video_url = Column(String, nullable=False)
    # Set only when the word belongs to a configured shared-sign group.
    group_id = Column(Integer, ForeignKey("word_groups.id"), index=True)


class WordGroup(Base):
    """Words sharing one sign, with the label the AI model gives to that sign."""

    __tablename__ = "word_groups"

    id = Column(Integer, primary_key=True, index=True)
    trueLabel = Column(String, unique=True, nullable=False, index=True)

    words = relationship("Word", order_by="Word.id")
