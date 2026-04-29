from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .recommender import RecommendationEngine
from .schemas import EventCreate, Recommendation


app = FastAPI(
    title="Smart Recommendation Engine MVP",
    description="内容推荐 + 协同过滤 + 热门推荐的智能推荐引擎 MVP",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = RecommendationEngine(data_dir=Path(__file__).parent / "data")


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "Smart Recommendation Engine MVP",
        "docs": "/docs",
    }


@app.get("/items")
def get_items():
    return engine.list_items()


@app.get("/users")
def get_users():
    return {"users": engine.list_users()}


@app.get("/recommend/users/{user_id}", response_model=List[Recommendation])
def recommend_for_user(user_id: str, limit: int = Query(6, ge=1, le=20)):
    return engine.recommend_for_user(user_id=user_id, limit=limit)


@app.get("/recommend/items/{item_id}", response_model=List[Recommendation])
def recommend_similar_items(item_id: str, limit: int = Query(6, ge=1, le=20)):
    try:
        return engine.recommend_similar_items(item_id=item_id, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/events")
def create_event(payload: EventCreate):
    try:
        return engine.add_event(
            user_id=payload.user_id,
            item_id=payload.item_id,
            event_type=payload.event_type,
            rating=payload.rating,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
