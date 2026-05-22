"""네이버 블로그 크롤러 — Wave 1 구현체.

사용자가 키워드를 입력하면 naver.com에서 검색 후 블로그 탭으로 이동해
게시글 목록(광고여부 포함)을 수집해 JSON으로 저장한다.
"""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright
from pydantic import ValidationError

from src.config import BLOG_LIST_SCROLL_COUNT
from src.crawlers._base import BaseCrawler
from src.models.blog import BlogPost
from src.storage.file_writer import write_json
from src.utils.human import click_delay, move_delay, scroll_delay
from src.utils import setup_logging

logger = logging.getLogger(__name__)

# 셀렉터 상수 — 03-01-SUMMARY.md Wave 0 체크포인트에서 확정된 값
SEARCH_INPUT_SELECTOR: str = "input#query"                   # A5 확인
BLOG_TAB_SELECTOR: str = 'a.tab[href*="ssc=tab.blog.all"]'  # A7 CSS 폴백

# A1 블로그 게시글 카드 — SDS 컴포넌트 내부 클래스
BLOG_CARD_SELECTOR: str = "._fe_view_power_content"

# A2 제목 URL 패턴 — blog.naver.com/{username}/{postId} (username에 하이픈 허용: agoodtime-)
_BLOG_POST_URL_PATTERN: re.Pattern[str] = re.compile(
    r"https://blog\.naver\.com/[\w-]+/\d+"
)

# A3 작성자 URL 패턴 — blog.naver.com/{username} (포스트 ID 없음, username에 하이픈 허용)
_BLOG_AUTHOR_URL_PATTERN: re.Pattern[str] = re.compile(
    r"https?://blog\.naver\.com/[\w-]+$"
)

# A4 광고: ader.naver.com URL 패턴으로 파워컨텐츠(pwc) 광고 판별
_AD_HREF_PATTERN: re.Pattern[str] = re.compile(r"https://ader\.naver\.com/")

# 제목으로 인정할 최소 텍스트 길이 (너무 짧은 링크 텍스트 제외)
_MIN_TITLE_LEN: int = 5


def _sanitize_filename(text: str) -> str:
    """파일명에 사용할 수 없는 특수문자를 언더스코어로 교체.

    금지 문자: / \\ : * ? " < > |  (Windows + Unix 공통)
    """
    return re.sub(r'[/\\:*?"<>|]', "_", text)


