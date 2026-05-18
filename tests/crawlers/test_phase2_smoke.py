"""Phase 2 smoke test — 실제 브라우저 + 네트워크 필요.

CI 실행 시 제외: python -m pytest tests/ --ignore=tests/crawlers
로컬 실행: python -m pytest tests/crawlers/test_phase2_smoke.py -v -s
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

from src.crawlers.naver_shopping_phase1 import NaverShoppingPhase1Crawler
from src.config import SCROLL_COUNT

TEST_KEYWORD = "에어팟"


@pytest.mark.network
async def test_search_executes_and_results_load():
    """SHOP1-01, SHOP1-05: 검색 실행 후 basicList_item 카드가 1개 이상 로드된다."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        try:
            crawler = NaverShoppingPhase1Crawler(keyword=TEST_KEYWORD)
            context = await crawler._create_context(browser)
            page = await context.new_page()
            await page.goto("https://shopping.naver.com/", wait_until="domcontentloaded")
            pytest.skip("Wave 1 crawl() 구현 완료 후 활성화")
        finally:
            await browser.close()


@pytest.mark.network
async def test_scroll_loop_completes():
    """SHOP1-02: crawl() 호출 시 스크롤 루프가 SCROLL_COUNT회 또는 조기 종료로 완료된다."""
    crawler = NaverShoppingPhase1Crawler(keyword=TEST_KEYWORD)
    pytest.skip("Wave 1 crawl() 구현 완료 후 활성화")


@pytest.mark.network
async def test_json_output_fields():
    """SHOP1-03, SHOP1-04: 저장된 JSON에 5개 필드(uid, product_name, page_url, review_count, price)가 모두 존재한다."""
    from datetime import datetime

    crawler = NaverShoppingPhase1Crawler(keyword=TEST_KEYWORD)
    pytest.skip("Wave 1 crawl() 구현 완료 후 활성화")
