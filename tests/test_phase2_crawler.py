"""Phase 4 이어하기 로직 + Optional 버튼 처리 단위 테스트."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest


# --- 헬퍼 함수 단위 테스트 (네트워크 불필요) ---

def test_load_phase1_items_returns_list(tmp_path: Path) -> None:
    """JSON 로드 → list[dict] 반환."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


def test_load_processed_uids_empty(tmp_path: Path) -> None:
    """index.json 없을 때 빈 set 반환."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


def test_load_processed_uids_existing(tmp_path: Path) -> None:
    """기존 index.json에서 uid set 복원."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


def test_record_processed_creates_file(tmp_path: Path) -> None:
    """신규 기록 시 index.json 파일 생성."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


def test_record_processed_appends(tmp_path: Path) -> None:
    """기존 기록에 append — 기존 항목 손실 없음."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


def test_resume_skips_processed() -> None:
    """crawl 루프에서 processed uid 건너뜀 확인."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")


def test_detail_button_optional() -> None:
    """count()==0일 때 click 없이 계속 진행 (TimeoutError 없음)."""
    pytest.skip("Wave 1 구현 후 활성화 — naver_shopping_phase2 미존재")
