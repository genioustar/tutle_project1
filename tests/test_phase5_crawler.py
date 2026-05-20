"""Phase 5 이어하기 로직 단위 테스트 — _load_phase1_items, _load_processed_uids, _record_processed."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

try:
    from src.crawlers.naver_blog_phase2 import (
        _load_phase1_items,
        _load_processed_uids,
        _record_processed,
    )
except ImportError:
    pytest.skip("naver_blog_phase2 미존재 — Wave 1 구현 후 실행", allow_module_level=True)


def test_load_phase1_items_returns_list(tmp_path: Path) -> None:
    """JSON 로드 → list[dict] 반환. uid, url 키 포함 (Phase 3 블로그 JSON 형식)."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


def test_load_processed_uids_empty(tmp_path: Path) -> None:
    """index.json 없을 때 빈 set 반환."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


def test_load_processed_uids_existing(tmp_path: Path) -> None:
    """기존 index.json에서 uid set 복원 (5개 필드 스키마)."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


def test_record_processed_creates_file(tmp_path: Path) -> None:
    """신규 기록 시 index.json 생성 + 5개 필드(uid, source_url, saved_path, format, crawled_at) 검증."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


def test_record_processed_appends(tmp_path: Path) -> None:
    """기존 레코드에 append — 기존 항목 손실 없음."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")


def test_resume_skips_processed(tmp_path: Path) -> None:
    """_load_processed_uids로 복원한 uid set이 crawl 루프 skip 조건을 만족한다."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_blog_phase2 미존재")
