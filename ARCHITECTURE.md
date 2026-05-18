# ARCHITECTURE — product-miner

**최종 업데이트:** 2026-05-18 (Phase 1 공통 인프라 — Plan 04)

---

## 프로젝트 개요

Playwright Python async API를 사용해 사람처럼 동작하는 네이버 쇼핑·블로그 크롤러.
headless=False + navigator.webdriver 패치로 봇 탐지를 우회한다.

---

## 디렉토리 구조

```
product-miner/
├── .claude/
│   ├── CLAUDE.md                      # 프로젝트 개발 규칙
│   └── agents/
│       ├── generator.md               # 구현 담당 agent (sonnet)
│       └── evaluator.md               # 검증 담당 agent (opus)
├── src/
│   ├── __init__.py
│   ├── config.py                      # 크롤러 공통 상수
│   ├── crawlers/
│   │   ├── __init__.py
│   │   ├── _base.py                   # BaseCrawler(ABC) — 공통 베이스
│   │   └── naver_shopping_phase1.py   # NaverShoppingPhase1Crawler — Phase 2 쉘
│   ├── models/
│   │   ├── __init__.py
│   │   ├── shopping.py                # ShoppingItem Pydantic v2
│   │   └── blog.py                    # BlogPost Pydantic v2
│   ├── storage/
│   │   ├── __init__.py
│   │   └── file_writer.py             # 파일 저장 어댑터
│   └── utils/
│       ├── __init__.py
│       ├── human.py                   # 랜덤 딜레이 생성
│       └── content_validator.py       # HTML 깨짐 감지
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_human.py
│   ├── test_content_validator.py
│   ├── test_models.py
│   ├── test_file_writer.py
│   ├── test_base_crawler.py
│   └── crawlers/
│       ├── __init__.py
│       ├── test_phase1_smoke.py       # Phase 1 실제 브라우저 smoke test (로컬 전용)
│       └── test_phase2_smoke.py       # Phase 2 smoke test 스텁 (Wave 1 완료 후 활성화)
├── output/                            # 크롤링 결과 저장 (gitignore)
├── logs/                              # 실행 로그 (gitignore)
├── pyproject.toml
├── ARCHITECTURE.md
└── history.md
```

---

## 모듈별 역할

### src/config.py

크롤러 전체에서 사용하는 상수. 매직 넘버 금지 원칙의 단일 source of truth.

| 상수 | 타입 | 값 | 용도 |
|------|------|-----|------|
| SCROLL_COUNT | int | 10 | 쇼핑 1차 무한스크롤 횟수 |
| SCROLL_PIXELS | int | 800 | page.mouse.wheel(0, SCROLL_PIXELS) 스크롤 이동 픽셀 |
| REVIEW_SCROLL_COUNT | int | 100 | 리뷰 스크롤 횟수 |
| MIN_DELAY_SEC | float | 0.3 | 딜레이 하한 참조용 |
| MAX_DELAY_SEC | float | 5.0 | 딜레이 상한 참조용 |
| USER_AGENT | str | Chrome/147 Windows | Playwright BrowserContext UA |
| NAVER_LOCALE | str | "ko-KR" | BrowserContext locale |
| NAVER_TIMEZONE | str | "Asia/Seoul" | BrowserContext timezone_id |

---

### src/crawlers/naver_shopping_phase1.py

**NaverShoppingPhase1Crawler(BaseCrawler)** — 네이버 쇼핑 크롤러 Phase 2 쉘.

```python
class NaverShoppingPhase1Crawler(BaseCrawler):
    def __init__(self, keyword: str = "", headless: bool = False) -> None
    def get_site_name(self) -> str  # → "naver_shopping"
    async def crawl(self) -> list[dict[str, Any]]  # Phase 1: goto만 수행, 빈 리스트 반환
```

`crawl()`: `async_playwright → chromium.launch → _create_context → new_page → goto("https://shopping.naver.com/") → close → return []`
Phase 2에서 검색어 입력·무한스크롤·상품 카드 추출 구현 예정.

`__main__` 블록: `input("검색 키워드를 입력하세요: ")` → `asyncio.run(crawl())`

---

### tests/crawlers/test_phase1_smoke.py

Phase 1 실제 브라우저 smoke test. CI에서는 `--ignore=tests/crawlers`로 제외, 로컬에서만 실행.

| 테스트 | 검증 내용 |
|--------|-----------|
| test_webdriver_patch_on_naver_shopping | navigator.webdriver가 None(JS undefined)인지 확인 |
| test_naver_shopping_page_loads | shopping.naver.com URL 정상 접근 및 selector 존재 확인 |
| test_crawl_returns_empty_list_in_phase1 | get_site_name(), keyword 속성 타입 검증 |

---

### src/crawlers/_base.py

**BaseCrawler(ABC)** — 모든 크롤러의 공통 베이스.

```python
class BaseCrawler(ABC):
    def __init__(self, headless: bool = False) -> None
    async def _create_context(self, browser: Browser) -> BrowserContext
    async def crawl(self) -> list[dict[str, Any]]  # abstractmethod
    def get_site_name(self) -> str                  # abstractmethod
```

