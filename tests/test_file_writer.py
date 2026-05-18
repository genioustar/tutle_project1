from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.storage.file_writer import write_html, write_json, write_md


def test_write_json_creates_file_with_utf8(tmp_path: Path):
    """write_json: 파일 생성 + UTF-8 인코딩 검증."""
    output = tmp_path / "sub" / "output.json"
    data = [{"키": "값", "price": 12900}]
    write_json(data, output)

    assert output.exists()
    content = output.read_text(encoding="utf-8")
    parsed = json.loads(content)
    assert parsed[0]["키"] == "값"
    assert parsed[0]["price"] == 12900


def test_write_json_creates_intermediate_dirs(tmp_path: Path):
    """write_json: 존재하지 않는 중간 디렉토리 자동 생성."""
    output = tmp_path / "a" / "b" / "c" / "out.json"
    write_json([], output)
    assert output.exists()


def test_write_html_creates_file_with_utf8(tmp_path: Path):
    """write_html: 파일 생성 + UTF-8 인코딩 검증."""
    output = tmp_path / "sub" / "page.html"
    html = "<html><body>한국어 테스트</body></html>"
    write_html(html, output)

    assert output.exists()
    content = output.read_text(encoding="utf-8")
    assert "한국어 테스트" in content


def test_write_md_creates_file_with_utf8(tmp_path: Path):
    """write_md: 파일 생성 + UTF-8 인코딩 검증."""
    output = tmp_path / "sub" / "content.md"
    md = "# 제목\n본문 내용입니다."
    write_md(md, output)

    assert output.exists()
    content = output.read_text(encoding="utf-8")
    assert "# 제목" in content