class NaverBlogListCrawler(BaseCrawler):
    """네이버 블로그 목록 크롤러 — 키워드 검색 후 블로그 목록 수집."""

    def __init__(self, keyword: str = "", headless: bool = False) -> None:
        super().__init__(headless=headless)
        self.keyword = keyword

    def get_site_name(self) -> str:
        """사이트 식별자 반환."""
        return "naver_blog"

    async def _search(self, page) -> None:
        """naver.com 홈에서 키워드를 검색한다.

        goto() 직후 봇 탐지 인증 창이 뜰 수 있으므로
        인증 완료 후 Enter를 누를 때까지 대기한다.
        """
        await page.goto("https://www.naver.com/", wait_until="domcontentloaded")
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
        await asyncio.sleep(move_delay())
        logger.info("검색 실행 완료 (keyword=%s)", self.keyword)

    async def _click_blog_tab(self, page) -> None:
        """통합검색 결과에서 블로그 탭을 클릭한다 (BLOG1-02).

        방법 1: role 기반 (Playwright 권장)
        방법 2: CSS 셀렉터 기반 폴백
        """
        blog_tab = page.get_by_role("tab", name="블로그")
        if await blog_tab.count() > 0:
            await blog_tab.first.click()
        else:
            # 폴백 — CSS 셀렉터로 href 기반 탭 링크 클릭 (A7)
            await page.locator(BLOG_TAB_SELECTOR).first.click()

        await asyncio.sleep(move_delay())
        logger.info("블로그 탭 이동 완료")

    async def _scroll_to_bottom(self, page) -> None:
        """BLOG_LIST_SCROLL_COUNT회 스크롤하며 무한스크롤을 트리거한다.

        scrollHeight 비교로 더 이상 콘텐츠가 없으면 조기 종료한다.
        """
        for i in range(BLOG_LIST_SCROLL_COUNT):
            prev_height: int = await page.evaluate(
                "document.documentElement.scrollHeight"
            )
            await page.evaluate(
                "window.scrollTo(0, document.documentElement.scrollHeight)"
            )
            await asyncio.sleep(scroll_delay())
            curr_height: int = await page.evaluate(
                "document.documentElement.scrollHeight"
            )
            if curr_height == prev_height:
                # 비동기 로드 지연 대응 — 1회 더 기다린 후 재판정
                await asyncio.sleep(scroll_delay())
                curr_height = await page.evaluate(
                    "document.documentElement.scrollHeight"
                )
            if curr_height == prev_height:
                logger.info(
                    "scrollHeight 변화 없음 (%d/%d회) — 무한스크롤 조기 종료",
                    i + 1,
                    BLOG_LIST_SCROLL_COUNT,
                )
                break
        else:
            logger.info("스크롤 %d회 완료", BLOG_LIST_SCROLL_COUNT)

    async def _resolve_ad_url(self, page, ad_url: str) -> str:
        """ader.naver.com redirect를 follow해서 실제 landing URL 반환."""
        try:
            response = await page.context.request.get(ad_url)
            return response.url
        except Exception as exc:
            logger.warning("광고 URL 해석 실패: %s", exc)
            return ad_url

    async def _extract_posts(self, page) -> list[BlogPost]:
        """블로그 탭 결과에서 게시글 목록을 추출한다 (BLOG1-03, BLOG1-04).

        A1: BLOG_CARD_SELECTOR로 카드 목록 수집
        A2: URL 패턴 기반으로 제목 + URL 추출 (blog.naver.com/{username}/{postId})
        A3: URL 패턴 기반으로 작성자 추출 (blog.naver.com/{username}$)
        A4: ader.naver.com URL 감지로 파워컨텐츠 광고 판별 → is_ad=True
        """
        cards = await page.locator(BLOG_CARD_SELECTOR).all()
        logger.info("블로그 카드 %d개 발견", len(cards))

        posts: list[BlogPost] = []
        uid: int = 0

        for card in cards:
            # 링크 없는 카드(광고 배너 등) 스킵
            all_links = await card.locator("a").all()
            if not all_links:
                continue

            uid += 1
            title: str = ""
            url: str = ""
            author: str = ""
            is_ad: bool = False

            try:
                # A4: ader.naver.com 링크 존재 여부로 광고 판별
                hrefs: list[str] = [
                    await link.get_attribute("href") or "" for link in all_links
                ]
                ad_hrefs = [h for h in hrefs if _AD_HREF_PATTERN.match(h)]

                if ad_hrefs:
                    # 파워컨텐츠 광고 카드
                    is_ad = True

                    # 작성자: 텍스트가 있는 첫 번째 ader URL 링크
                    for link in all_links:
                        href = await link.get_attribute("href") or ""
                        text = (await link.inner_text()).strip()
                        if _AD_HREF_PATTERN.match(href) and text:
                            author = text
                            break

                    # 제목: help.naver.com(광고배지) 이후 첫 번째 텍스트 있는 ader 링크
                    found_help = False
                    for link in all_links:
                        href = await link.get_attribute("href") or ""
                        text = (await link.inner_text()).strip()
                        if "help.naver.com" in href:
                            found_help = True
                            continue
                        if found_help and _AD_HREF_PATTERN.match(href) and len(text) >= _MIN_TITLE_LEN:
                            title = text
                            break

                    if not title:
                        logger.warning("광고 카드 제목 없음 (uid=%d) — 스킵", uid)
                        uid -= 1
                        continue

                    # URL: ader redirect follow → 실제 landing URL
                    url = await self._resolve_ad_url(page, ad_hrefs[0])

                else:
                    # A2: 일반 포스트 — URL 패턴으로 제목 + URL 추출
                    for link in all_links:
                        href = await link.get_attribute("href") or ""
                        text = (await link.inner_text()).strip()
                        if _BLOG_POST_URL_PATTERN.match(href) and len(text) >= _MIN_TITLE_LEN:
                            title = text
                            url = href
                            break

                    if not url:
                        logger.warning("블로그 포스트 URL 없음 (uid=%d) — 스킵", uid)
                        uid -= 1
                        continue

                    # A3: 작성자 URL 패턴으로 링크 찾기
                    for link in all_links:
                        href = await link.get_attribute("href") or ""
                        text = (await link.inner_text()).strip()
                        if _BLOG_AUTHOR_URL_PATTERN.match(href) and text:
                            author = text
                            break

                logger.info("수집: %s", title)
                posts.append(
                    BlogPost(uid=uid, author=author, is_ad=is_ad, title=title, url=url)
                )
            except ValidationError as exc:
                logger.warning("ValidationError (uid=%d): %s", uid, exc)
                uid -= 1
                continue

        return posts

    async def crawl(self) -> list[dict[str, Any]]:
        """블로그 게시글 크롤링 — 검색, 탭 클릭, 추출, JSON 저장."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless, chromium_sandbox=True)
            try:
                context = await self._create_context(browser)
                page = await context.new_page()
                await self._search(page)
                await self._click_blog_tab(page)
                await self._scroll_to_bottom(page)
                posts = await self._extract_posts(page)
            finally:
                await browser.close()

        date_str: str = datetime.now().strftime("%Y%m%d")
        safe_keyword: str = _sanitize_filename(self.keyword)
        output_path: Path = (
            Path("output") / "naver_blog" / f"list_{safe_keyword}_{date_str}.json"
        )
        write_json([post.model_dump() for post in posts], output_path)
        logger.info("저장 완료: %s (%d건)", output_path, len(posts))

        return [post.model_dump() for post in posts]


if __name__ == "__main__":
    setup_logging()
    # 직접 실행 시 input() 프롬프트로 키워드 입력
    _keyword = input("검색 키워드를 입력하세요: ")
    _crawler = NaverBlogListCrawler(keyword=_keyword)
    asyncio.run(_crawler.crawl())
