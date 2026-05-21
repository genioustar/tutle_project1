"""쇼핑 목록 crawl() smoke test — 실제 브라우저 + 네트워크 필요.

CI 실행 시 제외: python -m pytest tests/ --ignore=tests/crawlers
로컬 실행: python -m pytest tests/crawlers/test_naver_shopping_list_smoke.py -v -s
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

from src.crawlers.naver_shopping_list import NaverShoppingListCrawler
from src.config import SHOPPING_LIST_SCROLL_COUNT

TEST_KEYWORD = "에어팟"

# 5개 기본 필드 + 4개 추가 필드
REQUIRED_FIELDS = {"uid", "product_name", "page_url", "review_count", "price"}
EXTENDED_FIELDS = {"original_price", "discount_rate", "mall_name", "is_ad"}


@pytest.mark.network
async def test_search_executes_and_results_load():
    """SHOP1-01, SHOP1-05: crawl() 호출 후 상품이 1개 이상 수집된다."""
    crawler = NaverShoppingListCrawler(keyword=TEST_KEYWORD)
    results = await crawler.crawl()

    assert len(results) > 0, "검색 결과 0개 — 크롤링 실패"


@pytest.mark.network
async def test_scroll_loop_completes():
    """SHOP1-02: crawl() 호출 시 스크롤 루프가 SHOPPING_LIST_SCROLL_COUNT회 또는 조기 종료로 완료된다."""
    crawler = NaverShoppingListCrawler(keyword=TEST_KEYWORD)
    results = await crawler.crawl()

    assert isinstance(results, list)
    assert len(results) > 0, "상품이 0개 수집됨 — 스크롤 루프 또는 추출 실패"


@pytest.mark.network
async def test_json_output_fields():
    """SHOP1-03, SHOP1-04: 저장된 JSON에 9개 필드가 모두 존재하고 uid/price는 정수다."""
    crawler = NaverShoppingListCrawler(keyword=TEST_KEYWORD)
    results = await crawler.crawl()

    assert len(results) > 0, "상품이 0개 수집됨"

    # JSON 파일 존재 확인
    date_str = datetime.now().strftime("%Y%m%d")
    output_path = Path("output") / "naver_shopping" / f"list_{TEST_KEYWORD}_{date_str}.json"
    assert output_path.exists(), f"JSON 파일이 생성되지 않았습니다: {output_path}"

    # 첫 번째 상품으로 필드 검증
    item = results[0]

    # 5개 기본 필드 존재 확인
    missing_fields = REQUIRED_FIELDS - set(item.keys())
    assert not missing_fields, f"누락된 기본 필드: {missing_fields}"

    # 4개 추가 필드 존재 확인
    missing_extended = EXTENDED_FIELDS - set(item.keys())
    assert not missing_extended, f"누락된 확장 필드: {missing_extended}"

    # 타입 검증
    assert isinstance(item["uid"], int), f"uid가 int가 아님: {type(item['uid'])}"
    assert isinstance(item["price"], int), f"price가 int가 아님: {type(item['price'])}"
    assert isinstance(item["review_count"], int), f"review_count가 int가 아님: {type(item['review_count'])}"
    assert isinstance(item["is_ad"], bool), f"is_ad가 bool이 아님: {type(item['is_ad'])}"
