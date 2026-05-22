"""네이버 쇼핑 상세 크롤러 — 목록 JSON 순회 + 상세 HTML + 리뷰 수집 + 이어하기.

실행 방법: python src/crawlers/naver_shopping_detail.py
"""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright

from src.config import REVIEW_CAPTURE_TIMEOUT_SEC, REVIEW_DEDUP_KEY_MAX_LEN, REVIEW_TARGET_COUNT, SHOPPING_REVIEW_SCROLL_COUNT
from src.crawlers._base import BaseCrawler
from src.storage.file_writer import write_html, write_json, write_md
from src.utils.content_validator import is_content_broken
from src.utils.human import move_delay, scroll_delay
from src.utils import setup_logging

logger = logging.getLogger(__name__)

# ── 셀렉터 상수 — 04-01-SUMMARY.md Wave 0 체크포인트에서 확정된 값 ──
DETAIL_EXPAND_SELECTOR: str = 'button[data-shp-area="detailitm.more"]'
REVIEW_BTN_SELECTOR: str = 'button[data-shp-area="sprvrpre.more"]'

# ── 네이버 리뷰 API 계약 (Playwright MCP 라이브 검증 확정, 2026-05-22) ──
REVIEW_API_PATH: str = "/contents/reviews/query-pages"
REVIEW_ARRAY_KEY: str = "contents"
REVIEW_CONTENT_FIELD: str = "reviewContent"
REVIEW_ID_FIELD: str = "id"
REVIEW_EXTRA_FIELDS: tuple[str, ...] = ("reviewScore", "reviewType", "createDate", "productOptionContent", "helpCount")
# 리뷰 카드 → 조상 방향 overflow:auto/scroll 컨테이너 탐색 후 스크롤 — window 스크롤은 별도 컨테이너에 무효
REVIEW_SCROLL_JS: str = """
() => {
    const card = document.querySelector('[data-shp-area="sprvarevlist_l.review"]');
    if (card) {
        let el = card.parentElement;
        while (el && el !== document.documentElement) {
            const oy = window.getComputedStyle(el).overflowY;
            if ((oy === 'auto' || oy === 'scroll') && el.scrollHeight > el.clientHeight) {
                el.scrollTo(0, el.scrollHeight);
                return el.scrollHeight;
            }
            el = el.parentElement;
        }
    }
    window.scrollTo(0, document.documentElement.scrollHeight);
    return document.documentElement.scrollHeight;
}
"""
REVIEW_HEIGHT_JS: str = """
() => {
    const card = document.querySelector('[data-shp-area="sprvarevlist_l.review"]');
    if (card) {
        let el = card.parentElement;
        while (el && el !== document.documentElement) {
            const oy = window.getComputedStyle(el).overflowY;
            if ((oy === 'auto' || oy === 'scroll') && el.scrollHeight > el.clientHeight) {
                return el.scrollHeight;
            }
            el = el.parentElement;
        }
    }
    return document.documentElement.scrollHeight;
}
"""

# ── 봇 탐지 감지 키워드 ──
BOT_DETECTION_URL_KEYWORDS: tuple[str, ...] = ("nid.naver.com", "login.naver.com")
BOT_DETECTION_TITLE_KEYWORDS: tuple[str, ...] = ("보안", "captcha", "인증", "로그인")

# ── 출력 경로 상수 ──
DETAIL_BASE: Path = Path("output") / "naver_shopping" / "detail"
DETAILS_DIR: Path = DETAIL_BASE / "details"
REVIEWS_DIR: Path = DETAIL_BASE / "reviews"
INDEX_PATH: Path = DETAIL_BASE / "index.json"


def _load_list_items(json_path: str | Path) -> list[dict]:
    """목록 JSON 파일 로드 → list[dict]."""
    with Path(json_path).open(encoding="utf-8") as f:
        return json.load(f)


def _load_processed_uids(index_path: Path) -> set[int]:
    """이미 처리된 uid 집합 로드. 파일 없으면 빈 set."""
    if not index_path.exists():
        return set()
    with index_path.open(encoding="utf-8") as f:
        records: list[dict] = json.load(f)
    return {r["uid"] for r in records}


def _record_processed(uid: int, saved_path: str, index_path: Path) -> None:
    """처리 완료 uid를 index.json에 즉시 append.

    주의: HTML/리뷰 저장 성공 후에만 호출할 것.
    """
    records: list[dict] = []
    if index_path.exists():
        with index_path.open(encoding="utf-8") as f:
            records = json.load(f)
    records.append({"uid": uid, "saved_path": saved_path})
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with index_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


