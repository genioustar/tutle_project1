# Phase 1: 공통 인프라 - Research

**Researched:** 2026-05-17
**Domain:** Python Playwright (async) + Pydantic v2 + 봇 탐지 우회 + 파일 I/O
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** `naver_shopping_phase1.py`는 Phase 2 크롤러 쉘로 작성 — `async crawl()`, `get_site_name()` 메서드 포함.
- **D-02:** 모든 크롤러는 `BaseCrawler`를 상속 사용 — `_base.py` 수정 필요.
- **D-03:** `async def crawl()` 인터페이스 유지 — `asyncio_mode = "auto"` 설정됨, `asyncio.run(crawler.crawl())`으로 실행.
- **D-04b:** `navigator.webdriver` 패치는 `context.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")` 로 BrowserContext 생성 시 1회만 등록. 반환값은 `undefined` (not `false`).
- **D-05:** 패치 로직은 `BaseCrawler._create_context(browser)` 메서드에 통합 — context 생성 + locale/timezone/UA 설정 + webdriver 패치를 한 곳에서 처리. 별도 `_patch_webdriver()` 메서드 불필요.
- **D-06:** ShoppingItem (uid, product_name, page_url, review_count, price), BlogPost (uid, author, is_ad, title, url) — Phase 1에서 전체 필드 선제 정의.
- **D-07:** 독립 모델 구조 — ShoppingItem(BaseModel), BlogPost(BaseModel) 각각 독립.
- **D-08:** `src/config.py` 상수: `SCROLL_COUNT=10`, `REVIEW_SCROLL_COUNT=100`, `MIN_DELAY_SEC`, `MAX_DELAY_SEC`.
- **D-09:** 딜레이 범위 고정: 클릭 300~800ms, 스크롤 800~2000ms, 항목 이동 2000~5000ms. 함수: `click_delay()`, `scroll_delay()`, `move_delay()` 각각 `float` 반환.
- **D-10:** content_validator 위치: `src/utils/content_validator.py`. 깨짐 기준: 콘텐츠 < 200자 OR U+FFFD 존재 OR 한글 < 10자.
- **D-11:** `src/storage/file_writer.py`: `encoding="utf-8"` 명시, 출력 디렉토리 자동 생성.
- **D-12:** 실행 방식: `input()` 프롬프트. argparse/click 없음.
- **D-13:** uid: 순번(1, 2, 3...) — 정수형.
- **D-14:** `BaseCrawler.headless` 기본값 `False` — Naver 봇 탐지 회피.
- **브라우저 라이브러리:** 표준 `playwright` Python (MCP 아님). Python 스크립트에서 직접 API 호출.

### Claude's Discretion

- `_base.py`의 `RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS` 상수 유지 여부 — 호출처 grep 후 미사용 시 제거.
- Korean User-Agent 문자열 선택 — `_create_context()` 안에서 설정.
- `naver_shopping_phase1.py`의 `__main__` 블록 구조.
- BrowserContext UA 값 — 최신 Chrome/Windows 한국어 UA 사용.

### Deferred Ideas (OUT OF SCOPE)

없음 — 논의가 Phase 1 범위 내에서 진행됨.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| CMN-01 | `src/config.py`에 `SCROLL_COUNT=10`, `REVIEW_SCROLL_COUNT=100`, `MIN_DELAY_SEC`, `MAX_DELAY_SEC` 상수 정의 | 단순 상수 모듈 — 패턴 명확 |
| CMN-02 | 각 크롤러 스크립트는 직접 실행 후 `input()` 프롬프트에서 키워드 입력 | `__main__` 블록 + `asyncio.run()` 패턴 |
| CMN-03 | 클릭 300~800ms, 스크롤 800~2000ms, 항목 이동 2000~5000ms 랜덤 딜레이 (`src/utils/human.py`) | `random.uniform()` float 반환 — 검증됨 |
| CMN-04 | uid는 크롤링 순서대로 1부터 증가하는 정수 | enumerate(items, start=1) 패턴 |
| CMN-05 | 모든 파일 저장 시 `encoding="utf-8"` 명시 | `open(path, "w", encoding="utf-8")` |
| CMN-06 | Pydantic v2 모델로 수집 데이터 스키마 정의 (`src/models/`) | field_validator mode="before" — Context7 검증됨 |
</phase_requirements>

---

