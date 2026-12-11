
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from configs.database import get_by_ids, get_db
from models import Lesson, User
from schemas import UserDetail, UserListItem
from services.serializers import serialize_lesson

router = APIRouter()


@router.get("/users", response_model=list[UserListItem])
async def list_users(db: Session = Depends(get_db)) -> list[UserListItem]:
    users = db.query(User).order_by(User.id).all()
    return [
        UserListItem(
            id=u.id,
            nom=u.nom,
            prenom=u.prenom,
            email=u.email,
            premium=u.premium,
            creation_date=u.creation_date,
            lessons_done=[serialize_lesson(l, db) for l in get_by_ids(db, Lesson, u.lessons_done)],
        )
        for u in users
    ]


@router.get("/users/{user_id}", response_model=UserDetail)
async def get_user(user_id: int, db: Session = Depends(get_db)) -> UserDetail:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return UserDetail(
        id=user.id,
        nom=user.nom,
        prenom=user.prenom,
        email=user.email,
        premium=user.premium,
        creation_date=user.creation_date,
        lessons_done=[serialize_lesson(l, db) for l in get_by_ids(db, Lesson, user.lessons_done)],
    )
