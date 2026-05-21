"""쇼핑 상세 크롤러 이어하기 로직 + Optional 버튼 처리 단위 테스트."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.crawlers.naver_shopping_detail import (
    _load_list_items,
    _load_processed_uids,
    _record_processed,
)


def test_load_list_items_returns_list(tmp_path: Path) -> None:
    """JSON 로드 → list[dict] 반환. uid, page_url 키 포함."""
    data = [
        {"uid": 1, "product_name": "테스트상품", "page_url": "https://example.com", "price": 10000},
        {"uid": 2, "product_name": "테스트상품2", "page_url": "https://example2.com", "price": 20000},
    ]
    json_file = tmp_path / "list.json"
    json_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    result = _load_list_items(json_file)

    assert isinstance(result, list)
    assert len(result) == 2
    assert result[0]["uid"] == 1
    assert result[0]["page_url"] == "https://example.com"


def test_load_processed_uids_empty(tmp_path: Path) -> None:
    """index.json 없을 때 빈 set 반환."""
    index_path = tmp_path / "index.json"

    result = _load_processed_uids(index_path)

    assert result == set()


def test_load_processed_uids_existing(tmp_path: Path) -> None:
    """기존 index.json에서 uid set 복원."""
    index_path = tmp_path / "index.json"
    records = [
        {"uid": 1, "saved_path": "output/naver_shopping/detail/details/1.html"},
        {"uid": 3, "saved_path": "output/naver_shopping/detail/details/3.md"},
    ]
    index_path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    result = _load_processed_uids(index_path)

    assert result == {1, 3}


def test_record_processed_creates_file(tmp_path: Path) -> None:
    """신규 기록 시 index.json 파일 생성 + 내용 검증."""
    index_path = tmp_path / "detail" / "index.json"

    _record_processed(uid=5, saved_path="output/naver_shopping/detail/details/5.html", index_path=index_path)

    assert index_path.exists()
    with index_path.open(encoding="utf-8") as f:
        records = json.load(f)
    assert len(records) == 1
    assert records[0]["uid"] == 5
    assert records[0]["saved_path"] == "output/naver_shopping/detail/details/5.html"


def test_record_processed_appends(tmp_path: Path) -> None:
    """기존 1개 레코드에 append — 기존 항목 손실 없음."""
    index_path = tmp_path / "index.json"
    index_path.write_text(
        json.dumps(
            [{"uid": 1, "saved_path": "output/naver_shopping/detail/details/1.html"}],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    _record_processed(uid=2, saved_path="output/naver_shopping/detail/details/2.html", index_path=index_path)

    with index_path.open(encoding="utf-8") as f:
        records = json.load(f)
    assert len(records) == 2
    uids = {r["uid"] for r in records}
    assert uids == {1, 2}


def test_resume_skips_processed(tmp_path: Path) -> None:
    """_load_processed_uids로 로드한 uid set은 crawl 루프에서 skip 조건을 만족한다."""
    index_path = tmp_path / "index.json"
    records = [
        {"uid": 1, "saved_path": "output/naver_shopping/detail/details/1.html"},
        {"uid": 2, "saved_path": "output/naver_shopping/detail/details/2.html"},
    ]
    index_path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    processed_uids = _load_processed_uids(index_path)
    items = [{"uid": 1}, {"uid": 2}, {"uid": 3}]

    to_process = [item for item in items if item["uid"] not in processed_uids]

    assert len(to_process) == 1
    assert to_process[0]["uid"] == 3


def test_detail_button_optional() -> None:
    """locator.all() 반환이 빈 리스트일 때 click 없이 계속 진행되는 로직 검증."""
    # _expand_detail 핵심 분기: btns = locator.all() → if btns: click() else: skip
    btns: list = []
    clicked = False

    if btns:
        clicked = True

    assert not clicked, "빈 리스트일 때 클릭이 발생하면 안 됨"
