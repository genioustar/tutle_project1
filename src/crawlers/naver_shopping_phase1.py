"""네이버 쇼핑 크롤러 — Phase 2 쉘.

Phase 1에서 인프라 연결 확인용으로 작성.
실제 스크롤·상품 추출 로직은 Phase 2에서 구현.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from playwright.async_api import async_playwright

from src.crawlers._base import BaseCrawler

logger = logging.getLogger(__name__)


class NaverShoppingPhase1Crawler(BaseCrawler):
    """네이버 쇼핑 크롤러. Phase 2에서 실제 수집 로직 구현 예정."""

    def __init__(self, keyword: str = "", headless: bool = False) -> None:
        super().__init__(headless=headless)
        self.keyword = keyword

    def get_site_name(self) -> str:
        """사이트 식별자 반환."""
        return "naver_shopping"

    async def crawl(self) -> list[dict[str, Any]]:
        """쇼핑 상품 크롤링. Phase 2에서 실제 로직 구현.

        현재 Phase 1에서는 브라우저를 열고 shopping.naver.com에 접근하는
        인프라 연결만 확인한다.
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            try:
                context = await self._create_context(browser)
                page = await context.new_page()
                await page.goto("https://shopping.naver.com/")
                logger.info("shopping.naver.com 접근 성공 (keyword=%s)", self.keyword)
                # Phase 2에서 구현: 검색어 입력, 스크롤, 상품 카드 추출
            finally:
                await browser.close()
        return []


if __name__ == "__main__":
    # 직접 실행 시 input() 프롬프트로 키워드 입력 (D-12 per CONTEXT.md)
    _keyword = input("검색 키워드를 입력하세요: ")
    _crawler = NaverShoppingPhase1Crawler(keyword=_keyword)
    asyncio.run(_crawler.crawl())