## Summary

Phase 1은 후속 크롤러 Phase(2~5)가 공유하는 공통 기반 레이어를 구축하는 단계다. 핵심은 표준 Playwright Python async API로 실제 브라우저를 제어하고, 네이버 봇 탐지를 `headless=False` + `add_init_script()` 조합으로 우회하며, Pydantic v2로 데이터 무결성을 보장하는 구조를 만드는 것이다.

주요 구현 대상: (1) `src/config.py` 상수 모듈, (2) `src/utils/human.py` 딜레이 함수, (3) `src/utils/content_validator.py` HTML 깨짐 감지, (4) `src/models/shopping.py` + `blog.py` Pydantic 모델, (5) `src/storage/file_writer.py` 파일 저장 어댑터, (6) `src/crawlers/_base.py` 수정 (`headless=False` + `_create_context()`), (7) `src/crawlers/naver_shopping_phase1.py` Phase 2 쉘.

**Primary recommendation:** `BaseCrawler._create_context(browser)` 메서드를 중심으로 모든 Playwright 컨텍스트 설정(locale, timezone_id, user_agent, add_init_script)을 단일 지점에서 처리하라. 이 메서드가 Phase 2~5 전체의 봇 탐지 우회 일관성을 보장한다.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 브라우저 제어 / 봇 탐지 우회 | BaseCrawler (_base.py) | naver_shopping_phase1.py | 모든 크롤러가 공유하는 Playwright 세션 관리 |
| 랜덤 딜레이 생성 | utils/human.py | 각 크롤러 호출 | 단일 책임 — 딜레이 범위 상수는 config.py |
| 데이터 스키마 / 유효성 검증 | models/ (Pydantic v2) | 각 크롤러 (ValidationError 캐치) | 파싱 로직(쉼표 제거 등)도 validator에서 처리 |
| 파일 저장 | storage/file_writer.py | 각 크롤러 호출 | encoding, mkdir 자동화 단일 지점 |
| HTML 깨짐 감지 | utils/content_validator.py | Phase 2/4/5 크롤러 | 200자/U+FFFD/한글<10자 기준 단일 구현 |
| 상수 관리 | config.py | 모든 크롤러 import | 매직 넘버 금지 — 단일 source of truth |

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| playwright | 1.59.0 | async 브라우저 자동화 | pyproject.toml 명시, 최신 stable [VERIFIED: pypi.org] |
| pydantic | 2.13.4 | 데이터 스키마 / 유효성 검증 | pyproject.toml 명시, v2 GA [VERIFIED: pypi.org] |
| pytest | 8.x | 테스트 프레임워크 | pyproject.toml dev 의존성 |
| pytest-asyncio | 0.23.x | async 테스트 지원 | asyncio_mode="auto" 설정됨 [VERIFIED: pyproject.toml] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| asyncio (stdlib) | Python 3.11+ | 이벤트 루프 | `asyncio.run()` 진입점, `asyncio_mode="auto"` 테스트 |
| random (stdlib) | stdlib | 랜덤 딜레이 생성 | human.py에서 `random.uniform()` 사용 |
| re (stdlib) | stdlib | 한글 문자 카운트, 숫자 파싱 | content_validator + Pydantic validator |
| pathlib (stdlib) | stdlib | 파일 경로 처리 | file_writer.py의 `mkdir(parents=True)` |
| json (stdlib) | stdlib | JSON 직렬화 | Pydantic `.model_dump()` 결과 저장 |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| playwright (표준) | playwright-stealth / patchright | stealth는 추가 pip 의존성 — headless=False + add_init_script로 충분 [ASSUMED] |
| field_validator mode="before" | @model_validator(mode="before") | field_validator는 필드별 적용으로 더 세밀한 제어 가능 [VERIFIED: Context7] |
| random.uniform() | asyncio.sleep(random.uniform()) | uniform()은 딜레이 값 생성만, sleep은 크롤러에서 별도 호출 |

**Installation:**
```bash
pip install playwright pydantic
pip install --group dev pytest pytest-asyncio
playwright install chromium
```

> **중요:** `playwright install chromium` 없이는 브라우저 바이너리 미설치 상태. smoke test 전 반드시 실행 필요. [VERIFIED: playwright.dev/python/docs/intro]

---

## Architecture Patterns

### System Architecture Diagram

