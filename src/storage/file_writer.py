"""크롤링 결과 파일 저장 어댑터."""
from __future__ import annotations

import json
from pathlib import Path


def write_json(data: list[dict], path: str | Path) -> None:
    """JSON 파일 저장. 디렉토리 자동 생성, UTF-8 인코딩."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_html(html: str, path: str | Path) -> None:
    """HTML 파일 저장. 디렉토리 자동 생성, UTF-8 인코딩."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write(html)


def write_md(content: str, path: str | Path) -> None:
    """Markdown 파일 저장. 디렉토리 자동 생성, UTF-8 인코딩."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write(content)
