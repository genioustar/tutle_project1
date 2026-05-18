# Phase 1: 공통 인프라 - Pattern Map

**Mapped:** 2026-05-17
**Files analyzed:** 8 (신규 7개, 수정 1개)
**Analogs found:** 1 / 8 (나머지 7개는 코드베이스에 직접 유사 파일 없음 — RESEARCH.md 패턴 사용)

---

## File Classification

| 신규/수정 파일 | Role | Data Flow | 가장 가까운 Analog | Match Quality |
|---|---|---|---|---|
| `src/config.py` | config | — | 없음 (프로젝트에 config 모듈 미존재) | no-analog |
| `src/utils/human.py` | utility | transform | 없음 | no-analog |
| `src/utils/content_validator.py` | utility | transform | 없음 | no-analog |
| `src/models/shopping.py` | model | CRUD | 없음 | no-analog |
| `src/models/blog.py` | model | CRUD | 없음 | no-analog |
| `src/storage/file_writer.py` | utility | file-I/O | 없음 | no-analog |
| `src/crawlers/_base.py` | middleware | request-response | **`src/crawlers/_base.py` (현재 파일 자체)** | exact (수정 대상) |
| `src/crawlers/naver_shopping_phase1.py` | crawler/controller | request-response | `src/crawlers/_base.py` (상속 대상) | role-match |

---

## Pattern Assignments

### `src/crawlers/_base.py` (middleware, request-response) — 수정 대상

**Analog:** `src/crawlers/_base.py` (현재 파일 — 수정)

**현재 파일 전체** (lines 1-28):
```python
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

logger = logging.getLogger(__name__)

RETRY_LIMIT = 3
DEFAULT_TIMEOUT_MS = 30_000


class BaseCrawler(ABC):
    """사이트별 크롤러의 공통 베이스. Playwright MCP 세션 관리, 재시도, 로깅을 제공."""

    def __init__(self, headless: bool = True) -> None:
        self.headless = headless

    @abstractmethod
    async def crawl(self) -> list[dict[str, Any]]:
        """크롤링 수행 후 원시 데이터 리스트를 반환."""
        ...

    @abstractmethod
    def get_site_name(self) -> str:
        """사이트 식별자 반환 (output 파일명 등에 사용)."""
        ...
```

**적용할 변경사항 (D-02, D-04b, D-05, D-14 기반):**

1. `RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS` 제거 — grep 결과 정의 위치 외 호출처 0회 확인됨
2. `headless: bool = True` → `headless: bool = False` (D-14)
3. `_create_context(browser: Browser) -> BrowserContext` 메서드 추가 (D-05)
4. Playwright imports 추가 (`Browser`, `BrowserContext`, `async_playwright`)
5. `src.config`에서 `NAVER_LOCALE`, `NAVER_TIMEZONE`, `USER_AGENT` import

**수정 후 목표 패턴** (RESEARCH.md Code Examples 기반):
```python
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from playwright.async_api import Browser, BrowserContext

from src.config import NAVER_LOCALE, NAVER_TIMEZONE, USER_AGENT

logger = logging.getLogger(__name__)


class BaseCrawler(ABC):
    """사이트별 크롤러의 공통 베이스. Playwright BrowserContext 관리를 제공."""

    def __init__(self, headless: bool = False) -> None:
        self.headless = headless

    async def _create_context(self, browser: Browser) -> BrowserContext:
        """locale, timezone, UA, webdriver 패치가 적용된 BrowserContext 생성."""
        context = await browser.new_context(
            locale=NAVER_LOCALE,
            timezone_id=NAVER_TIMEZONE,
            user_agent=USER_AGENT,
        )
        await context.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
        )
        return context

    @abstractmethod
    async def crawl(self) -> list[dict[str, Any]]:
        """크롤링 수행 후 원시 데이터 리스트를 반환."""
        ...

    @abstractmethod
    def get_site_name(self) -> str:
        """사이트 식별자 반환 (output 파일명 등에 사용)."""
        ...
```

**하네스 체크 (CLAUDE.md 원칙 2):**
- `grep -rn "RETRY_LIMIT" --include="*.py"` → 정의 1건만 (src/crawlers/_base.py:9) — 제거 확정
- `grep -rn "DEFAULT_TIMEOUT_MS" --include="*.py"` → 정의 1건만 (src/crawlers/_base.py:10) — 제거 확정

---

### `src/config.py` (config, —)

**Analog:** 없음 (코드베이스에 config 모듈 미존재)
**패턴 출처:** CONTEXT.md D-08, D-09; RESEARCH.md Code Examples