```
[__main__ 진입점]
        |
        v
[input() 키워드 입력]
        |
        v
[NaverShoppingPhase1 크롤러]
        |
        v
[BaseCrawler._create_context(browser)]
  - p.chromium.launch(headless=False)
  - browser.new_context(locale="ko-KR", timezone_id="Asia/Seoul", user_agent=...)
  - context.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
  - context.new_page()
        |
        v
[page.goto("https://shopping.naver.com/")]
        |
        v
[Phase 2에서 구현: 스크롤 / 상품 추출]
        |
        v
[Pydantic 모델 검증]
  ShoppingItem(uid, product_name, page_url, review_count, price)
  - ValidationError → 스킵 + 경고 로그
        |
        v
[file_writer.write_json()]
  - encoding="utf-8"
  - mkdir(parents=True, exist_ok=True)
        |
        v
[output/naver_shopping/phase1_{키워드}_{YYYYMMDD}.json]
```

### Recommended Project Structure

```
src/
├── config.py                    # SCROLL_COUNT, REVIEW_SCROLL_COUNT, MIN/MAX_DELAY_SEC 등
├── crawlers/
│   ├── __init__.py
│   ├── _base.py                 # BaseCrawler(ABC) — headless=False, _create_context()
│   └── naver_shopping_phase1.py # Phase 2 쉘: crawl(), get_site_name(), __main__
├── models/
│   ├── __init__.py
│   ├── shopping.py              # ShoppingItem(BaseModel)
│   └── blog.py                  # BlogPost(BaseModel)
├── storage/
│   ├── __init__.py
│   └── file_writer.py           # write_json(), write_html(), write_md()
└── utils/
    ├── __init__.py
    ├── human.py                  # click_delay(), scroll_delay(), move_delay()
    └── content_validator.py     # is_content_broken(html: str) -> bool
tests/
├── __init__.py
└── crawlers/
    ├── __init__.py
    └── test_phase1_smoke.py      # smoke test (실제 브라우저 접근 포함)
```

### Pattern 1: Playwright async 전체 흐름

**What:** `async with async_playwright()` + `browser.new_context()` + `context.add_init_script()` 순서
**When to use:** 모든 Playwright async 크롤러 진입점

```python
# Source: Context7 /microsoft/playwright-python
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            locale="ko-KR",
            timezone_id="Asia/Seoul",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36",
        )
        await context.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
        )
        page = await context.new_page()
        await page.goto("https://shopping.naver.com/")
        # ...
        await browser.close()

asyncio.run(main())
```

### Pattern 2: BaseCrawler._create_context() 구현

**What:** `headless`, UA, locale, timezone, webdriver 패치를 단일 메서드에 통합
**When to use:** 모든 하위 크롤러가 `await self._create_context(browser)` 호출

```python
# Source: CONTEXT.md D-04b, D-05, D-14 확정 결정
from playwright.async_api import Browser, BrowserContext
from src.config import USER_AGENT, NAVER_LOCALE, NAVER_TIMEZONE

class BaseCrawler(ABC):
    def __init__(self, headless: bool = False) -> None:
        self.headless = headless

    async def _create_context(self, browser: Browser) -> BrowserContext:
        context = await browser.new_context(
            locale=NAVER_LOCALE,           # "ko-KR"
            timezone_id=NAVER_TIMEZONE,    # "Asia/Seoul"
            user_agent=USER_AGENT,
        )
        await context.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
        )
        return context
```

### Pattern 3: Pydantic v2 field_validator — 한국 숫자 문자열 파싱

**What:** `"12,900원"` → `12900`, `"1,234개"` → `1234` 변환
**When to use:** ShoppingItem의 price, review_count 필드

```python
# Source: Context7 /pydantic/pydantic — field_validator mode="before"
import re
from typing import Any
from pydantic import BaseModel, field_validator

class ShoppingItem(BaseModel):
    uid: int
    product_name: str
    page_url: str
    review_count: int
    price: int

    @field_validator("price", "review_count", mode="before")
    @classmethod
    def parse_korean_number(cls, value: Any) -> Any:
        if isinstance(value, str):
            digits = re.sub(r"[^\d]", "", value)  # 쉼표·원·개 등 제거
            return int(digits) if digits else 0
        return value
```

### Pattern 4: 한글 문자 카운트 (content_validator)

