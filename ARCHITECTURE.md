# ARCHITECTURE — product-miner

**최종 업데이트:** 2026-05-21 (Phase 5 네이버 블로그 2차 — Plan 02)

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
│   │   ├── naver_shopping_phase1.py   # NaverShoppingPhase1Crawler — 네이버 쇼핑 1차 크롤러
│   │   ├── naver_shopping_phase2.py   # NaverShoppingPhase2Crawler — 네이버 쇼핑 2차 크롤러 (Phase 4 신규)
│   │   ├── naver_blog_phase1.py       # NaverBlogPhase1Crawler — 네이버 블로그 1차 크롤러 (Phase 3 신규)
│   │   └── naver_blog_phase2.py       # NaverBlogPhase2Crawler — 네이버 블로그 2차 크롤러 (Phase 5 신규)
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
│   ├── test_parse_price_text.py       # _parse_price_text 배송비 버그 픽스 검증 5종 (Phase 4 Task 1)
│   ├── test_phase2_crawler.py         # Phase 4 이어하기 로직 단위 테스트 7종 (Wave 1 활성화 완료)
│   ├── test_phase5_crawler.py         # Phase 5 이어하기 로직 단위 테스트 6종 (Wave 1 활성화 완료)
│   └── crawlers/
│       ├── __init__.py
│       ├── test_phase1_smoke.py       # Phase 1 실제 브라우저 smoke test (로컬 전용)
│       ├── test_phase2_smoke.py       # Phase 2 smoke test 3종 (네트워크 필요, @pytest.mark.network)
│       ├── test_phase3_smoke.py       # Phase 3 smoke test 5종 (네트워크 필요, @pytest.mark.network)
│       └── test_phase4_smoke.py       # Phase 4 smoke test 4종 스텁 (Wave 1 활성화 예정, @pytest.mark.network)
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

**NaverShoppingPhase1Crawler(BaseCrawler)** — 네이버 쇼핑 키워드 검색 후 상품 목록 수집 크롤러.

**셀렉터 상수** (Wave 0 DOM 확인 후 확정 — 02-01-SUMMARY.md D-02, D-04, D-09, D-12):

| 상수 | 값 | 용도 |
|------|----|------|
| `SEARCH_INPUT_SELECTOR` | `div[class*="gnbSearch"] input` | 검색창 |
| `CARD_SELECTOR` | `li[class*="composite_card_container"]` | 카드 단위 LI (DOM 진단으로 확정) |
| `LINK_SELECTOR` | `a[class*="basicProductCard_link"]` | 카드 내 URL 전용 링크 (data-shp-contents-dtl → click_url) |
| `NAME_SELECTOR` | `strong` | 상품명 (카드 내 첫 strong) |
| `PRICE_SELECTOR` | `[class*="productCardPrice"]` | 가격 영역 |
| `REVIEW_SELECTOR` | `[class*="productCardReview"] span` | 리뷰수 (span 전체 순회 후 숫자 있는 첫 span 선택) |
| `MALL_NAME_SELECTOR` | `[class*="mall_name"]` | 업체명 |
| `AD_INDICATOR_SELECTOR` | `[class*="productCardMallLink"] button svg` | 광고 아이콘 |

**모듈 레벨 헬퍼:**

```python
def _parse_price_text(text: str) -> tuple[int, int | None, int | None]
```

가격 영역 inner_text에서 `(price, original_price, discount_rate)` 튜플 반환.
'배송' 키워드가 포함된 라인을 제외하고 파싱해 배송비가 price로 오파싱되는 버그를 수정 (Phase 4 Task 1).
- 할인 있는 경우: `"할인 전 판매가\n27,900원\n21%\n할인\n21,900"` → `(21900, 27900, 21)`
- 할인 없는 경우: `"21,900"` → `(21900, None, None)`
- 배송비 포함 경우: `"79,900원\n2,500원 배송"` → `(79900, None, None)` (배송 라인 제외)

**클래스:**

```python
class NaverShoppingPhase1Crawler(BaseCrawler):
    def __init__(self, keyword: str = "", headless: bool = False) -> None
    def get_site_name(self) -> str                          # → "naver_shopping"
    async def _search(page) -> None                         # goto + 봇인증 대기 + fill + Enter
    async def _scroll_to_bottom(page) -> None               # SCROLL_COUNT회 wheel, scrollHeight 조기 종료
    async def _extract_items(page) -> list[ShoppingItem]    # #composite-card-list > * 순회, 9개 필드 추출
    async def crawl() -> list[dict[str, Any]]               # 3개 메서드 오케스트레이션 + write_json 저장
```