**전체 파일 패턴:**
```python
# 크롤러 공통 상수 — 매직 넘버 금지 원칙에 따라 모든 상수를 여기서 관리

SCROLL_COUNT: int = 10
REVIEW_SCROLL_COUNT: int = 100

# 딜레이 범위 (초 단위) — human.py에서 참조
MIN_DELAY_SEC: float = 0.3   # 클릭 딜레이 하한 (300ms)
MAX_DELAY_SEC: float = 5.0   # 항목 이동 딜레이 상한 (5000ms)

# 네이버 크롤링 컨텍스트 설정
USER_AGENT: str = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/147.0.0.0 Safari/537.36"
)
NAVER_LOCALE: str = "ko-KR"
NAVER_TIMEZONE: str = "Asia/Seoul"
```

**주의:**
- `human.py`의 각 딜레이 함수는 `config.py`의 상수를 직접 참조하지 않고 내부에 구체 범위를 고정값으로 보유 (D-09: 딜레이 범위 고정 명시). `MIN_DELAY_SEC`/`MAX_DELAY_SEC`는 크롤러에서 `asyncio.sleep()` 호출 시 상한/하한 참조용.

---

### `src/utils/human.py` (utility, transform)

**Analog:** 없음
**패턴 출처:** CONTEXT.md D-09; RESEARCH.md Pattern 5, Code Examples

**전체 파일 패턴:**
```python
"""사람처럼 동작하는 딜레이 생성 유틸리티."""
import random


def click_delay() -> float:
    """클릭 후 대기 시간 반환 (300~800ms)."""
    return random.uniform(0.3, 0.8)


def scroll_delay() -> float:
    """스크롤 후 대기 시간 반환 (800~2000ms)."""
    return random.uniform(0.8, 2.0)


def move_delay() -> float:
    """항목 간 이동 대기 시간 반환 (2000~5000ms)."""
    return random.uniform(2.0, 5.0)
```

**호출 패턴 (크롤러에서):**
```python
import asyncio
from src.utils.human import click_delay, scroll_delay, move_delay

await asyncio.sleep(click_delay())    # 클릭 후
await asyncio.sleep(scroll_delay())   # 스크롤 후
await asyncio.sleep(move_delay())     # 항목 이동 후
```

---

### `src/utils/content_validator.py` (utility, transform)

**Analog:** 없음
**패턴 출처:** CONTEXT.md D-10; RESEARCH.md Pattern 4, Code Examples

**전체 파일 패턴:**
```python
"""HTML 콘텐츠 깨짐 감지 유틸리티."""
import re

HANGUL_PATTERN = re.compile(r"[가-힣]")
MIN_CONTENT_LENGTH: int = 200
MIN_HANGUL_COUNT: int = 10
REPLACEMENT_CHAR: str = "�"  # U+FFFD 대체 문자


def is_content_broken(html: str) -> bool:
    """콘텐츠가 깨진 것으로 판단되면 True 반환.

    깨짐 기준:
    - 콘텐츠 길이 < 200자
    - U+FFFD(대체 문자) 존재
    - 완성형 한글 < 10자
    """
    if len(html) < MIN_CONTENT_LENGTH:
        return True
    if REPLACEMENT_CHAR in html:
        return True
    if len(HANGUL_PATTERN.findall(html)) < MIN_HANGUL_COUNT:
        return True
    return False
```

**주의:**
- `[가-힣]` — 완성형 한글만 매칭. `[ㄱ-ㅎ가-힣]` 사용 금지 (자모 단독 포함 시 깨진 텍스트 통과 위험, RESEARCH.md Pitfall 7).

---

### `src/models/shopping.py` (model, CRUD)

**Analog:** 없음
**패턴 출처:** CONTEXT.md D-06, D-07; RESEARCH.md Pattern 3, Code Examples

**전체 파일 패턴:**
```python
"""네이버 쇼핑 상품 데이터 스키마."""
import re
from typing import Any

from pydantic import BaseModel, field_validator


class ShoppingItem(BaseModel):
    """네이버 쇼핑 크롤링 결과 단일 상품."""

    uid: int
    product_name: str
    page_url: str
    review_count: int
    price: int

    @field_validator("price", "review_count", mode="before")
    @classmethod
    def parse_korean_number(cls, value: Any) -> Any:
        """'12,900원' → 12900, '1,234개' → 1234 변환."""
        if isinstance(value, str):
            digits = re.sub(r"[^\d]", "", value)
            return int(digits) if digits else 0
        return value
```