**What:** `re.findall(r'[가-힣]', text)` — 완성형 한글 범위만 매칭
**When to use:** HTML 깨짐 판단 (한글 < 10자 기준)

```python
# Source: [ASSUMED] Python re 공식 문서 기반
import re

HANGUL_PATTERN = re.compile(r"[가-힣]")
MIN_CONTENT_LENGTH = 200
MIN_HANGUL_COUNT = 10
REPLACEMENT_CHAR = "�"

def is_content_broken(html: str) -> bool:
    if len(html) < MIN_CONTENT_LENGTH:
        return True
    if REPLACEMENT_CHAR in html:
        return True
    if len(HANGUL_PATTERN.findall(html)) < MIN_HANGUL_COUNT:
        return True
    return False
```

### Pattern 5: asyncio.run() + pytest-asyncio 공존

**What:** `asyncio_mode = "auto"` 설정 시 테스트는 async def test_*() 그대로, `__main__` 블록은 `asyncio.run()`

```python
# pyproject.toml에 asyncio_mode = "auto" 설정됨 [VERIFIED: pyproject.toml]

# __main__ 블록 (크롤러 직접 실행)
if __name__ == "__main__":
    import asyncio
    keyword = input("검색 키워드를 입력하세요: ")
    crawler = NaverShoppingPhase1(keyword=keyword)
    asyncio.run(crawler.crawl())

# 테스트 (asyncio_mode="auto" → asyncio.run() 불필요)
async def test_smoke():
    crawler = NaverShoppingPhase1(keyword="테스트")
    # ...
```

### Anti-Patterns to Avoid

- **`headless=True`로 실행:** 네이버는 headless Chrome을 CDP 신호로 감지. Phase 1 성공 기준 1번 직결.
- **`navigator.webdriver = false` 반환:** `false`(boolean) 반환은 일부 봇 탐지기가 역으로 감지. 반드시 `undefined` 반환.
- **`add_init_script` 없이 `page.evaluate`로 패치:** `evaluate`는 페이지 로드 후 실행 — 초기 스크립트 실행 전 이미 감지됨. `add_init_script`는 모든 스크립트보다 먼저 실행.
- **매직 넘버 직접 사용:** `await asyncio.sleep(0.5)` 대신 `await asyncio.sleep(click_delay())`, `config.SCROLL_COUNT` 참조.
- **Pydantic `model_dump()` 없이 dict 직접 구성:** 모델 검증 우회 → 타입 불일치 런타임 오류.
- **`RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS` 잔재 유지:** Phase 1 구현 후 호출처 grep → 0회면 즉시 제거 (CLAUDE.md 하네스 원칙).

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 숫자 파싱 (`"12,900원"`) | 직접 strip/replace 코드 중복 | `ShoppingItem.parse_korean_number` (field_validator) | 모델 레벨에서 한 번만 처리 — 중복 제거 |
| HTML 깨짐 감지 | 크롤러마다 inline 조건문 | `content_validator.is_content_broken()` | Phase 2/4/5에서 동일 기준 재사용 |
| 딜레이 생성 | 크롤러마다 `random.uniform(0.3, 0.8)` 리터럴 | `human.click_delay()` 등 | 매직 넘버 금지 + 범위 단일 관리 |
| 파일 저장 | 각 크롤러에서 `open() + json.dump()` | `file_writer.write_json()` | encoding, mkdir 보장 + 테스트 가능 |
| BrowserContext 설정 | 각 크롤러에서 중복 | `BaseCrawler._create_context()` | UA, locale, webdriver 패치 일관성 |

**Key insight:** 공통 인프라의 가치는 Phase 2~5에서 "같은 실수를 반복하지 않는 것"에 있다. 각 유틸리티는 단 하나의 책임을 갖고, 모든 크롤러가 그 단일 구현을 신뢰해야 한다.

---

## Common Pitfalls

### Pitfall 1: webdriver 패치 타이밍 오류
**What goes wrong:** `add_init_script` 대신 `page.evaluate()`로 패치 시, 페이지 JS 실행 후 패치 적용 → 네이버가 초기 로드 시 `webdriver=true` 감지.
**Why it happens:** `evaluate()`는 DOM 로드 후 실행. `add_init_script`는 페이지 스크립트보다 먼저 실행됨.
**How to avoid:** 반드시 `context.add_init_script()` 사용. `page.evaluate()`는 사용 금지.
**Warning signs:** 검색 결과 0개, 갑작스러운 CAPTCHA 페이지 리디렉션.

