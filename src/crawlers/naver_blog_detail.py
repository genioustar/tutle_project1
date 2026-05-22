"""네이버 블로그 상세 크롤러 — 목록 JSON 순회 + 본문 HTML/MD 저장 + 이어하기.

실행 방법: python src/crawlers/naver_blog_detail.py
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright

from src.config import BLOG_DETAIL_SCROLL_COUNT, SCROLL_PIXELS
from src.crawlers._base import BaseCrawler
from src.storage.file_writer import write_html, write_md
from src.utils.content_validator import is_content_broken
from src.utils.human import move_delay, scroll_delay

logger = logging.getLogger(__name__)

# ── 셀렉터 상수 — 05-01-SUMMARY.md Wave 0 체크포인트에서 확정된 값 ──
MAIN_FRAME_SELECTOR: str = "iframe#mainFrame"

# ── 봇 탐지 감지 키워드 (쇼핑 상세 크롤러와 동일) ──
BOT_DETECTION_URL_KEYWORDS: tuple[str, ...] = ("nid.naver.com", "login.naver.com")
BOT_DETECTION_TITLE_KEYWORDS: tuple[str, ...] = ("보안", "captcha", "인증", "로그인")

# ── 출력 경로 상수 ──
DETAIL_DIR: Path = Path("output") / "naver_blog" / "detail"
INDEX_PATH: Path = DETAIL_DIR / "index.json"

# ── 블로그 기본 도메인 — 상대 URL 절대화에 사용 ──
NAVER_BLOG_BASE_URL: str = "https://blog.naver.com"


def _load_list_items(json_path: str | Path) -> list[dict]:
    """블로그 목록 JSON 로드 → list[dict]. 각 dict: uid, author, is_ad, title, url."""
    with Path(json_path).open(encoding="utf-8") as f:
        return json.load(f)


def _load_processed_uids(index_path: Path) -> set[int]:
    """이미 처리된 uid 집합 로드. 파일 없으면 빈 set."""
    if not index_path.exists():
        return set()
    with index_path.open(encoding="utf-8") as f:
        records: list[dict] = json.load(f)
    return {r["uid"] for r in records}


def _record_processed(
    uid: int,
    source_url: str,
    saved_path: str,
    fmt: str,
    index_path: Path,
) -> None:
    """처리 완료 uid를 index.json에 즉시 append.

    주의: HTML/MD 저장 성공 후에만 호출할 것.
    # 스키마: {uid, source_url, saved_path, format, crawled_at} — 쇼핑 상세와 다름(3인자→5인자)
    """
    records: list[dict] = []
    if index_path.exists():
        with index_path.open(encoding="utf-8") as f:
            records = json.load(f)
    records.append(
        {
            "uid": uid,
            "source_url": source_url,
            "saved_path": saved_path,
            "format": fmt,
            "crawled_at": datetime.now(tz=timezone.utc).isoformat(),
        }
    )
    index_path.parent.mkdir(parents=True, exist_ok=True)
    # 원자적 쓰기: 임시 파일에 쓴 후 교체 — json.dump 중 예외가 발생해도 기존 데이터 보존
    tmp_path = index_path.with_suffix(".tmp")
    try:
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        tmp_path.replace(index_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


class NaverBlogDetailCrawler(BaseCrawler):
    """네이버 블로그 상세 크롤러 — 본문 HTML + 이어하기 기록."""

    def __init__(self, list_json_path: str | Path, headless: bool = False) -> None:
        super().__init__(headless=headless)
        self.list_json_path = Path(list_json_path)

    def get_site_name(self) -> str:
        """사이트 식별자 반환."""
        return "naver_blog_detail"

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

    async def _detect_and_navigate_blog(self, page, uid: int) -> None:
        """구형(iframe#mainFrame) vs 신형(SPA) 블로그 분기 처리.

        Wave 0 결과 (05-01-SUMMARY.md):
        - iframe src는 상대 URL 형식(/PostView.naver?...) → "https://blog.naver.com" 기준 절대화
        - domcontentloaded만으로 iframe 탐지 충분 (추가 대기 불필요, 단 navigate 후 안정화 sleep 유지)
        """
        iframe_count = await page.locator(MAIN_FRAME_SELECTOR).count()
        if iframe_count > 0:
            # 구형 블로그 — iframe src URL로 navigate
            iframe_src = await page.locator(MAIN_FRAME_SELECTOR).get_attribute("src")
            if iframe_src is None:
                logger.warning("iframe src 없음 (uid=%d) — 현재 페이지에서 추출", uid)
                return
            # 상대 URL이면 NAVER_BLOG_BASE_URL 기준으로 절대화
            if iframe_src.startswith("/"):
                iframe_src_full = NAVER_BLOG_BASE_URL + iframe_src
            else:
                iframe_src_full = iframe_src
            await page.goto(iframe_src_full, wait_until="domcontentloaded")
            await asyncio.sleep(move_delay())
            logger.info("구형 블로그 iframe navigate 완료 (uid=%d)", uid)
        else:
            # 신형 블로그 — iframe 없음, 현재 페이지에서 page.content() 직접 추출
            logger.info("신형 블로그 SPA 구조 감지 (uid=%d)", uid)

    async def _scroll_for_lazy_load(self, page, uid: int) -> None:
        """BLOG_DETAIL_SCROLL_COUNT회 스크롤하여 lazy-load 콘텐츠를 트리거한다."""
        for i in range(BLOG_DETAIL_SCROLL_COUNT):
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
                    "scrollHeight 변화 없음 (%d/%d회) — 조기 종료 (uid=%d)",
                    i + 1,
                    BLOG_DETAIL_SCROLL_COUNT,
                    uid,
                )
                break
        else:
            logger.info("스크롤 %d회 완료", BLOG_DETAIL_SCROLL_COUNT)

    async def _save_blog_html(self, page, uid: int) -> tuple[str, str]:
        """HTML 추출 + 저장. 깨짐 감지 시 MD 폴백. (saved_path, format) 반환."""
        html: str = await page.content()  # page.content() = doctype 포함 전체 HTML
        if is_content_broken(html):
            text_content: str = await page.evaluate("() => document.body.innerText")
            img_urls: list[str] = await page.evaluate(
                "() => Array.from(document.images).map(img => img.src)"
            )
            md_content = f"# 블로그 본문 (uid={uid})\n\n"
            md_content += text_content + "\n\n## 이미지\n"
            md_content += "\n".join(f"- {url}" for url in img_urls)
            save_path = DETAIL_DIR / f"{uid}.md"
            write_md(md_content, save_path)
            logger.warning("HTML 깨짐 감지 — MD 폴백 저장 (uid=%d)", uid)
            return str(save_path), "md"
        else:
            save_path = DETAIL_DIR / f"{uid}.html"
            write_html(html, save_path)
            logger.info("블로그 HTML 저장 완료 (uid=%d)", uid)
            return str(save_path), "html"

    async def crawl(self) -> list[dict[str, Any]]:
        """목록 JSON 순회 → 본문 HTML 저장 + 이어하기 기록."""
        items = _load_list_items(self.list_json_path)
        processed_uids = _load_processed_uids(INDEX_PATH)
        logger.info(
            "목록 항목 %d개 로드, 이미 처리된 uid %d개",
            len(items),
            len(processed_uids),
        )

        results: list[dict[str, Any]] = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless, chromium_sandbox=True)
            try:
                context = await self._create_context(browser)
                page = await context.new_page()

                # 초기 봇 탐지 인증 대기
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(
                    None,
                    input,
                    "브라우저에서 인증을 완료한 후 Enter를 눌러주세요... ",
                )

                for item in items:
                    uid: int = item["uid"]
                    blog_url: str = item.get("url", "")  # 블로그 목록 JSON은 "url" 필드 (쇼핑 상세의 "page_url"과 다름)

                    # 이어하기: 이미 처리된 uid 스킵
                    if uid in processed_uids:
                        logger.info("이미 처리됨 (uid=%d) — 스킵", uid)
                        continue

                    if not blog_url:
                        logger.warning("url 없음 (uid=%d) — 스킵", uid)
                        continue

                    try:
                        await page.goto(blog_url, wait_until="domcontentloaded")
                        await asyncio.sleep(move_delay())
                        await self._wait_for_human_if_bot_detected(page)
                        await self._detect_and_navigate_blog(page, uid)
                        await self._scroll_for_lazy_load(page, uid)
                        saved_path, fmt = await self._save_blog_html(page, uid)

                        # HTML/MD 저장 성공 후에만 기록 (저장 실패 시 이어하기 유지)
                        _record_processed(uid, blog_url, saved_path, fmt, INDEX_PATH)
                        processed_uids.add(uid)  # 동일 세션 내 중복 처리 방지
                        results.append({"uid": uid, "saved_path": saved_path})

                    except Exception as exc:
                        logger.error(
                            "블로그 처리 실패 (uid=%d, url=%s): %s",
                            uid,
                            blog_url,
                            exc,
                        )
                        continue

            finally:
                await browser.close()

        logger.info("블로그 상세 크롤링 완료 — %d건 처리", len(results))
        return results


if __name__ == "__main__":
    _path = input("목록 JSON 파일 경로를 입력하세요: ")
    _crawler = NaverBlogDetailCrawler(list_json_path=_path)
    asyncio.run(_crawler.crawl())
