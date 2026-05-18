"""네이버 블로그 포스트 데이터 스키마."""
from __future__ import annotations

from pydantic import BaseModel


class BlogPost(BaseModel):
    """네이버 블로그 크롤링 결과 단일 포스트."""

    uid: int
    author: str
    is_ad: bool
    title: str
    url: str