`_search(page)`: `goto("https://shopping.naver.com/")` → `run_in_executor(None, input, ...)` 봇 탐지 인증 대기 → `fill(SEARCH_INPUT_SELECTOR, keyword)` → `press("Enter")` → `move_delay()` 대기.

`_scroll_to_bottom(page)`: `SCROLL_COUNT`회 `page.mouse.wheel(0, SCROLL_PIXELS)`, 각 스크롤 후 `document.documentElement.scrollHeight` 비교로 변화 없으면 조기 종료.

`_extract_items(page)`: `#composite-card-list > *` 전체 순회 → `[id^="basic_product_card_information_"]` count() 체크로 카드 확인 → 9개 필드 추출 → `ValidationError`/`ValueError` 시 스킵 + 경고 로그.

`crawl()`: `async_playwright → chromium.launch → _create_context → new_page` → `_search` → `_scroll_to_bottom` → `_extract_items` → `browser.close` → `write_json` 저장 → `list[dict]` 반환.

**의존성:** `src/config.py`(SCROLL_COUNT, SCROLL_PIXELS), `src/models/shopping.py`(ShoppingItem), `src/storage/file_writer.py`(write_json), `src/utils/human.py`(click_delay, scroll_delay, move_delay)

`__main__` 블록: `input("검색 키워드를 입력하세요: ")` → `asyncio.run(crawl())`

---

### src/crawlers/naver_shopping_phase2.py

**NaverShoppingPhase2Crawler(BaseCrawler)** — Phase 1 JSON 순회 → 상세 HTML + 리뷰 수집 + uid 기반 이어하기 (Phase 4 신규).

**셀렉터 상수** (Wave 0 DOM 확인 후 확정 — 04-01-SUMMARY.md):

| 상수 | 값 | 용도 |
|------|----|------|
| `DETAIL_EXPAND_SELECTOR` | `button[data-shp-area="detailitm.more"]` | 상세정보 펼쳐보기 버튼 (Optional) |
| `REVIEW_BTN_SELECTOR` | `button[data-shp-area="sprvrpre.more"]` | 리뷰 전체보기 버튼 (클릭 시 동일 페이지 인라인 로드) |
| `REVIEW_CARD_SELECTOR` | `li:has([data-shp-area="sprvarevlist_l.review"])` | 전체 리뷰 카드 (전체보기 클릭 후 등장) |

**모듈 레벨 헬퍼 3종 (단위 테스트 대상):**

```python
def _load_phase1_items(json_path: str | Path) -> list[dict]
def _load_processed_uids(index_path: Path) -> set[int]
def _record_processed(uid: int, saved_path: str, index_path: Path) -> None
```

- `_load_phase1_items`: Phase 1 JSON 파일 로드 → list[dict]
- `_load_processed_uids`: index.json에서 처리 완료 uid 집합 로드. 파일 없으면 빈 set 반환
- `_record_processed`: HTML/리뷰 저장 성공 후 호출 → uid를 index.json에 append (이어하기 원자성 보장)

**클래스:**

```python
class NaverShoppingPhase2Crawler(BaseCrawler):
    def __init__(self, phase1_json_path: str | Path, headless: bool = False) -> None
    def get_site_name(self) -> str                                    # → "naver_shopping_phase2"
    async def _wait_for_human_if_bot_detected(page) -> None           # URL/타이틀로 봇 탐지 감지 → input() 대기
    async def _navigate_to_product(page, url, uid) -> None            # goto + move_delay + 봇 탐지 체크
    async def _expand_detail(page, uid) -> None                       # 펼쳐보기 버튼 Optional 클릭 (SHOP2-02)
    async def _save_detail_html(page, uid) -> str                     # outerHTML 저장, 깨짐 시 MD 폴백 (SHOP2-03, SHOP2-04)
    async def _collect_reviews(page, uid) -> list[dict]               # 전체보기 클릭 + 스크롤 + 추출 (SHOP2-05, SHOP2-06)
    async def crawl() -> list[dict[str, Any]]                         # Phase 1 JSON 순회 + 이어하기 (SHOP2-01, SHOP2-07)
```

