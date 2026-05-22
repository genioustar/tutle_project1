"""네이버 쇼핑 크롤러 — Wave 1 구현체.

사용자가 키워드를 입력하면 shopping.naver.com에서 검색 후
무한스크롤로 상품 목록을 수집해 JSON으로 저장한다.
"""
from __future__ import annotations

import asyncio
import html as html_mod
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright
from pydantic import ValidationError

from src.config import SHOPPING_LIST_SCROLL_COUNT
from src.crawlers._base import BaseCrawler
from src.models.shopping import ShoppingItem
from src.storage.file_writer import write_json
from src.utils.human import click_delay, move_delay, scroll_delay
from src.utils import setup_logging

logger = logging.getLogger(__name__)

# 셀렉터 상수 — Wave 0 체크포인트(02-01-SUMMARY.md)에서 확정된 값 (D-02, D-04, D-09, D-12)
SEARCH_INPUT_SELECTOR: str = 'div[class*="gnbSearch"] input'
CARD_SELECTOR: str = 'li[class*="composite_card_container"]'
LINK_SELECTOR: str = 'a[class*="basicProductCard_link"]'
NAME_SELECTOR: str = "strong"
PRICE_SELECTOR: str = '[class*="priceTag_price__"]'
ORIGINAL_PRICE_SELECTOR: str = '[class*="priceTag_original_price__"]'
DISCOUNT_RATE_SELECTOR: str = '[class*="priceTag_discount_ratio__"]'
REVIEW_SELECTOR: str = '[class*="productCardReview_text"]'
MALL_NAME_SELECTOR: str = '[class*="mall_name"]'
AD_INDICATOR_SELECTOR: str = '[class*="productCardMallLink"] button svg'