### Pitfall 2: `headless=True` 탐지
**What goes wrong:** headless 모드에서 Chrome은 CDP 통신, WebGL 핑거프린트, plugins 배열 비어있음 등 복합 신호 노출.
**Why it happens:** 네이버 봇 탐지 시스템이 headless 특유 신호를 복합적으로 탐지. [CITED: securityboulevard.com 2025]
**How to avoid:** `BaseCrawler(headless=False)` — D-14 확정.
**Warning signs:** 브라우저는 열리지만 검색 결과 페이지 대신 다른 페이지 렌더링.

### Pitfall 3: Pydantic v2 `field_validator` classmethod 누락
**What goes wrong:** `@field_validator`에 `@classmethod`를 같이 쓰지 않으면 v2에서 ValidationError 발생.
**Why it happens:** Pydantic v2는 validator를 classmethod로 요구.
**How to avoid:** 항상 `@field_validator(...) @classmethod def validate_*(cls, value)` 순서 준수. [VERIFIED: Context7 /pydantic/pydantic]
**Warning signs:** `TypeError: classmethod descriptor not callable` 또는 `PydanticUserError`.

### Pitfall 4: `playwright install chromium` 미실행
**What goes wrong:** `pip install playwright`만으로는 브라우저 바이너리 미설치. `playwright._impl._api_types.Error: Executable doesn't exist`.
**Why it happens:** playwright Python은 바이너리를 별도 설치 필요.
**How to avoid:** 환경 구성 시 `pip install playwright && playwright install chromium` 쌍으로 실행. [CITED: playwright.dev/python/docs/intro]
**Warning signs:** import는 성공하지만 `p.chromium.launch()` 시 오류.

### Pitfall 5: `RETRY_LIMIT` / `DEFAULT_TIMEOUT_MS` 잔재
**What goes wrong:** 현재 `_base.py`에 `RETRY_LIMIT=3`, `DEFAULT_TIMEOUT_MS=30_000`이 정의되어 있으나, 현재 코드에서 호출처 없음. Phase 1 수정 후에도 남아있으면 죽은 코드.
**Why it happens:** ARCHITECTURE.md에 문서화되어 있어 "있어야 할 것 같은" 착각 발생.
**How to avoid:** `_base.py` 수정 시 `grep -rn "RETRY_LIMIT" --include="*.py"` 실행. 호출처 0회 확인 후 제거. [CLAUDE.md 하네스 원칙 2]
**Warning signs:** 구현 후 grep 검사를 생략하면 발견 불가.

### Pitfall 6: asyncio.run() + asyncio_mode="auto" 충돌
**What goes wrong:** 테스트 파일에서 `asyncio.run()`을 직접 호출하면 이미 실행 중인 이벤트 루프 오류.
**Why it happens:** `asyncio_mode = "auto"` 설정 시 pytest-asyncio가 이벤트 루프를 관리.
**How to avoid:** 테스트는 `async def test_*()`로 작성. `asyncio.run()`은 `__main__` 블록에서만 사용.
**Warning signs:** `RuntimeError: This event loop is already running`.

### Pitfall 7: 한글 카운트 범위 오류
**What goes wrong:** `[가-힣]` 대신 `[ㄱ-ㅎ가-힣]`처럼 자음/모음 단독 문자 포함 시 깨진 텍스트도 통과.
**Why it happens:** 완성형 한글(가-힣)과 자모(ㄱ-ㅎ, ㅏ-ㅣ)의 유니코드 범위 차이.
**How to avoid:** `re.compile(r"[가-힣]")` — 완성형 한글만 카운트. [ASSUMED: Python re 표준 범위]
**Warning signs:** 깨진 HTML에서 `is_content_broken()` = False 반환.

---

## Code Examples

### 전체 BaseCrawler 수정안

```python
# Source: CONTEXT.md D-02, D-04b, D-05, D-14 확정 결정
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from playwright.async_api import Browser, BrowserContext, async_playwright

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

### config.py

```python
# Source: CONTEXT.md D-08, D-09 확정 결정
SCROLL_COUNT: int = 10
REVIEW_SCROLL_COUNT: int = 100
MIN_DELAY_SEC: float = 0.3   # 클릭 딜레이 하한 (300ms)
MAX_DELAY_SEC: float = 5.0   # 항목 이동 딜레이 상한 (5000ms)

