
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from configs.database import get_db
from models import Lesson
from schemas import LessonDetail, LessonListItem
from services.serializers import serialize_lesson, serialize_lesson_detail

router = APIRouter()


@router.get("/lessons", response_model=list[LessonListItem])
async def list_lessons(
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[LessonListItem]:
    lessons = db.query(Lesson).order_by(Lesson.id).all()

    return [serialize_lesson(l, db) for l in lessons]


@router.get("/lessons/{lesson_id}", response_model=LessonDetail)
async def get_lesson(
    lesson_id: int,
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> LessonDetail:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found")

    return serialize_lesson_detail(lesson, db)
