# Phase 1: 공통 인프라 - Context

**Gathered:** 2026-05-17
**Updated:** 2026-05-17 (리서치 후 결정 수정)
**Status:** Ready for planning

<domain>
## Phase Boundary

모든 크롤러가 공유하는 기반 레이어를 구현하고, 표준 Playwright Python이 네이버에서 차단 없이 동작함을 확인한다.

> **주의:** "Playwright MCP"는 LLM 전용 프로토콜로 Python 스크립트가 직접 호출 불가. 이 프로젝트는 표준 `playwright` Python 라이브러리를 사용하며, 문서상 `mcp__playwright__*` 표기는 해당 Python API로 매핑한다.

구체적으로: `src/config.py`, `src/models/`, `src/utils/human.py`, `src/storage/file_writer.py`, `src/utils/content_validator.py`를 구현하고, `src/crawlers/naver_shopping_phase1.py`가 실제 브라우저를 열어 `shopping.naver.com`에 접근하는 smoke test를 통과한다.

</domain>

<decisions>
## Implementation Decisions

### 크롤러 구조 설계
- **D-01:** `naver_shopping_phase1.py`는 Phase 2 크롤러 쉘로 작성 — Phase 2에서 그대로 확장되는 형태. minimal stub가 아니라 `async crawl()`, `get_site_name()` 메서드 포함.
- **D-02:** 모든 크롤러는 `BaseCrawler`를 상속 사용 — `_base.py` 수정 필요. (SUPERSEDES STATE.md의 '독립 클래스' 결정)
- **D-03:** `async def crawl()` 인터페이스 유지 — `pyproject.toml`에 `asyncio_mode = "auto"` 설정됨, `asyncio.run(crawler.crawl())`으로 실행.

### webdriver 패치 전략
- **D-04 [SUPERSEDED]:** ~~`navigator.webdriver` 패치를 `browser_evaluate`로 매 `browser_navigate` 직전에 주입~~ → 아래 D-04b로 대체
- **D-04b:** `navigator.webdriver` 패치는 `context.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")` 로 **BrowserContext 생성 시 1회만 등록**. 모든 신규 페이지에 자동 적용. 반환값은 `undefined` (`false` 아님 — 일부 봇 탐지기 역효과 방지).
- **D-05:** 패치 로직은 `BaseCrawler._create_context(browser)` 메서드에 통합 — context 생성 + locale/timezone/UA 설정 + webdriver 패치를 한 곳에서 처리. 별도 `_patch_webdriver()` 메서드 불필요.

### headless 설정
- **D-14:** `BaseCrawler.headless` 기본값 `False` — Naver 봇 탐지 회피. `True`는 CI/CD 환경 필요 시 명시적 전달.

### Pydantic 모델 설계
- **D-06:** Phase 1에서 Phase 2-5에서 사용할 전체 필드를 선제 정의. 후속 Phase에서 모델 수정 불필요.
  - `ShoppingItem(BaseModel)`: `uid: int`, `product_name: str`, `page_url: str`, `review_count: int`, `price: int`
  - `BlogPost(BaseModel)`: `uid: int`, `author: str`, `is_ad: bool`, `title: str`, `url: str`
- **D-07:** 독립 모델 구조 — `ShoppingItem(BaseModel)`, `BlogPost(BaseModel)` 각각 독립. 공통 베이스 없음 (uid만 공통이지만 추상화 불필요).

### 기확정 사항 (재확인)
- **D-08:** `src/config.py` 상수: `SCROLL_COUNT=10`, `REVIEW_SCROLL_COUNT=100`, `MIN_DELAY_SEC`, `MAX_DELAY_SEC` — 크롤러에서 import해 사용.
- **D-09:** `src/utils/human.py` 딜레이 범위 고정: 클릭 300~800ms, 스크롤 800~2000ms, 항목이동 2000~5000ms. 함수 시그니처: `click_delay()`, `scroll_delay()`, `move_delay()` 각각 `float` 반환.
- **D-10:** `src/utils/content_validator.py` 위치: `src/utils/`에 독립 모듈. 깨짐 기준: 콘텐츠 < 200자 OR U+FFFD 존재 OR 한글 < 10자.
- **D-11:** `src/storage/file_writer.py`: `encoding="utf-8"` 명시, 출력 디렉토리 없어도 자동 생성.
- **D-12:** 실행 방식: `input()` 프롬프트. argparse/click 없음.
- **D-13:** uid: 순번(1, 2, 3...) — 정수형.

### Claude's Discretion
- `_base.py`의 `RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS` 상수 유지 여부 — 호출처 grep 후 미사용 시 제거.
- Korean User-Agent 문자열 선택 — `_create_context()` 안에서 `locale="ko-KR"`, `timezone_id="Asia/Seoul"`와 함께 설정.
- `naver_shopping_phase1.py`의 `__main__` 블록 구조.
- BrowserContext UA 값 — 최신 Chrome/Windows 한국어 UA 사용.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 프로젝트 요구사항 및 상태
- `.planning/REQUIREMENTS.md` — CMN-01~CMN-06 상세 스펙 (딜레이 범위, 필드 정의, 저장 경로 등)
- `.planning/STATE.md` — 기확정 결정사항 + 검증 필요 사항 (webdriver 패치 불확실성 등)
- `.planning/ROADMAP.md` — Phase 1 성공 기준 (5개 항목)

### 기존 코드
- `src/crawlers/_base.py` — 수정 대상: `BaseCrawler(ABC)`, `async def crawl()` 인터페이스 확인

### 설정
- `pyproject.toml` — 의존성 (`playwright>=1.49.0`, `pydantic>=2.0.0`), `asyncio_mode = "auto"`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `BaseCrawler(ABC)` in `_base.py`: `RETRY_LIMIT=3`, `DEFAULT_TIMEOUT_MS=30_000`, `headless: bool = True` — 수정 후 상속 사용
- `src/models/__init__.py`, `src/storage/__init__.py`, `src/utils/__init__.py`: 빈 파일, 구현 추가 필요

### Established Patterns
- async 패턴: `asyncio_mode = "auto"` 설정됨 → `pytest-asyncio` 기반 테스트 가능
- `async def crawl() -> list[dict[str, Any]]` 반환 타입 유지

### Integration Points
- Phase 2 크롤러 (`naver_shopping_phase1.py`)는 Phase 1에서 껍데기 작성 → Phase 2에서 로직 채움
- `file_writer.py`는 Phase 2-5 모든 크롤러에서 공유 사용

</code_context>

<specifics>
## Specific Ideas

- `_create_context()` 구현: `context.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")` + `locale="ko-KR"` + `timezone_id="Asia/Seoul"` + 한국어 Chrome UA
- `ShoppingItem` 필드 상세: `price` 저장 시 숫자 파싱 필수 (`"12,900원"` → `12900`)
- `review_count` 필드: 정수형 (`"1,234개"` → `1234`)
- content_validator 기준: 콘텐츠 < 200자 OR U+FFFD(`�`) 존재 OR 한글 < 10자

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 01-공통-인프라*
*Context gathered: 2026-05-17*