USER_AGENT: str = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/147.0.0.0 Safari/537.36"
)
NAVER_LOCALE: str = "ko-KR"
NAVER_TIMEZONE: str = "Asia/Seoul"
```

### human.py

```python
# Source: CONTEXT.md D-09 확정 결정
import random

def click_delay() -> float:
    """클릭 후 대기 시간 (300~800ms)."""
    return random.uniform(0.3, 0.8)

def scroll_delay() -> float:
    """스크롤 후 대기 시간 (800~2000ms)."""
    return random.uniform(0.8, 2.0)

def move_delay() -> float:
    """항목 간 이동 대기 시간 (2000~5000ms)."""
    return random.uniform(2.0, 5.0)
```

### ShoppingItem 모델 (Pydantic v2)

```python
# Source: Context7 /pydantic/pydantic + CONTEXT.md D-06
import re
from typing import Any
from pydantic import BaseModel, field_validator

class ShoppingItem(BaseModel):
    uid: int
    product_name: str
    page_url: str
    review_count: int
    price: int

    @field_validator("price", "review_count", mode="before")
    @classmethod
    def parse_korean_number(cls, value: Any) -> Any:
        if isinstance(value, str):
            digits = re.sub(r"[^\d]", "", value)
            return int(digits) if digits else 0
        return value
```

### file_writer.py

```python
# Source: CONTEXT.md D-11 확정 결정
import json
from pathlib import Path

