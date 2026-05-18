"""네이버 쇼핑 상품 데이터 스키마."""
from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, field_validator


class ShoppingItem(BaseModel):
    """네이버 쇼핑 크롤링 결과 단일 상품.

    uid 순번 부여 책임: 이 모델은 uid를 단순 int로 저장한다.
    실제 1부터 시작하는 순번 부여는 Phase 2 크롤러에서
    `for uid, raw in enumerate(raw_items, start=1):` 패턴으로 처리한다 (CMN-04).
    """

    uid: int
    product_name: str
    page_url: str
    review_count: int
    price: int

    @field_validator("price", "review_count", mode="before")
    @classmethod
    def parse_korean_number(cls, value: Any) -> Any:
        """'12,900원' → 12900, '1,234개' → 1234 변환."""
        if isinstance(value, str):
            digits = re.sub(r"[^\d]", "", value)
            if not digits:
                raise ValueError(f"숫자를 추출할 수 없습니다: {value!r}")
            return int(digits)
        return value