`_create_context(browser)`: locale="ko-KR", timezone_id="Asia/Seoul", user_agent=USER_AGENT 설정 후
`add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")` 등록.
이 메서드가 Phase 2~5 전체의 봇 탐지 우회 일관성을 보장한다.

---

### src/models/shopping.py

**ShoppingItem(BaseModel)** — 네이버 쇼핑 상품 스키마.

```python
class ShoppingItem(BaseModel):
    uid: int
    product_name: str
    page_url: str
    review_count: int  # field_validator: "1,234개" → 1234
    price: int         # field_validator: "12,900원" → 12900
```

`parse_korean_number(value: Any)`: `re.sub(r"[^\d]", "", value)` 로 숫자만 추출.
uid 순번(1부터 시작) 부여는 Phase 2 크롤러에서 `enumerate(raw_items, start=1)`로 처리.

---

### src/models/blog.py

**BlogPost(BaseModel)** — 네이버 블로그 포스트 스키마.

```python
class BlogPost(BaseModel):
    uid: int
    author: str
    is_ad: bool
    title: str
    url: str
```

---

### src/utils/human.py

사람처럼 동작하는 랜덤 딜레이 생성.

| 함수 | 반환 범위 | 용도 |
|------|-----------|------|
| click_delay() -> float | 0.3~0.8초 | 클릭 후 대기 |
| scroll_delay() -> float | 0.8~2.0초 | 스크롤 후 대기 |
| move_delay() -> float | 2.0~5.0초 | 항목 간 이동 후 대기 |

사용 패턴: `await asyncio.sleep(click_delay())`

---

### src/utils/content_validator.py

HTML 콘텐츠 깨짐 감지.

```python
def is_content_broken(html: str) -> bool
```

True 반환 조건 (OR):
- `len(html) < 200`
- `"<60533>"`(U+FFFD 대체 문자) 포함
- 완성형 한글(`[가-힣]`) < 10자

Phase 2, 4, 5 크롤러에서 HTML → MD 폴백 판단에 사용.

---

### src/storage/file_writer.py

크롤링 결과 파일 저장 어댑터. 모든 함수가 `encoding="utf-8"` + 디렉토리 자동 생성.

```python
def write_json(data: list[dict], path: Path) -> None
def write_html(html: str, path: Path) -> None
def write_md(content: str, path: Path) -> None
```

---

## 데이터 흐름

```
[__main__ 진입점]
      |
      v
[input() 키워드 입력]
      |
      v
[NaverShoppingPhase1Crawler(keyword=keyword)]  ← Phase 2에서 구현
      |
      v
[BaseCrawler._create_context(browser)]
  p.chromium.launch(headless=False)
  browser.new_context(locale="ko-KR", timezone_id="Asia/Seoul", user_agent=UA)
  context.add_init_script(webdriver → undefined)
      |
      v
[page.goto("https://shopping.naver.com/")] — Phase 2에서 검색/스크롤 구현
      |
      v
[ShoppingItem 검증]
  ValidationError → 스킵 + 경고 로그
      |
      v
[write_json([item.model_dump() for item in items], output_path)]
  output/naver_shopping/phase1_{키워드}_{YYYYMMDD}.json
```

---

## 수정 이력 (Phase 1)

### src/crawlers/_base.py — Plan 03에서 수정

| 변경 | Before | After | 사유 |
|------|--------|-------|------|
| RETRY_LIMIT 제거 | `RETRY_LIMIT = 3` | (삭제) | 호출처 0회 — 하네스 원칙 2 |
| DEFAULT_TIMEOUT_MS 제거 | `DEFAULT_TIMEOUT_MS = 30_000` | (삭제) | 호출처 0회 — 하네스 원칙 2 |
| headless 기본값 | `headless: bool = True` | `headless: bool = False` | 네이버 봇 탐지 회피 (D-14) |
| _create_context 추가 | 없음 | `async def _create_context(browser)` | locale/timezone/UA/webdriver 패치 단일화 (D-05) |
| 독스트링 수정 | "Playwright MCP 세션 관리" | "Playwright BrowserContext 관리" | MCP 아님 — 표준 playwright Python (CONTEXT.md) |

- SUPERSEDED: `_patch_webdriver()` 별도 메서드 → `_create_context()`에 통합 (D-04b)
- SUPERSEDED: navigate 전마다 `browser_evaluate`로 webdriver 주입 → `add_init_script` 1회 등록 (D-04b)

---

## 에이전트 워크플로우

```
Team Lead (opus)
    ├── generator (sonnet) → 구현 + 테스트 실행
    └── evaluator (opus)  → 검증 판정 (PASS/FAIL/FLAG)
```

---

## 의존성

- `playwright>=1.49.0` — 브라우저 자동화 (표준 Playwright Python API)
- `pydantic>=2.0.0` — 데이터 스키마 및 유효성 검증
- `pytest>=8.0.0`, `pytest-asyncio>=0.23.0` — 테스트 (dev)