def write_json(data: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def write_html(html: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write(html)

def write_md(content: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write(content)
```

### webdriver 검증 코드 (smoke test용)

```python
# Source: Context7 /microsoft/playwright-python — Page.evaluate()
webdriver_value = await page.evaluate("() => navigator.webdriver")
assert webdriver_value is None, f"webdriver 패치 실패: {webdriver_value}"
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `navigator.webdriver = false` 패치 | `undefined` 반환 | 2024-2025 | `false`는 봇 탐지기가 역으로 의심. `undefined`가 일반 Chrome 동작과 동일 |
| Pydantic v1 `@validator` | Pydantic v2 `@field_validator` + `@classmethod` | Pydantic v2 GA 2023 | `@validator`는 deprecated — v2에서 `@field_validator` 필수 [VERIFIED: Context7] |
| Playwright MCP (`mcp__playwright__*`) | 표준 `playwright` Python API | history.md 2026-05-17 | MCP는 LLM 전용, Python 스크립트에서 직접 API 호출 필요 |
| `BaseCrawler(headless=True)` | `BaseCrawler(headless=False)` | history.md 2026-05-17 | 네이버 봇 탐지 회피 |

**Deprecated/outdated:**
- `_patch_webdriver()` 별도 메서드: `_create_context()`에 통합됨 (SUPERSEDED, history.md)
- `browser_evaluate` 로 navigate 전마다 webdriver 주입: `add_init_script` 1회 등록으로 대체

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Chrome 147.0.0.0 UA가 2026-05 기준 네이버에서 차단 없이 동작 | Standard Stack / Code Examples | 다른 버전 UA 필요 — smoke test로 즉시 검증 가능 |
| A2 | `headless=False` + `add_init_script(undefined)` 조합이 네이버 봇 탐지 통과 | Common Pitfalls | 통과 실패 시 playwright-stealth 또는 patchright 추가 필요 |
| A3 | `[가-힣]` 정규식이 완성형 한글만 매칭 (자모 단독 제외) | Code Examples | 잘못된 콘텐츠 통과 허용 — 단위 테스트로 검증 가능 |
| A4 | `RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS`가 현재 `_base.py` 외 어디서도 호출되지 않음 | Common Pitfalls | 실제 사용 중이면 제거 시 런타임 오류 — grep 검증으로 확인 필수 |

---

## Open Questions (RESOLVED)

1. **`RETRY_LIMIT` / `DEFAULT_TIMEOUT_MS` 제거 여부**
   - **RESOLVED**: Plan 03 Task 1에서 grep 확인 후 제거. `_base.py` 수정 커밋에 동시 포함.

2. **Chrome UA 최신 버전 (147 vs 135)**
   - **RESOLVED**: Chrome 147.0.0.0 사용 확정. smoke test 통과로 최종 검증.

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.11+ | 전체 | ✓ | 3.14.3 | — |
| playwright (pip) | BaseCrawler, 크롤러 | ✗ | — | 없음 — 설치 필수 |
| pydantic (pip) | 모델 | ✗ | — | 없음 — 설치 필수 |
| pytest (pip) | 테스트 | ✗ | — | 없음 (dev 의존성) |
| pytest-asyncio (pip) | async 테스트 | ✗ | — | 없음 (dev 의존성) |
| Chromium 바이너리 | playwright 실행 | ✗ | — | 없음 — `playwright install chromium` 필수 |
| 가상환경 (.venv) | 의존성 격리 | ✗ | — | 시스템 pip 설치 가능하나 venv 권장 |

**Missing dependencies with no fallback (실행 차단):**
- `playwright` pip 패키지 미설치
- Chromium 바이너리 미설치 (`playwright install chromium` 미실행)
- `pydantic` pip 패키지 미설치

**Wave 0 설치 명령 (구현 전 반드시 실행):**
```bash
python3 -m venv .venv
source .venv/bin/activate  # macOS/Linux
pip install -e ".[dev]"
playwright install chromium
```

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest + pytest-asyncio |
| Config file | `pyproject.toml` (`asyncio_mode = "auto"`, `testpaths = ["tests"]`) |
| Quick run command | `python -m pytest tests/ -v -x` |
| Full suite command | `python -m pytest tests/ -v` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CMN-01 | config.py 상수 import 가능, 값 일치 | unit | `pytest tests/test_config.py -x` | ❌ Wave 0 |
| CMN-03 | click_delay() 300~800ms 범위 검증 | unit | `pytest tests/test_human.py -x` | ❌ Wave 0 |
| CMN-03 | scroll_delay() 800~2000ms 범위 검증 | unit | `pytest tests/test_human.py -x` | ❌ Wave 0 |
| CMN-03 | move_delay() 2000~5000ms 범위 검증 | unit | `pytest tests/test_human.py -x` | ❌ Wave 0 |
| CMN-06 | ShoppingItem("12,900원") → price=12900 | unit | `pytest tests/test_models.py -x` | ❌ Wave 0 |
| CMN-06 | ShoppingItem(url 없음) → ValidationError | unit | `pytest tests/test_models.py -x` | ❌ Wave 0 |
| CMN-06 | ShoppingItem(price 음수) → 동작 확인 | unit | `pytest tests/test_models.py -x` | ❌ Wave 0 |
| CMN-05 | write_json() encoding="utf-8" 검증 | unit | `pytest tests/test_file_writer.py -x` | ❌ Wave 0 |
| CMN-05 | mkdir(parents=True) 자동 생성 검증 | unit | `pytest tests/test_file_writer.py -x` | ❌ Wave 0 |
| CMN-01 | is_content_broken(): < 200자 케이스 | unit | `pytest tests/test_content_validator.py -x` | ❌ Wave 0 |
| CMN-01 | is_content_broken(): U+FFFD 포함 케이스 | unit | `pytest tests/test_content_validator.py -x` | ❌ Wave 0 |
| CMN-01 | is_content_broken(): 한글 < 10자 케이스 | unit | `pytest tests/test_content_validator.py -x` | ❌ Wave 0 |
| ROADMAP SC1 | naver_shopping_phase1.py 실행 → 브라우저 열기 + shopping.naver.com 접근 | smoke (실제 네트워크) | `pytest tests/crawlers/test_phase1_smoke.py -x -s` | ❌ Wave 0 |
| ROADMAP SC1 | page.evaluate("()=>navigator.webdriver") === undefined | smoke | 위와 동일 | ❌ Wave 0 |

### webdriver 패치 검증 방법

```python
# smoke test에서 webdriver 패치 확인
async def test_webdriver_patch():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        crawler = NaverShoppingPhase1(keyword="테스트")
        context = await crawler._create_context(browser)
        page = await context.new_page()
        await page.goto("https://shopping.naver.com/")
        webdriver_value = await page.evaluate("() => navigator.webdriver")
        assert webdriver_value is None, f"webdriver 패치 실패: {webdriver_value}"
        await browser.close()
```

### Sampling Rate

- **Per task commit:** `python -m pytest tests/ -v -x --ignore=tests/crawlers`  (smoke 제외 단위 테스트)
- **Per wave merge:** `python -m pytest tests/ -v` (smoke 포함 전체)
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps

- [ ] `tests/test_config.py` — CMN-01 상수 검증
- [ ] `tests/test_human.py` — CMN-03 딜레이 범위 검증 (100회 샘플링)
- [ ] `tests/test_models.py` — CMN-06 ShoppingItem, BlogPost ValidationError 케이스
- [ ] `tests/test_file_writer.py` — CMN-05 encoding, mkdir 검증
- [ ] `tests/test_content_validator.py` — 깨짐 기준 3가지 케이스
- [ ] `tests/crawlers/test_phase1_smoke.py` — 실제 브라우저 + 네이버 접근 smoke test
- [ ] 가상환경 + `playwright install chromium` — 의존성 설치

---

## Project Constraints (from CLAUDE.md)

### 프로젝트 CLAUDE.md (`.claude/CLAUDE.md`) 필수 지침

1. **ARCHITECTURE.md 동기화:** 파일 추가·삭제·시그니처 변경 시 동일 커밋에서 `ARCHITECTURE.md` 갱신 필수.
2. **잔재 코드 금지:** `RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS` 등 호출처 0회 상수는 제거. 주석 처리 금지.
3. **Generator/Evaluator 분리:** `.claude/agents/generator.md` + `evaluator.md` 이미 존재. 구현 시 generator → evaluator 순서 준수.
4. **history.md 업데이트:** SUPERSEDED 결정(D-04, D-04b 등)이 이미 기록됨. 새 결정 변경 시 추가 기록.
5. **매직 넘버 금지:** 모든 딜레이·횟수·크기 상수는 `config.py` 경유.
6. **타입 힌트:** `Any` 금지 (단, Pydantic `field_validator` `value: Any`는 허용 — 입력 전처리 목적).
7. **한국어 주석 및 커밋 메시지.**

### 글로벌 CLAUDE.md (`~/.claude/CLAUDE.md`) 관련 지침

- 응답은 한국어로.
- 코드 작성 전 계획 먼저.
- Generator(sonnet) + Evaluator(opus) 분리 워크플로우.

---

## Sources

### Primary (HIGH confidence)
- Context7 `/microsoft/playwright-python` — async_playwright, BrowserType.launch(), Browser.new_context(locale, timezone_id, user_agent), Page.evaluate(), add_locator_handler 패턴
- Context7 `/pydantic/pydantic` — field_validator mode="before", @classmethod, ValidationError, BaseModel
- `pyproject.toml` (프로젝트 파일) — playwright>=1.49.0, pydantic>=2.0.0, asyncio_mode="auto", testpaths=["tests"]
- `.planning/phases/01-공통-인프라/01-CONTEXT.md` — D-01~D-14 확정 결정사항 전체

### Secondary (MEDIUM confidence)
- [pypi.org/project/playwright/](https://pypi.org/project/playwright/) — 최신 버전 1.59.0 (2026-04-29)
- [pypi.org/project/pydantic/](https://pypi.org/project/pydantic/) — 최신 버전 2.13.4 (2026-05-06)
- [geekflare.com — Latest Browser User Agents (2026)](https://geekflare.com/guides/latest-browser-user-agents/) — Chrome 147.0.0.0 Windows UA
- [playwright.dev/python/docs/intro](https://playwright.dev/python/docs/intro) — `playwright install chromium` 필수

### Tertiary (LOW confidence)
- [securityboulevard.com 2025 — Playwright headless detection](https://securityboulevard.com/2025/03/how-to-detect-headless-chrome-bots-instrumented-with-playwright/) — headless CDP 탐지 메커니즘

---

## Metadata

**Confidence breakdown:**
- Standard Stack: HIGH — pyproject.toml 버전 확인, PyPI 최신 버전 검증
- Architecture: HIGH — CONTEXT.md 확정 결정사항 기반
- Pitfalls: HIGH (webdriver 타이밍, headless 탐지) / MEDIUM (한글 범위, asyncio 충돌)
- Test Strategy: HIGH — pyproject.toml asyncio_mode 확인, 요구사항 1:1 매핑

**Research date:** 2026-05-17
**Valid until:** 2026-06-17 (Playwright, Pydantic 버전은 30일 유효 — 네이버 봇 탐지 변경 시 즉시 무효)