class NaverShoppingListCrawler(BaseCrawler):
    """네이버 쇼핑 목록 크롤러 — 키워드 검색 후 상품 목록 수집."""

    def __init__(self, keyword: str = "", headless: bool = False) -> None:
        super().__init__(headless=headless)
        self.keyword = keyword

    def get_site_name(self) -> str:
        """사이트 식별자 반환."""
        return "naver_shopping"

    async def _search(self, page) -> None:
        """검색창에 키워드를 입력하고 검색을 실행한다 (D-02).

        goto() 직후 봇 탐지 인증 창이 뜰 수 있으므로
        인증 완료 후 Enter를 누를 때까지 대기한다.
        """
        await page.goto("https://shopping.naver.com/", wait_until="domcontentloaded")
        await asyncio.sleep(click_delay())

        # 봇 탐지 인증 완료 대기 — 사용자가 직접 인증 후 Enter 입력
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            input,
            "브라우저에서 인증을 완료한 후 Enter를 눌러주세요... ",
        )

        await page.fill(SEARCH_INPUT_SELECTOR, self.keyword)
        await asyncio.sleep(click_delay())
        await page.press(SEARCH_INPUT_SELECTOR, "Enter")
        await asyncio.sleep(move_delay())  # 검색 결과 로드 대기 (2~5초)
        logger.info("검색 실행 완료 (keyword=%s)", self.keyword)

    async def _collect_items(self, page) -> list[ShoppingItem]:
        """스크롤하며 점진적으로 카드를 추출·누적한다 (가상화 대응).

        페이지는 윈도잉 가상화로 DOM에 ~100개 슬라이딩 윈도우만 유지하고
        스크롤 시 화면 밖 카드를 언마운트한다. 스크롤 후 일괄 추출하면
        마지막 윈도우만 잡히므로, 매 스크롤마다 추출 후 page_url dedup 누적.
        """
        collected: dict[str, ShoppingItem] = {}
        for i in range(SHOPPING_LIST_SCROLL_COUNT):
            await self._extract_visible(page, collected)
            prev_height: int = await page.evaluate("document.documentElement.scrollHeight")
            await page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            await asyncio.sleep(scroll_delay())
            curr_height: int = await page.evaluate("document.documentElement.scrollHeight")
            if curr_height == prev_height:
                await asyncio.sleep(scroll_delay())
                curr_height = await page.evaluate("document.documentElement.scrollHeight")
            if curr_height == prev_height:
                logger.info("scrollHeight 변화 없음 (%d/%d회) — 조기 종료", i + 1, SHOPPING_LIST_SCROLL_COUNT)
                break
        else:
            logger.info("스크롤 %d회 완료", SHOPPING_LIST_SCROLL_COUNT)
        await self._extract_visible(page, collected)
        items = list(collected.values())
        for uid, item in enumerate(items, start=1):
            item.uid = uid
        logger.info("총 %d개 상품 수집 (가상화 dedup 완료)", len(items))
        return items

    async def _extract_visible(self, page, collected: dict[str, ShoppingItem]) -> None:
        """현재 DOM에 마운트된 상품 카드를 추출해 collected에 누적 (page_url dedup).

        페이지가 윈도잉 가상화를 사용하므로 DOM에는 ~100개 슬라이딩 윈도우만 유지된다.
        스크롤 중 이 메서드를 반복 호출하고 page_url로 dedup해 누락을 방지한다.
        """
        cards = await page.locator(CARD_SELECTOR).all()
        logger.info("현재 윈도우 카드 %d개 탐색 (누적 %d개)", len(cards), len(collected))

        for card in cards:
            if await card.locator(NAME_SELECTOR).count() == 0:
                continue

            try:
                product_name: str = await card.locator(NAME_SELECTOR).first.inner_text()

                link_els = await card.locator(LINK_SELECTOR).all()
                if not link_els:
                    continue
                link_el = link_els[0]
                dtl_raw = await link_el.get_attribute("data-shp-contents-dtl") or "[]"
                dtl: list[dict[str, str]] = json.loads(html_mod.unescape(dtl_raw))
                page_url: str = next(
                    (entry["value"] for entry in dtl if entry["key"] == "click_url"),
                    await link_el.get_attribute("href") or "",
                )
                if not page_url:
                    continue
                if page_url in collected:
                    continue  # 이미 수집한 상품 → dedup

                price_els = await card.locator(PRICE_SELECTOR).all()
                if not price_els:
                    logger.warning("가격 요소 없음 (name=%s) — 스킵", product_name[:15])
                    continue
                price: str = await price_els[0].inner_text()

                orig_els = await card.locator(ORIGINAL_PRICE_SELECTOR).all()
                original_price: str | None = (await orig_els[0].inner_text()) if orig_els else None

                discount_rate: int | None = None
                rate_els = await card.locator(DISCOUNT_RATE_SELECTOR).all()
                if rate_els:
                    m = re.search(r"\d+", await rate_els[0].inner_text())
                    discount_rate = int(m.group()) if m else None

                review_str: str = "0"
                for el in await card.locator(REVIEW_SELECTOR).all():
                    text = (await el.inner_text()).strip()
                    if "리뷰" in text:
                        review_str = text
                        break

                mall_name: str = ""
                if await card.locator(MALL_NAME_SELECTOR).count() > 0:
                    mall_name = await card.locator(MALL_NAME_SELECTOR).first.inner_text()

                is_ad: bool = await card.locator(AD_INDICATOR_SELECTOR).count() > 0

                item = ShoppingItem(
                    uid=0,  # _collect_items에서 재부여
                    product_name=product_name,
                    page_url=page_url,
                    review_count=review_str,
                    price=price,
                    original_price=original_price,
                    discount_rate=discount_rate,
                    mall_name=mall_name,
                    is_ad=is_ad,
                )
                collected[page_url] = item
                logger.info("수집: %s", product_name)

            except ValidationError as exc:
                logger.warning("ValidationError (name=%s): %s", product_name[:15] if 'product_name' in locals() else '?', exc)
                continue
            except ValueError as exc:
                logger.warning("파싱 오류 (name=%s): %s", product_name[:15] if 'product_name' in locals() else '?', exc)
                continue

    async def crawl(self) -> list[dict[str, Any]]:
        """쇼핑 상품 크롤링 — 검색, 점진 수집, JSON 저장."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless, chromium_sandbox=True)
            try:
                context = await self._create_context(browser)
                page = await context.new_page()
                await self._search(page)
                items = await self._collect_items(page)
            finally:
                await browser.close()

        date_str: str = datetime.now().strftime("%Y%m%d")
        output_path: Path = (
            Path("output") / "naver_shopping" / f"list_{self.keyword}_{date_str}.json"
        )
        write_json([item.model_dump() for item in items], output_path)
        logger.info("저장 완료: %s (%d건)", output_path, len(items))

        return [item.model_dump() for item in items]


if __name__ == "__main__":
    setup_logging()
    # 직접 실행 시 input() 프롬프트로 키워드 입력
    _keyword = input("검색 키워드를 입력하세요: ")
    _crawler = NaverShoppingListCrawler(keyword=_keyword)
    asyncio.run(_crawler.crawl())