**중요 규칙:**
- `@field_validator` 데코레이터와 `@classmethod` 는 반드시 함께 사용 (Pydantic v2 요구사항, RESEARCH.md Pitfall 3).
- `value: Any` 타입 힌트는 Pydantic field_validator 입력 전처리 목적으로만 허용 (CLAUDE.md 예외 조항).
- uid는 크롤러에서 `enumerate(items, start=1)` 로 생성 (D-13).

---

### `src/models/blog.py` (model, CRUD)

**Analog:** 없음 (shopping.py와 동일 구조, 독립 모델)
**패턴 출처:** CONTEXT.md D-06, D-07; RESEARCH.md Code Examples

**전체 파일 패턴:**
```python
"""네이버 블로그 포스트 데이터 스키마."""
from pydantic import BaseModel


class BlogPost(BaseModel):
    """네이버 블로그 크롤링 결과 단일 포스트."""

    uid: int
    author: str
    is_ad: bool
    title: str
    url: str
```

**주의:**
- `BlogPost`는 `ShoppingItem`과 공통 베이스 없이 각각 독립 (D-07: uid만 공통이지만 추상화 불필요).
- `is_ad: bool` — 광고 여부 플래그. 크롤러에서 DOM 신호 기반으로 설정.

---

### `src/storage/file_writer.py` (utility, file-I/O)

**Analog:** 없음
**패턴 출처:** CONTEXT.md D-11; RESEARCH.md Code Examples

**전체 파일 패턴:**
```python
"""크롤링 결과 파일 저장 어댑터."""
import json
from pathlib import Path


def write_json(data: list[dict], path: Path) -> None:
    """JSON 파일 저장. 디렉토리 자동 생성, UTF-8 인코딩."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_html(html: str, path: Path) -> None:
    """HTML 파일 저장. 디렉토리 자동 생성, UTF-8 인코딩."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write(html)


def write_md(content: str, path: Path) -> None:
    """Markdown 파일 저장. 디렉토리 자동 생성, UTF-8 인코딩."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write(content)
```

**호출 패턴 (크롤러에서):**
```python
from pathlib import Path
from src.storage.file_writer import write_json

output_path = Path("output/naver_shopping") / f"phase1_{keyword}_{date_str}.json"
write_json([item.model_dump() for item in items], output_path)
```

---

### `src/crawlers/naver_shopping_phase1.py` (crawler/controller, request-response)

**Analog:** `src/crawlers/_base.py` (상속 대상)
**패턴 출처:** CONTEXT.md D-01, D-02, D-03, D-12; RESEARCH.md Pattern 1, Pattern 2, Pattern 5

**imports 패턴:**
```python
from __future__ import annotations

import asyncio
import logging
from typing import Any

from playwright.async_api import async_playwright

from src.crawlers._base import BaseCrawler

logger = logging.getLogger(__name__)
```

**클래스 골격 패턴 (Phase 2 쉘):**
```python
class NaverShoppingPhase1(BaseCrawler):
    """네이버 쇼핑 크롤러 — Phase 2에서 로직 구현 예정."""

    def __init__(self, keyword: str, headless: bool = False) -> None:
        super().__init__(headless=headless)
        self.keyword = keyword

    def get_site_name(self) -> str:
        return "naver_shopping"

    async def crawl(self) -> list[dict[str, Any]]:
        """쇼핑 상품 크롤링. Phase 2에서 실제 로직 구현."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await self._create_context(browser)
            page = await context.new_page()
            await page.goto("https://shopping.naver.com/")
            # Phase 2에서 구현: 검색, 스크롤, 상품 추출
            await browser.close()
        return []
```

**`__main__` 블록 패턴 (D-12: input() 프롬프트):**
```python
if __name__ == "__main__":
    keyword = input("검색 키워드를 입력하세요: ")
    crawler = NaverShoppingPhase1(keyword=keyword)
    asyncio.run(crawler.crawl())
```

**테스트 패턴 (asyncio_mode="auto" — asyncio.run() 없이):**
```python
# tests/crawlers/test_phase1_smoke.py
async def test_smoke_naver_shopping():
    crawler = NaverShoppingPhase1(keyword="테스트")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await crawler._create_context(browser)
        page = await context.new_page()
        await page.goto("https://shopping.naver.com/")
        webdriver_value = await page.evaluate("() => navigator.webdriver")
        assert webdriver_value is None, f"webdriver 패치 실패: {webdriver_value}"
        await browser.close()
```

