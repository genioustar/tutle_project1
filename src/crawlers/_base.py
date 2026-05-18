from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from playwright.async_api import Browser, BrowserContext

from src.config import NAVER_LOCALE, NAVER_TIMEZONE, USER_AGENT

logger = logging.getLogger(__name__)

# 주의: RETRY_LIMIT, DEFAULT_TIMEOUT_MS 제거됨 — 호출처 0회 확인 (grep 검증, CLAUDE.md 하네스 원칙 2)


class BaseCrawler(ABC):
    """사이트별 크롤러의 공통 베이스. Playwright BrowserContext 관리를 제공."""

    def __init__(self, headless: bool = False) -> None:
        # headless 기본값 False — 네이버 봇 탐지 회피 (D-14 per CONTEXT.md)
        self.headless = headless

    async def _create_context(self, browser: Browser) -> BrowserContext:
        """locale, timezone, UA, webdriver 패치가 적용된 BrowserContext 생성.

        모든 하위 크롤러에서 공유하는 Playwright 컨텍스트 팩토리 메서드.
        - locale="ko-KR", timezone_id="Asia/Seoul": 한국어 환경 시뮬레이션
        - user_agent: 한국어 Chrome UA
        - add_init_script: navigator.webdriver → undefined (D-04b per CONTEXT.md)
          반환값이 false가 아닌 undefined인 것이 중요 — false는 일부 봇 탐지기가 역으로 의심
        """
        context = await browser.new_context(
            locale=NAVER_LOCALE,
            timezone_id=NAVER_TIMEZONE,
            user_agent=USER_AGENT,
        )
        await context.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
        )
        return context

    @abstractmethod
    async def crawl(self) -> list[dict[str, Any]]:
        """크롤링 수행 후 원시 데이터 리스트를 반환."""
        ...

    @abstractmethod
    def get_site_name(self) -> str:
        """사이트 식별자 반환 (output 파일명 등에 사용)."""
        ...
