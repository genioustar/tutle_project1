"""HTML 콘텐츠 깨짐 감지 유틸리티."""
from __future__ import annotations

import re

HANGUL_PATTERN = re.compile(r"[가-힣]")
MIN_CONTENT_LENGTH: int = 200
MIN_HANGUL_COUNT: int = 10
REPLACEMENT_CHAR: str = "�"  # U+FFFD 유니코드 대체 문자


def is_content_broken(html: str | None) -> bool:
    """콘텐츠가 깨진 것으로 판단되면 True 반환.

    깨짐 기준:
    - html이 None
    - 콘텐츠 길이 < 200자
    - U+FFFD(대체 문자) 존재
    - 완성형 한글([가-힣]) < 10자
    """
    if html is None:
        return True
    if len(html) < MIN_CONTENT_LENGTH:
        return True
    if REPLACEMENT_CHAR in html:
        return True
    if len(HANGUL_PATTERN.findall(html)) < MIN_HANGUL_COUNT:
        return True
    return False