---

## Shared Patterns

### 1. import 순서 및 `from __future__ import annotations`
**출처:** `src/crawlers/_base.py` lines 1-7
**적용 대상:** 모든 Python 파일

```python
from __future__ import annotations  # 타입 힌트 지연 평가 — 모든 파일 첫 줄

import logging                       # stdlib 먼저
from abc import ABC, abstractmethod
from typing import Any

# 서드파티
from playwright.async_api import Browser, BrowserContext

# 프로젝트 내부
from src.config import NAVER_LOCALE, NAVER_TIMEZONE, USER_AGENT
```

### 2. logging 패턴
**출처:** `src/crawlers/_base.py` line 7
**적용 대상:** 모든 크롤러, 유틸리티 모듈

```python
logger = logging.getLogger(__name__)
```

### 3. `encoding="utf-8"` 명시 패턴
**출처:** CONTEXT.md D-11
**적용 대상:** `src/storage/file_writer.py`의 모든 파일 쓰기 지점

```python
with path.open("w", encoding="utf-8") as f:
    ...
```

### 4. `pathlib.Path.mkdir(parents=True, exist_ok=True)` 패턴
**출처:** CONTEXT.md D-11
**적용 대상:** `src/storage/file_writer.py`의 모든 저장 함수

```python
path.parent.mkdir(parents=True, exist_ok=True)
```

### 5. Pydantic `.model_dump()` 직렬화 패턴
**출처:** RESEARCH.md Anti-Patterns
**적용 대상:** 크롤러에서 file_writer 호출 시

```python
# Pydantic 모델 검증 후 dict 변환
items_raw = [ShoppingItem(**raw).model_dump() for raw in raw_data]
write_json(items_raw, output_path)
```

### 6. pytest-asyncio 테스트 패턴
**출처:** `pyproject.toml` (`asyncio_mode = "auto"`)
**적용 대상:** `tests/` 하위 모든 async 테스트

```python
# pyproject.toml: asyncio_mode = "auto" → async def test_*() 그대로 작성
async def test_something():
    ...  # asyncio.run() 호출 불필요
```

---

## No Analog Found

코드베이스에 직접 유사 파일이 없는 항목 (RESEARCH.md 패턴을 primary source로 사용):

| 파일 | Role | Data Flow | 이유 |
|------|------|-----------|------|
| `src/config.py` | config | — | 프로젝트에 상수 모듈 미존재 |
| `src/utils/human.py` | utility | transform | 유틸리티 모듈 없음 (utils/__init__.py만 존재) |
| `src/utils/content_validator.py` | utility | transform | 유틸리티 모듈 없음 |
| `src/models/shopping.py` | model | CRUD | Pydantic 모델 미존재 (models/__init__.py만 존재) |
| `src/models/blog.py` | model | CRUD | Pydantic 모델 미존재 |
| `src/storage/file_writer.py` | utility | file-I/O | 저장 어댑터 미존재 (storage/__init__.py만 존재) |

---

## 중요 제약사항 (Planner 참고)

### 잔재 코드 제거 (하네스 원칙)
`src/crawlers/_base.py` 수정 시 아래 상수를 반드시 제거:
- `RETRY_LIMIT = 3` — grep 결과 정의 외 호출처 0회
- `DEFAULT_TIMEOUT_MS = 30_000` — grep 결과 정의 외 호출처 0회

### ARCHITECTURE.md 동기화 의무
파일 추가/수정과 동일 커밋에서 ARCHITECTURE.md 갱신 필수 (CLAUDE.md 하네스 원칙 3).
현재 ARCHITECTURE.md 존재 여부 확인 후 없으면 신규 작성.

### Generator/Evaluator 분리
`.claude/agents/generator.md`, `.claude/agents/evaluator.md` 이미 존재 — 재사용.
구현(generator) → 테스트 실행 → 검증(evaluator) 순서 준수.

---

## Metadata

**Analog search scope:** `/Users/ny/Documents/programs/product-miner/src/`, `tests/`, `pyproject.toml`
**Files scanned:** `src/crawlers/_base.py`, `src/__init__.py`, `src/crawlers/__init__.py`, `src/models/__init__.py`, `src/storage/__init__.py`, `src/utils/__init__.py`, `tests/__init__.py`, `tests/crawlers/__init__.py`, `pyproject.toml`, `.claude/agents/generator.md`, `.claude/agents/evaluator.md`
**Pattern extraction date:** 2026-05-17
