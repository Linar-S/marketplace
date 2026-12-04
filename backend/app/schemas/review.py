from datetime import datetime

from pydantic import BaseModel, Field


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ReviewOut(BaseModel):
    id: int
    rating: int
    comment: str | None
    user_name: str
    created_at: datetime


class ReviewsOut(BaseModel):
    items: list[ReviewOut]
    can_review: bool