`_wait_for_human_if_bot_detected(page)`: URL에 `nid.naver.com`/`login.naver.com` 포함 또는 타이틀에 `보안`/`captcha`/`인증`/`로그인` 포함 시 `run_in_executor(None, input, ...)` 대기.

`_expand_detail(page, uid)`: `locator(DETAIL_EXPAND_SELECTOR).all()` count == 0이면 스킵, 있으면 클릭 + scroll_delay.

`_save_detail_html(page, uid)`: `page.evaluate("document.documentElement.outerHTML")` → `is_content_broken()` 판정 → False면 `{uid}.html` 저장, True면 `innerText` + 이미지 목록으로 `{uid}.md` 폴백 저장.

`_collect_reviews(page, uid)`: `REVIEW_BTN_SELECTOR` 없으면 빈 리스트 반환. 있으면 클릭 → REVIEW_SCROLL_COUNT회 스크롤(scrollHeight 조기 종료 포함) → `REVIEW_CARD_SELECTOR` 전체 수집 → set[str] 중복 제거.

`crawl()`: `_load_phase1_items` → `_load_processed_uids` → 초기 봇 탐지 인증 대기 → items 순회 (processed uid 스킵) → navigate + expand + save_html + collect_reviews + write_json → `_record_processed` 호출.

**출력:**
- `output/naver_shopping/phase2/details/{uid}.html` — 정상 HTML
- `output/naver_shopping/phase2/details/{uid}.md` — 깨짐 시 MD 폴백
- `output/naver_shopping/phase2/reviews/{uid}_reviews.json` — 리뷰 목록
- `output/naver_shopping/phase2/index.json` — 처리 완료 uid 이어하기 레코드

**의존성:** `src/config.py`(REVIEW_SCROLL_COUNT, SCROLL_PIXELS), `src/storage/file_writer.py`(write_html, write_md, write_json), `src/utils/content_validator.py`(is_content_broken), `src/utils/human.py`(click_delay, scroll_delay, move_delay)

`__main__` 블록: `input("1차 JSON 파일 경로를 입력하세요: ")` → `asyncio.run(crawl())`

---

### src/crawlers/naver_blog_phase2.py

**NaverBlogPhase2Crawler(BaseCrawler)** — Phase 1 JSON 순회 → 본문 HTML/MD 저장 + uid 기반 이어하기 (Phase 5 신규).

**셀렉터 상수** (Wave 0 DOM 확인 후 확정 — 05-01-SUMMARY.md):

| 상수 | 값 | 용도 |
|------|----|------|
| `MAIN_FRAME_SELECTOR` | `"iframe#mainFrame"` | 구형 블로그 iframe 존재 여부 판별 |

**경로 상수:**

| 상수 | 값 | 용도 |
|------|----|------|
| `NAVER_BLOG_BASE_URL` | `"https://blog.naver.com"` | 상대 URL iframe src 절대화 기준 도메인 |
| `PHASE2_DIR` | `Path("output/naver_blog/phase2")` | 본문 HTML/MD 저장 루트 |
| `INDEX_PATH` | `PHASE2_DIR / "index.json"` | 이어하기 레코드 경로 |

**모듈 레벨 헬퍼 3종 (단위 테스트 대상):**

```python
def _load_phase1_items(json_path: str | Path) -> list[dict]
def _load_processed_uids(index_path: Path) -> set[int]
def _record_processed(uid: int, source_url: str, saved_path: str, fmt: str, index_path: Path) -> None
```

- `_load_phase1_items`: Phase 3 블로그 JSON 파일 로드 → list[dict] (각 dict: uid, author, is_ad, title, url)
- `_load_processed_uids`: index.json에서 처리 완료 uid 집합 로드. 파일 없으면 빈 set 반환
- `_record_processed`: HTML/MD 저장 성공 후 호출 → 5개 필드({uid, source_url, saved_path, format, crawled_at})를 index.json에 append

**클래스:**

```python
class NaverBlogPhase2Crawler(BaseCrawler):
    def __init__(self, phase1_json_path: str | Path, headless: bool = False) -> None
    def get_site_name(self) -> str                                     # → "naver_blog_phase2"
    async def _wait_for_human_if_bot_detected(page) -> None            # URL/타이틀로 봇 탐지 감지 → input() 대기
    async def _detect_and_navigate_blog(page, uid) -> None             # iframe 유무로 구형/신형 분기 (BLOG2-02)
    async def _save_blog_html(page, uid) -> tuple[str, str]            # page.content() 저장, 깨짐 시 MD 폴백 (BLOG2-03, BLOG2-04)
    async def crawl() -> list[dict[str, Any]]                          # Phase 1 JSON 순회 + 이어하기 (BLOG2-01, BLOG2-05)
```

