from __future__ import annotations

from src.config import (
    MAX_DELAY_SEC,
    MIN_DELAY_SEC,
    NAVER_LOCALE,
    NAVER_TIMEZONE,
    REVIEW_TARGET_COUNT,
    SHOPPING_LIST_SCROLL_COUNT,
    SHOPPING_REVIEW_SCROLL_COUNT,
    USER_AGENT,
)


def test_scroll_count():
    assert SHOPPING_LIST_SCROLL_COUNT == 2


def test_review_target_count():
    assert REVIEW_TARGET_COUNT == 1000


def test_min_delay_sec():
    assert isinstance(MIN_DELAY_SEC, float)
    assert MIN_DELAY_SEC == 0.3


def test_max_delay_sec():
    assert isinstance(MAX_DELAY_SEC, float)
    assert MAX_DELAY_SEC == 5.0


def test_user_agent_contains_chrome():
    assert "Chrome" in USER_AGENT


def test_naver_locale():
    assert NAVER_LOCALE == "ko-KR"


def test_naver_timezone():
    assert NAVER_TIMEZONE == "Asia/Seoul"


def test_review_scroll_count():
    assert SHOPPING_REVIEW_SCROLL_COUNT == 60