class NaverShoppingDetailCrawler(BaseCrawler):
    """네이버 쇼핑 상세 크롤러 — 상세 HTML + 리뷰 수집."""

    def __init__(self, list_json_path: str | Path, headless: bool = False) -> None:
        super().__init__(headless=headless)
        self.list_json_path = Path(list_json_path)

    def get_site_name(self) -> str:
        """사이트 식별자 반환."""
        return "naver_shopping_detail"

    async def _wait_for_human_if_bot_detected(self, page) -> None:
        """봇 탐지 / 로그인 요구 페이지 감지 시 사람이 해결할 때까지 대기.

        감지 기준:
        - URL에 nid.naver.com, login.naver.com 포함
        - 페이지 타이틀에 보안, captcha, 인증, 로그인 포함
        """
        current_url = page.url
        if any(kw in current_url for kw in BOT_DETECTION_URL_KEYWORDS):
            logger.warning("봇 탐지 리다이렉트 감지 (url=%s)", current_url)
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                None,
                input,
                "로그인/인증이 필요합니다. 브라우저에서 완료 후 Enter를 눌러주세요... ",
            )
            return

        title = await page.title()
        if any(kw in title.lower() for kw in BOT_DETECTION_TITLE_KEYWORDS):
            logger.warning("봇 탐지 페이지 감지 (title=%s)", title)
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                None,
                input,
                f"보안 확인이 필요합니다 ('{title}'). 브라우저에서 완료 후 Enter를 눌러주세요... ",
            )

    async def _navigate_to_product(self, page, url: str, uid: int) -> None:
        """상품 상세 페이지로 이동. 봇 탐지 시 사람 입력 대기."""
        await page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(move_delay())
        await self._wait_for_human_if_bot_detected(page)
        logger.info("상품 페이지 이동 완료 (uid=%d)", uid)

    async def _expand_detail(self, page, uid: int) -> None:
        """'상세정보 펼쳐보기' 버튼 클릭. 버튼 없으면 스킵 (SHOP2-02)."""
        btns = await page.locator(DETAIL_EXPAND_SELECTOR).all()
        if btns:
            await btns[0].click()
            await asyncio.sleep(scroll_delay())
            logger.info("상세정보 펼쳐보기 클릭 완료 (uid=%d)", uid)
        else:
            logger.info("상세정보 펼쳐보기 버튼 없음 — 스킵 (uid=%d)", uid)

    async def _save_detail_html(self, page, uid: int) -> str:
        """HTML 추출 + 저장. 깨짐 감지 시 MD 폴백. 저장된 경로 반환 (SHOP2-03, SHOP2-04)."""
        html: str = await page.evaluate("() => document.documentElement.outerHTML")
        if is_content_broken(html):
            text_content: str = await page.evaluate("() => document.body.innerText")
            img_urls: list[str] = await page.evaluate(
                "() => Array.from(document.images).map(img => img.src)"
            )
            md_content = f"# 상품 상세정보 (uid={uid})\n\n"
            md_content += text_content + "\n\n## 이미지\n"
            md_content += "\n".join(f"- {url}" for url in img_urls)
            save_path = DETAILS_DIR / f"{uid}.md"
            write_md(md_content, save_path)
            logger.warning("HTML 깨짐 감지 — MD 폴백 저장 (uid=%d)", uid)
        else:
            save_path = DETAILS_DIR / f"{uid}.html"
            write_html(html, save_path)
            logger.info("상세 HTML 저장 완료 (uid=%d)", uid)
        return str(save_path)

    async def _collect_reviews(self, page, uid: int) -> list[dict]:
        """리뷰 전체보기 클릭 → query-pages 응답 지속 캡처 + window 무한스크롤 트리거(SHOPPING_REVIEW_SCROLL_COUNT회)로 reviewContent 누적.

        리뷰 버튼 없으면 빈 리스트 반환.
        """
        review_btns = await page.locator(REVIEW_BTN_SELECTOR).all()
        if not review_btns:
            logger.info("리뷰 전체보기 버튼 없음 — 스킵 (uid=%d)", uid)
            return []

        seen: set[str] = set()
        reviews: list[dict] = []
        capture_done = asyncio.Event()

        def _extract_batch(data: dict) -> None:
            for item in data.get(REVIEW_ARRAY_KEY, []):
                if not isinstance(item, dict):
                    continue
                dedup_key = str(item.get(REVIEW_ID_FIELD, ""))[:REVIEW_DEDUP_KEY_MAX_LEN]
                if not dedup_key or dedup_key in seen:
                    continue
                seen.add(dedup_key)
                record: dict = {"text": str(item.get(REVIEW_CONTENT_FIELD, "")).strip()}
                for extra in REVIEW_EXTRA_FIELDS:
                    if extra in item:
                        record[extra] = item[extra]
                reviews.append(record)

        async def _on_review_response(response) -> None:
            try:
                if REVIEW_API_PATH not in response.url:
                    return
                content_type = response.headers.get("content-type", "")
                if "json" not in content_type:
                    return
                body_bytes = await response.body()
                data = json.loads(body_bytes)
                if not isinstance(data, dict):
                    return
                _extract_batch(data)
                if not capture_done.is_set():
                    logger.info("리뷰 API 첫 응답 캡처 (uid=%d)", uid)
                    capture_done.set()
            except Exception as exc:
                logger.debug("응답 파싱 시도 중 오류 (무시): %s", exc)

        page.on("response", _on_review_response)
        try:
            await review_btns[0].click()
            await asyncio.sleep(move_delay())
            try:
                await asyncio.wait_for(capture_done.wait(), timeout=REVIEW_CAPTURE_TIMEOUT_SEC)
            except asyncio.TimeoutError:
                logger.warning("리뷰 API 캡처 타임아웃 %.1f초 초과 — 스킵 (uid=%d)", REVIEW_CAPTURE_TIMEOUT_SEC, uid)
                return []

            scroll_count = 0
            curr_height: int = await page.evaluate(REVIEW_HEIGHT_JS)
            for i in range(SHOPPING_REVIEW_SCROLL_COUNT):
                if len(reviews) >= REVIEW_TARGET_COUNT:
                    break
                prev_count = len(reviews)
                prev_height = curr_height
                await page.evaluate(REVIEW_SCROLL_JS)
                await asyncio.sleep(scroll_delay())
                curr_height = await page.evaluate(REVIEW_HEIGHT_JS)
                scroll_count += 1
                if len(reviews) == prev_count and curr_height == prev_height:
                    logger.info("리뷰 추가 로드 없음 (%d/%d) — 종료 (uid=%d)", scroll_count, SHOPPING_REVIEW_SCROLL_COUNT, uid)
                    break
        finally:
            page.remove_listener("response", _on_review_response)

        result = reviews[:REVIEW_TARGET_COUNT]
        logger.info("리뷰 %d건 / 스크롤 %d회 수집 완료 (uid=%d)", len(result), scroll_count, uid)
        return result

    async def crawl(self) -> list[dict[str, Any]]:
        """목록 JSON 순회 → 상세 HTML + 리뷰 수집 + 이어하기 기록."""
        items = _load_list_items(self.list_json_path)
        processed_uids = _load_processed_uids(INDEX_PATH)
        logger.info(
            "목록 항목 %d개 로드, 이미 처리된 uid %d개",
            len(items),
            len(processed_uids),
        )

        results: list[dict[str, Any]] = []
        auth_done: bool = False

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless, chromium_sandbox=True)
            try:
                context = await self._create_context(browser)
                page = await context.new_page()

                for item in items:
                    uid: int = item["uid"]
                    page_url: str = item.get("page_url", "")

                    # 이어하기: 이미 처리된 uid 스킵 (SHOP2-07)
                    if uid in processed_uids:
                        logger.info("이미 처리됨 (uid=%d) — 스킵", uid)
                        continue

                    if not page_url:
                        logger.warning("page_url 없음 (uid=%d) — 스킵", uid)
                        continue

                    logger.info("크롤링 중: %s", item.get("product_name", ""))
                    try:
                        await self._navigate_to_product(page, page_url, uid)
                        if not auth_done:
                            loop = asyncio.get_running_loop()
                            await loop.run_in_executor(
                                None,
                                input,
                                "브라우저에서 인증을 완료한 후 Enter를 눌러주세요... ",
                            )
                            auth_done = True
                        await self._expand_detail(page, uid)
                        saved_path = await self._save_detail_html(page, uid)

                        reviews = await self._collect_reviews(page, uid)
                        reviews_path = REVIEWS_DIR / f"{uid}_reviews.json"
                        write_json(reviews, reviews_path)
                        logger.info("리뷰 저장 완료 (uid=%d): %s", uid, reviews_path)

                        # HTML + 리뷰 저장 성공 후에만 기록 (저장 실패 시 이어하기 유지)
                        _record_processed(uid, saved_path, INDEX_PATH)
                        results.append({"uid": uid, "saved_path": saved_path})

                    except Exception as exc:
                        logger.error(
                            "상품 처리 실패 (uid=%d, url=%s): %s",
                            uid,
                            page_url,
                            exc,
                        )
                        continue

            finally:
                await browser.close()

        logger.info("상세 크롤링 완료 — %d건 처리", len(results))
        return results


if __name__ == "__main__":
    setup_logging()
    _path = input("목록 JSON 파일 경로를 입력하세요: ")
    _crawler = NaverShoppingDetailCrawler(list_json_path=_path)
    asyncio.run(_crawler.crawl())