`_detect_and_navigate_blog(page, uid)`: `locator(MAIN_FRAME_SELECTOR).count()` > 0이면 구형 블로그 — `get_attribute("src")`로 iframe src 추출 → 상대 URL이면 `NAVER_BLOG_BASE_URL` 기준 절대화 → `page.goto(iframe_src_full, wait_until="domcontentloaded")` + `move_delay()`. count == 0이면 신형 SPA 블로그 — 추가 navigate 없음.

`_save_blog_html(page, uid)`: `page.content()` (doctype 포함 전체 HTML) → `is_content_broken()` 판정 → False면 `{uid}.html` 저장, True면 `innerText` + 이미지 목록으로 `{uid}.md` 폴백 저장. `(saved_path, format)` 튜플 반환.

`crawl()`: `_load_phase1_items` → `_load_processed_uids` → 초기 봇 탐지 인증 대기 → items 순회 (processed uid 스킵, url 없으면 스킵) → goto + 봇 탐지 체크 + `_detect_and_navigate_blog` + `_save_blog_html` → `_record_processed` 호출.

**출력:**
- `output/naver_blog/phase2/{uid}.html` — 정상 HTML
- `output/naver_blog/phase2/{uid}.md` — 깨짐 시 MD 폴백
- `output/naver_blog/phase2/index.json` — 5개 필드 이어하기 레코드 ({uid, source_url, saved_path, format, crawled_at})

**의존성:** `src/crawlers/_base.py`(BaseCrawler), `src/storage/file_writer.py`(write_html, write_md), `src/utils/content_validator.py`(is_content_broken), `src/utils/human.py`(click_delay, move_delay)

`__main__` 블록: `input("1차 JSON 파일 경로를 입력하세요: ")` → `asyncio.run(crawl())`

---

### src/crawlers/naver_blog_phase1.py

**NaverBlogPhase1Crawler(BaseCrawler)** — 네이버 블로그 키워드 검색 후 게시글 목록 수집 크롤러 (Phase 3 신규).

**셀렉터 상수** (03-01 Wave 0 DOM 확인 후 확정 — 기존 가정값 A1~A7 전면 교체):

| 상수 | 값 | 용도 |
|------|----|------|
| `SEARCH_INPUT_SELECTOR` | `input#query` | 검색창 (A5 일치 확인) |
| `BLOG_TAB_SELECTOR` | `a.tab[href*="ssc=tab.blog.all"]` | 블로그 탭 CSS 폴백 (A7 확정) |
| `BLOG_CARD_SELECTOR` | `._fe_view_power_content` | 블로그 카드 (SDS 컴포넌트 내부 클래스, A1 교체) |
| `_BLOG_POST_URL_PATTERN` | `re.compile(r"https://blog\.naver\.com/\w+/\d+")` | 제목+URL 추출 패턴 (A2 교체) |
| `_BLOG_AUTHOR_URL_PATTERN` | `re.compile(r"https?://blog\.naver\.com/\w+$")` | 작성자 추출 패턴 (A3 교체) |
| `_DEFAULT_IS_AD` | `False` | 광고 기본값 (A4 — DOM 판별 불가) |
| `_MIN_TITLE_LEN` | `5` | 유효 제목 최소 길이 |

**모듈 레벨 헬퍼:**

```python
def _sanitize_filename(text: str) -> str
```

파일명 금지문자(`/ \\ : * ? " < > |`)를 언더스코어로 교체. 출력 경로 생성에 사용 (BLOG1-05).

**클래스:**

```python
class NaverBlogPhase1Crawler(BaseCrawler):
    def __init__(self, keyword: str = "", headless: bool = False) -> None
    def get_site_name(self) -> str                          # → "naver_blog"
    async def _search(page) -> None                         # naver.com 홈 goto + 봇 탐지 대기 + fill + Enter
    async def _click_blog_tab(page) -> None                 # role="tab" name="블로그" 우선, CSS 폴백
    async def _extract_posts(page) -> list[BlogPost]        # 카드 순회 → URL 패턴 기반 제목/작성자 추출
    async def crawl() -> list[dict[str, Any]]               # 검색→탭 클릭→추출→JSON 저장 오케스트레이션
```

