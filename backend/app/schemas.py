from pydantic import BaseModel, Field
from typing import Optional


class EventCreate(BaseModel):
    user_id: str = Field(..., examples=["u1"])
    item_id: str = Field(..., examples=["i3"])
    event_type: str = Field("view", examples=["view", "click", "favorite", "purchase"])
    rating: Optional[float] = Field(None, ge=0, le=5, examples=[4.5])


class Recommendation(BaseModel):
    item_id: str
    title: str
    category: str
    tags: str
    description: str
    score: float
    reason: str
