from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.crawlers._base import BaseCrawler
from src.config import NAVER_LOCALE, NAVER_TIMEZONE, USER_AGENT


# 테스트용 구체 서브클래스 (BaseCrawler가 ABC라 직접 인스턴스화 불가)
class _ConcreteCrawler(BaseCrawler):
    async def crawl(self) -> list[dict[str, Any]]:
        return []

    def get_site_name(self) -> str:
        return "test"


def test_headless_default_is_false():
    """headless 기본값이 False여야 한다 (D-14 per CONTEXT.md)."""
    crawler = _ConcreteCrawler()
    assert crawler.headless is False


def test_headless_can_be_overridden():
    """headless 파라미터를 True로 명시하면 True여야 한다."""
    crawler = _ConcreteCrawler(headless=True)
    assert crawler.headless is True


async def test_create_context_calls_new_context_with_correct_args():
    """_create_context()가 locale, timezone_id, user_agent 인자로 new_context를 호출한다."""
    crawler = _ConcreteCrawler()

    # mock browser
    mock_context = AsyncMock()
    mock_context.add_init_script = AsyncMock()
    mock_browser = MagicMock()
    mock_browser.new_context = AsyncMock(return_value=mock_context)

    result = await crawler._create_context(mock_browser)

    mock_browser.new_context.assert_called_once_with(
        locale=NAVER_LOCALE,
        timezone_id=NAVER_TIMEZONE,
        user_agent=USER_AGENT,
    )
    assert result is mock_context


async def test_create_context_adds_webdriver_init_script():
    """_create_context()가 navigator.webdriver 패치 스크립트를 등록한다."""
    crawler = _ConcreteCrawler()

    mock_context = AsyncMock()
    mock_context.add_init_script = AsyncMock()
    mock_browser = MagicMock()
    mock_browser.new_context = AsyncMock(return_value=mock_context)

    await crawler._create_context(mock_browser)

    mock_context.add_init_script.assert_called_once_with(
        "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
    )


def test_retry_limit_not_in_module():
    """RETRY_LIMIT가 _base.py 모듈에 존재하지 않아야 한다 (하네스 원칙)."""
    import src.crawlers._base as base_module
    assert not hasattr(base_module, "RETRY_LIMIT"), "RETRY_LIMIT가 제거되지 않았습니다"


def test_default_timeout_ms_not_in_module():
    """DEFAULT_TIMEOUT_MS가 _base.py 모듈에 존재하지 않아야 한다 (하네스 원칙)."""
    import src.crawlers._base as base_module
    assert not hasattr(base_module, "DEFAULT_TIMEOUT_MS"), "DEFAULT_TIMEOUT_MS가 제거되지 않았습니다"