`_search(page)`: `goto("https://www.naver.com/")` → `run_in_executor(None, input, ...)` 봇 탐지 인증 대기 → `fill(SEARCH_INPUT_SELECTOR, keyword)` → `press("Enter")` → `move_delay()` 대기.

`_click_blog_tab(page)`: `page.get_by_role("tab", name="블로그")` 우선 클릭, count() == 0이면 `BLOG_TAB_SELECTOR`로 폴백 (A7).

`_extract_posts(page)`: `BLOG_CARD_SELECTOR` 전체 순회 → 링크 없는 카드 스킵 → `_BLOG_POST_URL_PATTERN` 매칭으로 제목+URL 추출 (A2) → `_BLOG_AUTHOR_URL_PATTERN` 매칭으로 작성자 추출 (A3) → `is_ad = _DEFAULT_IS_AD` (A4) → `ValidationError` 시 스킵 + 경고 로그.

`crawl()`: `async_playwright → chromium.launch → _create_context → new_page` → `_search` → `_click_blog_tab` → `_extract_posts` → `browser.close` → `_sanitize_filename` 적용 후 `write_json` 저장 → `list[dict]` 반환.

**출력:** `output/naver_blog/phase1_{safe_keyword}_{YYYYMMDD}.json`

**의존성:** `src/crawlers/_base.py`(BaseCrawler), `src/models/blog.py`(BlogPost), `src/storage/file_writer.py`(write_json), `src/utils/human.py`(click_delay, move_delay)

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

### tests/crawlers/test_phase3_smoke.py

Phase 3 네이버 블로그 1차 크롤러 smoke test. CI에서는 `--ignore=tests/crawlers`로 제외, 네트워크 필요 테스트는 `@pytest.mark.network`로 표시.

| 테스트 | 검증 내용 |
|--------|-----------|
| test_filename_sanitize_unit | `_sanitize_filename()` 금지문자 → 언더스코어 치환 검증 (로컬 실행 가능) |
| test_blog_crawler_site_name | `get_site_name()` → `"naver_blog"` 반환 검증 |
| test_blog_search_and_tab_click | naver.com 검색 + 블로그 탭 이동 성공 확인 (`@pytest.mark.network`) |
| test_blog_posts_extracted | 게시글 1개 이상 수집, 5개 필드 모두 존재 확인 (`@pytest.mark.network`) |
| test_is_ad_field_is_bool | 모든 항목의 is_ad 필드가 bool 타입임 확인 (`@pytest.mark.network`) |
| test_json_output_saved | JSON 파일 저장 + 반환값 필드 검증 (`@pytest.mark.network`) |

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

**ShoppingItem(BaseModel)** — 네이버 쇼핑 상품 스키마 (9개 필드).

```python
class ShoppingItem(BaseModel):
    uid: int
    product_name: str
    page_url: str
    review_count: int           # field_validator: "1,234개" → 1234
    price: int                  # field_validator: "12,900원" → 12900
    original_price: int | None = None   # 정상가격 — 할인 없으면 None (D-04)
    discount_rate: int | None = None    # 할인율 % 정수 — 할인 없으면 None (D-04)
    mall_name: str = ""                 # 업체명 (D-04)
    is_ad: bool = False                 # 광고 여부 (D-04)
```

`parse_korean_number(value: Any)`: `re.sub(r"[^\d]", "", value)` 로 숫자만 추출. `None`은 그대로 통과.
적용 대상 필드: `price`, `review_count`, `original_price`.
uid 순번(1부터 시작) 부여는 크롤러 `_extract_items()`에서 `uid` 카운터로 처리.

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
[NaverShoppingPhase1Crawler(keyword=keyword)]
      |
      v
[BaseCrawler._create_context(browser)]
  p.chromium.launch(headless=False)
  browser.new_context(locale="ko-KR", timezone_id="Asia/Seoul", user_agent=UA)
  context.add_init_script(webdriver → undefined)
      |
      v
[_search(page)]
  goto("https://shopping.naver.com/") → 봇 탐지 인증 대기 → fill + Enter
      |
      v
[_scroll_to_bottom(page)]
  SCROLL_COUNT회 mouse.wheel(0, SCROLL_PIXELS) — scrollHeight 조기 종료
      |
      v
[_extract_items(page)]
  #composite-card-list > * 순회 → 9개 필드 추출
      |
      v
[ShoppingItem 검증]
  ValidationError/ValueError → 스킵 + 경고 로그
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
