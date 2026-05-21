"""사람처럼 동작하는 딜레이 생성 유틸리티."""
from __future__ import annotations

import random

from src.config import MAX_DELAY_SEC, MIN_DELAY_SEC, CLICK_DELAY_MAX, SCROLL_DELAY_MIN, SCROLL_DELAY_MAX, MOVE_DELAY_MIN


def click_delay() -> float:
    """클릭 후 대기 시간 반환 (300~800ms)."""
    return random.uniform(MIN_DELAY_SEC, CLICK_DELAY_MAX)


def scroll_delay() -> float:
    """스크롤 후 대기 시간 반환 (2000~5000ms)."""
    return random.uniform(SCROLL_DELAY_MIN, SCROLL_DELAY_MAX)


def move_delay() -> float:
    """항목 간 이동 대기 시간 반환 (2000~5000ms)."""
    return random.uniform(MOVE_DELAY_MIN, MAX_DELAY_SEC)
