"""블로그 목록 crawl() smoke test — 실제 브라우저 + 네트워크 필요.

주의: @pytest.mark.network 테스트는 각각 독립적으로 crawl()을 호출한다.
전체 실행 시 봇 인증 프롬프트가 4회 발생한다.
단일 테스트 실행: pytest tests/crawlers/test_naver_blog_list_smoke.py::test_json_output_saved -v -s

CI 실행 시 제외: python -m pytest tests/ --ignore=tests/crawlers
로컬 실행: python -m pytest tests/crawlers/test_naver_blog_list_smoke.py -v -s
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from src.crawlers.naver_blog_list import NaverBlogListCrawler, _sanitize_filename

TEST_KEYWORD = "맛집"

REQUIRED_FIELDS = {"uid", "author", "is_ad", "title", "url"}


def test_filename_sanitize_unit():
    """BLOG1-05: _sanitize_filename()이 금지 문자를 올바르게 치환한다."""
    assert _sanitize_filename("맛집/서울") == "맛집_서울"
    assert _sanitize_filename('키워드:테스트*?') == "키워드_테스트__"
    assert _sanitize_filename("일반키워드") == "일반키워드"


def test_blog_crawler_site_name():
    """get_site_name() → 'naver_blog' 반환 검증."""
    crawler = NaverBlogListCrawler(keyword=TEST_KEYWORD)
    assert crawler.get_site_name() == "naver_blog"


@pytest.mark.network
async def test_blog_search_and_tab_click():
    """BLOG1-01, BLOG1-02: crawl() 호출 후 블로그탭 이동 확인."""
    crawler = NaverBlogListCrawler(keyword=TEST_KEYWORD)
    results = await crawler.crawl()
    assert len(results) > 0, "검색 결과 0개 — 크롤링 실패"


@pytest.mark.network
async def test_blog_posts_extracted():
    """BLOG1-03: 게시글 1개 이상 수집, 5개 필드 모두 존재 확인."""
    crawler = NaverBlogListCrawler(keyword=TEST_KEYWORD)
    results = await crawler.crawl()
    assert len(results) > 0, "게시글이 0개 수집됨"
    post = results[0]
    missing = REQUIRED_FIELDS - set(post.keys())
    assert not missing, f"누락된 필드: {missing}"


@pytest.mark.network
async def test_is_ad_field_is_bool():
    """BLOG1-04: 모든 항목의 is_ad 필드가 bool 타입이다."""
    crawler = NaverBlogListCrawler(keyword=TEST_KEYWORD)
    results = await crawler.crawl()
    assert len(results) > 0
    for item in results:
        assert isinstance(item["is_ad"], bool), (
            f"is_ad가 bool이 아님 (uid={item['uid']}): {type(item['is_ad'])}"
        )


@pytest.mark.network
async def test_json_output_saved():
    """BLOG1-05: JSON 파일이 올바른 경로에 생성되고 필드가 존재한다."""
    crawler = NaverBlogListCrawler(keyword=TEST_KEYWORD)
    results = await crawler.crawl()

    date_str = datetime.now().strftime("%Y%m%d")
    safe_keyword = _sanitize_filename(TEST_KEYWORD)
    output_path = Path("output") / "naver_blog" / f"list_{safe_keyword}_{date_str}.json"

    assert output_path.exists(), f"JSON 파일이 생성되지 않았습니다: {output_path}"
    assert len(results) > 0

    post = results[0]
    assert isinstance(post["uid"], int)
    assert isinstance(post["is_ad"], bool)
    assert isinstance(post["title"], str)
    assert isinstance(post["url"], str)
