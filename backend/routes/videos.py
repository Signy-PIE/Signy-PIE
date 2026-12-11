
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from configs.database import get_db
from models import Word
from schemas import VideoDetail, VideoListItem
from services.serializers import serialize_video

# A video is identified by the id of its word.
router = APIRouter()


@router.get("/videos", response_model=list[VideoListItem])
async def list_videos(
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[VideoListItem]:
    words = db.query(Word).order_by(Word.id).all()

    return [serialize_video(w) for w in words]


@router.get("/video/{video_id}", response_model=VideoDetail)
@router.get("/videos/{video_id:int}", response_model=VideoDetail)
async def get_video(
    video_id: int,
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> VideoDetail:
    word = db.query(Word).filter(Word.id == video_id).first()
    if word is None:
        raise HTTPException(status_code=404, detail="Video not found")

    return serialize_video(word)


@router.get("/videos/{video_id:int}.mp4")
async def get_video_file(video_id: int, db: Session = Depends(get_db)) -> RedirectResponse:
    """Redirect to the file hosted by the external sign dictionary."""
    word = db.query(Word).filter(Word.id == video_id).first()
    if word is None:
        raise HTTPException(status_code=404, detail="Video not found")

    return RedirectResponse(word.video_url)
