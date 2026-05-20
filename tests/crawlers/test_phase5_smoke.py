"""Phase 5 smoke 테스트 — 실제 브라우저 + 네트워크 필요.

실행 방법: .venv/bin/python -m pytest tests/crawlers/test_phase5_smoke.py -v -s
CI 격리: pyproject.toml의 --ignore=tests/crawlers 옵션으로 자동 제외
"""
from __future__ import annotations

import pytest


pytestmark = pytest.mark.network


@pytest.mark.asyncio
async def test_iframe_blog_html_saved() -> None:
    """구형 블로그(iframe#mainFrame) — iframe src URL navigate 후 HTML이 output/naver_blog/phase2/{uid}.html에 저장됨."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


@pytest.mark.asyncio
async def test_spa_blog_html_saved() -> None:
    """신형 블로그(SPA) — .se-main-container에서 직접 HTML이 output/naver_blog/phase2/{uid}.html에 저장됨."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


@pytest.mark.asyncio
async def test_md_fallback_on_broken_html() -> None:
    """HTML 깨짐 감지 시 {uid}.md 폴백 생성 확인."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


@pytest.mark.asyncio
async def test_resume_skips_processed() -> None:
    """재실행 시 index.json 기록된 uid를 건너뛰고 이어서 실행됨."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")
