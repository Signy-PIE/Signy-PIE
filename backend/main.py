from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from configs.database import Base, SessionLocal, engine
from configs.settings import CORS_ORIGINS
from routes import ai, auth, health, lessons, users, videos, word_corespondance, words
from services.auth import ensure_auth_compatibility
from services.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        ensure_auth_compatibility(db)
    finally:
        db.close()
    yield


app = FastAPI(title="Signy PIE API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(lessons.router)
app.include_router(words.router)
app.include_router(videos.router)
app.include_router(word_corespondance.router)
app.include_router(ai.router)

# Must stay after the routers, otherwise it would catch /videos/{video_id}.
app.mount(
    "/videos",
    StaticFiles(directory=str(Path(__file__).resolve().parent / "videos")),
    name="videos",
)
