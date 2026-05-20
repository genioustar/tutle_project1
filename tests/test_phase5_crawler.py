"""Phase 5 이어하기 로직 단위 테스트 — _load_phase1_items, _load_processed_uids, _record_processed."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.crawlers.naver_blog_phase2 import (
    _load_phase1_items,
    _load_processed_uids,
    _record_processed,
)


def test_load_phase1_items_returns_list(tmp_path: Path) -> None:
    """JSON 로드 → list[dict] 반환. uid, url 키 포함 (Phase 3 블로그 JSON 형식)."""
    data = [
        {
            "uid": 1,
            "author": "작가1",
            "is_ad": False,
            "title": "제목1",
            "url": "https://blog.naver.com/user1/123",
        },
        {
            "uid": 2,
            "author": "작가2",
            "is_ad": True,
            "title": "제목2",
            "url": "https://blog.naver.com/user2/456",
        },
    ]
    json_file = tmp_path / "phase1.json"
    json_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    result = _load_phase1_items(json_file)

    assert isinstance(result, list)
    assert len(result) == 2
    assert result[0]["uid"] == 1
    assert result[0]["url"] == "https://blog.naver.com/user1/123"


def test_load_processed_uids_empty(tmp_path: Path) -> None:
    """index.json 없을 때 빈 set 반환."""
    index_path = tmp_path / "index.json"

    result = _load_processed_uids(index_path)

    assert result == set()


def test_load_processed_uids_existing(tmp_path: Path) -> None:
    """기존 index.json에서 uid set 복원 (5개 필드 스키마)."""
    index_path = tmp_path / "index.json"
    records = [
        {
            "uid": 1,
            "source_url": "https://blog.naver.com/user1/123",
            "saved_path": "output/naver_blog/phase2/1.html",
            "format": "html",
            "crawled_at": "2026-05-20T10:00:00+00:00",
        },
        {
            "uid": 3,
            "source_url": "https://blog.naver.com/user3/456",
            "saved_path": "output/naver_blog/phase2/3.md",
            "format": "md",
            "crawled_at": "2026-05-20T10:01:00+00:00",
        },
    ]
    index_path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    result = _load_processed_uids(index_path)

    assert result == {1, 3}


def test_record_processed_creates_file(tmp_path: Path) -> None:
    """신규 기록 시 index.json 생성 + 5개 필드(uid, source_url, saved_path, format, crawled_at) 검증."""
    index_path = tmp_path / "phase2" / "index.json"

    _record_processed(
        uid=5,
        source_url="https://blog.naver.com/user5/789",
        saved_path="output/naver_blog/phase2/5.html",
        fmt="html",
        index_path=index_path,
    )

    assert index_path.exists()
    with index_path.open(encoding="utf-8") as f:
        records = json.load(f)
    assert len(records) == 1
    assert records[0]["uid"] == 5
    assert records[0]["source_url"] == "https://blog.naver.com/user5/789"
    assert records[0]["saved_path"] == "output/naver_blog/phase2/5.html"
    assert records[0]["format"] == "html"
    assert "crawled_at" in records[0]


def test_record_processed_appends(tmp_path: Path) -> None:
    """기존 레코드에 append — 기존 항목 손실 없음."""
    index_path = tmp_path / "index.json"
    initial_records = [
        {
            "uid": 1,
            "source_url": "https://blog.naver.com/user1/123",
            "saved_path": "output/naver_blog/phase2/1.html",
            "format": "html",
            "crawled_at": "2026-05-20T10:00:00+00:00",
        }
    ]
    index_path.write_text(json.dumps(initial_records, ensure_ascii=False), encoding="utf-8")

    _record_processed(
        uid=2,
        source_url="https://blog.naver.com/user2/456",
        saved_path="output/naver_blog/phase2/2.html",
        fmt="html",
        index_path=index_path,
    )

    with index_path.open(encoding="utf-8") as f:
        records = json.load(f)
    assert len(records) == 2
    uids = {r["uid"] for r in records}
    assert uids == {1, 2}


def test_resume_skips_processed(tmp_path: Path) -> None:
    """_load_processed_uids로 복원한 uid set이 crawl 루프 skip 조건을 만족한다."""
    index_path = tmp_path / "index.json"
    records = [
        {
            "uid": 1,
            "source_url": "https://blog.naver.com/user1/123",
            "saved_path": "output/naver_blog/phase2/1.html",
            "format": "html",
            "crawled_at": "2026-05-20T10:00:00+00:00",
        },
        {
            "uid": 2,
            "source_url": "https://blog.naver.com/user2/456",
            "saved_path": "output/naver_blog/phase2/2.md",
            "format": "md",
            "crawled_at": "2026-05-20T10:01:00+00:00",
        },
    ]
    index_path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    processed_uids = _load_processed_uids(index_path)
    items = [{"uid": 1}, {"uid": 2}, {"uid": 3}]

    to_process = [item for item in items if item["uid"] not in processed_uids]

    assert len(to_process) == 1
    assert to_process[0]["uid"] == 3
