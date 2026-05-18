"""사람처럼 동작하는 딜레이 생성 유틸리티."""
from __future__ import annotations

import random

from src.config import MAX_DELAY_SEC, MIN_DELAY_SEC

# 클릭 딜레이 상한 — MIN_DELAY_SEC(0.3s)~CLICK_DELAY_MAX(0.8s) 범위
CLICK_DELAY_MAX: float = 0.8
# 스크롤 딜레이 하/상한
SCROLL_DELAY_MIN: float = 0.8
SCROLL_DELAY_MAX: float = 2.0
# 항목 이동 딜레이 하한 — 상한은 MAX_DELAY_SEC(5.0s) 사용
MOVE_DELAY_MIN: float = 2.0


def click_delay() -> float:
    """클릭 후 대기 시간 반환 (300~800ms)."""
    return random.uniform(MIN_DELAY_SEC, CLICK_DELAY_MAX)


def scroll_delay() -> float:
    """스크롤 후 대기 시간 반환 (800~2000ms)."""
    return random.uniform(SCROLL_DELAY_MIN, SCROLL_DELAY_MAX)


def move_delay() -> float:
    """항목 간 이동 대기 시간 반환 (2000~5000ms)."""
    return random.uniform(MOVE_DELAY_MIN, MAX_DELAY_SEC)
