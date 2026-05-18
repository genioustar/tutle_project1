"""사람처럼 동작하는 딜레이 생성 유틸리티."""
from __future__ import annotations

import random


def click_delay() -> float:
    """클릭 후 대기 시간 반환 (300~800ms)."""
    return random.uniform(0.3, 0.8)


def scroll_delay() -> float:
    """스크롤 후 대기 시간 반환 (800~2000ms)."""
    return random.uniform(0.8, 2.0)


def move_delay() -> float:
    """항목 간 이동 대기 시간 반환 (2000~5000ms)."""
    return random.uniform(2.0, 5.0)
