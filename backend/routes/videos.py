
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from configs.database import get_db
from models import Video
from schemas import VideoDetail, VideoListItem
from services.serializers import serialize_video

router = APIRouter()


@router.get("/videos", response_model=list[VideoListItem])
async def list_videos(
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[VideoListItem]:
    videos = db.query(Video).order_by(Video.id).all()

    return [serialize_video(v) for v in videos]


@router.get("/video/{video_id}", response_model=VideoDetail)
@router.get("/videos/{video_id:int}", response_model=VideoDetail)
async def get_video(
    video_id: int,
    user_id: int | None = None,
    db: Session = Depends(get_db),
) -> VideoDetail:
    video = db.query(Video).filter(Video.id == video_id).first()
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")

    return serialize_video(video)
