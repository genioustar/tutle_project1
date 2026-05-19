"""Phase 4 smoke 테스트 — 실제 브라우저 + 네트워크 필요.

실행 방법: .venv/bin/python -m pytest tests/crawlers/test_phase4_smoke.py -v -s
CI 격리: pyproject.toml의 --ignore=tests/crawlers 옵션으로 자동 제외
"""
from __future__ import annotations

import pytest


pytestmark = pytest.mark.network


@pytest.mark.asyncio
async def test_html_saved() -> None:
    """실제 상품 상세 페이지 HTML이 output/naver_shopping/phase2/details/{uid}.html 에 저장됨."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


@pytest.mark.asyncio
async def test_md_fallback() -> None:
    """HTML 깨짐 상품에서 {uid}.md 폴백 생성 확인."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


@pytest.mark.asyncio
async def test_reviews_saved() -> None:
    """리뷰 JSON이 output/naver_shopping/phase2/reviews/{uid}_reviews.json 에 저장됨."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


@pytest.mark.asyncio
async def test_resume_on_rerun() -> None:
    """재실행 시 이미 처리된 uid를 건너뛰고 50번부터 이어서 실행됨."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")
