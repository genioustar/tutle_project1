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

from src.config import SCROLL_COUNT, SCROLL_PIXELS
from src.crawlers._base import BaseCrawler
from src.models.shopping import ShoppingItem
from src.storage.file_writer import write_json
from src.utils.human import click_delay, move_delay, scroll_delay

logger = logging.getLogger(__name__)

# 셀렉터 상수 — Wave 0 체크포인트(02-01-SUMMARY.md)에서 확정된 값 (D-02, D-04, D-09, D-12)
SEARCH_INPUT_SELECTOR: str = 'div[class*="gnbSearch"] input'
CARD_SELECTOR: str = 'li[class*="composite_card_container"]'
LINK_SELECTOR: str = 'a[class*="basicProductCard_link"]'
NAME_SELECTOR: str = "strong"
PRICE_SELECTOR: str = '[class*="productCardPrice"]'
REVIEW_SELECTOR: str = '[class*="productCardReview"] span'
MALL_NAME_SELECTOR: str = '[class*="mall_name"]'
AD_INDICATOR_SELECTOR: str = '[class*="productCardMallLink"] button svg'


def _parse_price_text(text: str) -> tuple[int, int | None, int | None]:
    """가격 영역 inner_text에서 (price, original_price, discount_rate) 파싱.

    배송비 포함 텍스트에서 '배송' 키워드가 포함된 라인을 제거 후 파싱.

    텍스트 형식 예시:
      "할인 전 판매가\\n27,900원\\n21%\\n할인\\n21,900"   → (21900, 27900, 21)
      "21,900"                                            → (21900, None, None)
      "79,900원\\n2,500원 배송"                           → (79900, None, None)
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    numbers: list[int] = []
    discount_rate: int | None = None

    for line in lines:
        # '배송' 키워드가 포함된 라인은 배송비로 간주 — 가격 파싱에서 제외
        if "배송" in line:
            continue
        if "%" in line:
            m = re.search(r"(\d+)", line)
            if m:
                discount_rate = int(m.group(1))
        else:
            digits = re.sub(r"[^\d]", "", line)
            if digits:
                numbers.append(int(digits))

    if len(numbers) >= 2:
        # 첫 번째 = 정상가(원 suffix 있는 숫자), 마지막 = 할인가
        return numbers[-1], numbers[0], discount_rate
    elif len(numbers) == 1:
        return numbers[0], None, None

    raise ValueError(f"가격 파싱 실패: {text!r}")


class NaverShoppingPhase1Crawler(BaseCrawler):
    """네이버 쇼핑 1차 크롤러 — 키워드 검색 후 상품 목록 수집."""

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
        loop = asyncio.get_event_loop()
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

    async def _scroll_to_bottom(self, page) -> None:
        """SCROLL_COUNT회 스크롤하며 무한스크롤을 트리거한다.

        scrollHeight 비교로 더 이상 콘텐츠가 없으면 조기 종료한다 (D-12).
        """
        for i in range(SCROLL_COUNT):
            prev_height: int = await page.evaluate(
                "document.documentElement.scrollHeight"
            )
            await page.mouse.wheel(0, SCROLL_PIXELS)
            await asyncio.sleep(scroll_delay())
            curr_height: int = await page.evaluate(
                "document.documentElement.scrollHeight"
            )
            if curr_height == prev_height:
                logger.info(
                    "scrollHeight 변화 없음 (%d/%d회) — 무한스크롤 조기 종료",
                    i + 1,
                    SCROLL_COUNT,
                )
                break
        else:
            logger.info("스크롤 %d회 완료", SCROLL_COUNT)

    async def _extract_items(self, page) -> list[ShoppingItem]:
        """전체 스크롤 완료 후 상품 카드를 일괄 추출한다 (D-04, D-09)."""
        cards = await page.locator(CARD_SELECTOR).all()
        logger.info("상품 카드 %d개 발견", len(cards))

        items: list[ShoppingItem] = []

        uid = 0
        for card in cards:
            # strong 없는 카드(광고 배너 등)는 상품 카드가 아니므로 스킵
            if await card.locator(NAME_SELECTOR).count() == 0:
                continue
            uid += 1

            try:
                product_name: str = await card.locator(NAME_SELECTOR).first.inner_text()

                # URL — li 내부 LINK_SELECTOR에서 data-shp-contents-dtl JSON의 click_url 추출 (D-04)
                # .first는 요소가 없어도 Locator를 반환해 get_attribute에서 타임아웃이 발생하므로
                # .all()로 존재 여부를 먼저 확인한다
                link_els = await card.locator(LINK_SELECTOR).all()
                if not link_els:
                    logger.warning("링크 요소 없음 (uid=%d) — 스킵", uid)
                    continue
                link_el = link_els[0]
                dtl_raw = await link_el.get_attribute("data-shp-contents-dtl") or "[]"
                dtl: list[dict[str, str]] = json.loads(html_mod.unescape(dtl_raw))
                page_url: str = next(
                    (entry["value"] for entry in dtl if entry["key"] == "click_url"),
                    await link_el.get_attribute("href") or "",
                )
                if not page_url:
                    logger.warning("상품 URL 없음 (uid=%d) — 스킵", uid)
                    continue

                # 가격 파싱 — 할인가 / 정상가 / 할인율 모두 추출
                price_text: str = await card.locator(PRICE_SELECTOR).first.inner_text()
                price, original_price, discount_rate = _parse_price_text(price_text)

                # 리뷰수 — 리뷰 영역 span 전체 순회 후 숫자가 있는 첫 span 선택
                # span:nth-child(2) 고정 인덱스는 "별점" 레이블을 반환할 수 있으므로 동적 탐색
                review_str: str = "0"
                for span in await card.locator(REVIEW_SELECTOR).all():
                    text = (await span.inner_text()).strip()
                    if re.search(r"\d", text):
                        review_str = text
                        break

                # 업체명
                mall_name: str = ""
                if await card.locator(MALL_NAME_SELECTOR).count() > 0:
                    mall_name = await card.locator(MALL_NAME_SELECTOR).first.inner_text()

                # 광고 여부 — SVG 아이콘 count() > 0 이면 광고 카드
                is_ad: bool = await card.locator(AD_INDICATOR_SELECTOR).count() > 0

                items.append(
                    ShoppingItem(
                        uid=uid,
                        product_name=product_name,
                        page_url=page_url,
                        review_count=review_str,
                        price=price,
                        original_price=original_price,
                        discount_rate=discount_rate,
                        mall_name=mall_name,
                        is_ad=is_ad,
                    )
                )
            except ValidationError as exc:
                logger.warning("ValidationError (uid=%d): %s", uid, exc)
                continue
            except ValueError as exc:
                logger.warning("파싱 오류 (uid=%d): %s", uid, exc)
                continue

        return items

    async def crawl(self) -> list[dict[str, Any]]:
        """쇼핑 상품 크롤링 — 검색, 스크롤, 추출, JSON 저장."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            try:
                context = await self._create_context(browser)
                page = await context.new_page()
                await self._search(page)
                await self._scroll_to_bottom(page)
                items = await self._extract_items(page)
            finally:
                await browser.close()

        date_str: str = datetime.now().strftime("%Y%m%d")
        output_path: Path = (
            Path("output") / "naver_shopping" / f"phase1_{self.keyword}_{date_str}.json"
        )
        write_json([item.model_dump() for item in items], output_path)
        logger.info("저장 완료: %s (%d건)", output_path, len(items))

        return [item.model_dump() for item in items]


if __name__ == "__main__":
    # 직접 실행 시 input() 프롬프트로 키워드 입력
    _keyword = input("검색 키워드를 입력하세요: ")
    _crawler = NaverShoppingPhase1Crawler(keyword=_keyword)
    asyncio.run(_crawler.crawl())
