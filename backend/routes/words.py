
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from configs.database import get_db
from models import Word
from schemas import WordDetail, WordListItem
from services.serializers import serialize_word

router = APIRouter()


@router.get("/words", response_model=list[WordListItem])
async def list_words(
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[WordListItem]:
    words = db.query(Word).order_by(Word.id).all()

    return [serialize_word(w) for w in words]


@router.get("/words/{word_id}", response_model=WordDetail)
async def get_word(
    word_id: int,
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> WordDetail:
    word = db.query(Word).filter(Word.id == word_id).first()
    if word is None:
        raise HTTPException(status_code=404, detail="Word not found")

    return serialize_word(word)
