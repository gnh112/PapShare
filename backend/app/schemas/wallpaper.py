# app/schemas/wallpaper.py
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, List


class AuthorInfo(BaseModel):
    id: int
    username: str
    name: str | None = None
    avatar: str | None = None
    model_config = ConfigDict(from_attributes=True)


class WallpaperResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    url: str
    thumb_url: str
    status: str
    like_count: int
    favorite_count: int
    download_count: int
    view_count: int

    liked: bool = False
    favorited: bool = False

    tags: List[str] = []
    author: Optional[AuthorInfo]

    model_config = ConfigDict(from_attributes=True)

    @field_validator("tags", mode="before")
    @classmethod
    def convert_tags(cls, v):
        if not v:
            return []
        return [t.name if hasattr(t, "name") else t for t in v]


class CommentResponse(BaseModel):
    id: int
    content: str
    create_time: datetime | None = None
    user_id: int
    user: Optional[AuthorInfo] = None
    parent_id: Optional[int] = None
    is_pinned: bool = False
    replies: list["CommentResponse"] = []  # ★ 嵌套返回子回复

    model_config = ConfigDict(from_attributes=True)


class CommentCreate(BaseModel):
    content: str
    parent_id: Optional[int] = None  # ★ 接收前端传来的父评论ID
