"""쇼핑 목록 크롤러 봇 우회 smoke test — 실제 브라우저 + 네트워크 필요.

CI 실행 시 제외: python -m pytest tests/ --ignore=tests/crawlers
로컬 실행: python -m pytest tests/crawlers/test_naver_shopping_bypass_smoke.py -v -s
"""
from __future__ import annotations

import pytest
from playwright.async_api import async_playwright

from src.crawlers.naver_shopping_list import NaverShoppingListCrawler


@pytest.mark.network
async def test_webdriver_patch_on_naver_shopping():
    """navigator.webdriver 패치가 실제 네이버 쇼핑 페이지에서 적용되는지 확인.

    D-04b per CONTEXT.md: add_init_script로 BrowserContext 생성 시 1회 등록.
    page.evaluate("() => navigator.webdriver") → Python None (JS undefined).
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, chromium_sandbox=True)
        try:
            crawler = NaverShoppingListCrawler(keyword="테스트")
            context = await crawler._create_context(browser)
            page = await context.new_page()

            await page.goto("https://shopping.naver.com/", wait_until="domcontentloaded")

            webdriver_value = await page.evaluate("() => navigator.webdriver")
            assert webdriver_value is None, (
                f"webdriver 패치 실패 — navigator.webdriver={webdriver_value!r}. "
                f"undefined가 아닌 값이 반환됨. add_init_script 동작 확인 필요."
            )
        finally:
            await browser.close()


@pytest.mark.network
async def test_naver_shopping_page_loads():
    """shopping.naver.com이 CAPTCHA/차단 없이 로드되는지 확인."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, chromium_sandbox=True)
        try:
            crawler = NaverShoppingListCrawler(keyword="에어팟")
            context = await crawler._create_context(browser)
            page = await context.new_page()

            response = await page.goto(
                "https://shopping.naver.com/",
                wait_until="domcontentloaded",
            )

            # HTTP 응답 존재 확인 (네이버 쇼핑은 /ns/home으로 내부 리디렉션 후 405를 반환하기도 하나
            # 브라우저에서는 정상 렌더링됨 — response.ok 강제 검증 대신 URL로 차단 여부 판단)
            assert response is not None, "페이지 응답 없음"

            # SPA 특성상 domcontentloaded 이후 JS 렌더링 완료 대기
            await page.wait_for_selector("body", timeout=100000)

            page_url = page.url
            assert "shopping.naver.com" in page_url, (
                f"예상치 못한 URL: '{page_url}' — CAPTCHA 또는 차단 페이지로 리디렉션되었을 수 있음"
            )
        finally:
            await browser.close()


@pytest.mark.network
async def test_list_crawler_has_correct_attributes():
    """목록 크롤러의 사이트 식별자와 키워드 속성을 확인한다."""
    crawler = NaverShoppingListCrawler(keyword="테스트", headless=False)
    assert crawler.get_site_name() == "naver_shopping"
    assert crawler.keyword == "테스트"
