# 변경 이력

## 2026-05-19
- [Phase 2] 네이버 쇼핑 1차 크롤러 구현 완료
  - [src/crawlers/naver_shopping_phase1.py] crawl() 전체 구현
    - _search(page): goto → 봇 탐지 인증 대기(run_in_executor+input) → 검색창 fill+Enter
    - _scroll_to_bottom(page): page.mouse.wheel(0, SCROLL_PIXELS) × SCROLL_COUNT회, documentElement.scrollHeight 조기 종료
    - _extract_items(page): #composite-card-list > * 순회, data-shp-contents-dtl JSON에서 click_url 추출
    - crawl(): 위 3개 메서드 오케스트레이션 + write_json 저장
  - [src/config.py] SCROLL_PIXELS: int = 800 추가 (page.mouse.wheel deltaY 값, 매직 넘버 금지)
  - [src/models/shopping.py] ShoppingItem 4개 필드 추가
    - original_price: int | None = None, discount_rate: int | None = None
    - mall_name: str = "", is_ad: bool = False
  - [셀렉터 상수] Wave 0 DOM 확인 후 확정
    - SEARCH_INPUT_SELECTOR: div[class*="gnbSearch"] input
    - CARD_CONTAINER_SELECTOR: #composite-card-list
    - NAME_SELECTOR: [id^="basic_product_card_information_"] strong
    - PRICE_SELECTOR: [class*="productCardPrice"] (inner_text 파싱)
    - REVIEW_SELECTOR: [class*="productCardReview"] span:nth-child(2)
    - LINK_SELECTOR: a[class*="basicProductCard_link"]
    - MALL_NAME_SELECTOR: [class*="mall_name"]
    - AD_INDICATOR_SELECTOR: [class*="productCardMallLink"] button svg
  - [tests/crawlers/test_phase2_smoke.py] pytest.skip() 제거, 실제 검증 로직 활성화 (9개 필드 검증)
  - 제거: Phase 1 쉘의 "Phase 2에서 구현" 주석 및 빈 return []

## 2026-05-18
- [Phase 1 Plan 04] NaverShoppingPhase1Crawler Phase 2 쉘 + smoke test 구현
  - [src/crawlers/naver_shopping_phase1.py] NaverShoppingPhase1Crawler(BaseCrawler) 신규 구현
    - get_site_name() → "naver_shopping", crawl() Phase 2 쉘 (goto만 수행 → return [])
    - __main__ 블록: input("검색 키워드를 입력하세요: ") → asyncio.run(crawl())
  - [tests/crawlers/test_phase1_smoke.py] Phase 1 실제 브라우저 smoke test 3개 추가 (로컬 전용)
    - test_webdriver_patch_on_naver_shopping: navigator.webdriver === None(JS undefined) 확인
    - test_naver_shopping_page_loads: shopping.naver.com 차단 없이 접근 확인 (URL 기반)
    - test_crawl_returns_empty_list_in_phase1: 크롤러 속성 타입 검증
  - [pyproject.toml] pytest markers에 network 마크 등록 (PytestUnknownMarkWarning 제거)
  - [ARCHITECTURE.md] naver_shopping_phase1.py, test_phase1_smoke.py 섹션 추가
  - 편차: response.ok 검증 제거 — 네이버 쇼핑 /ns/home 리디렉션 후 HTTP 405 반환하나 브라우저에서 정상 렌더링됨. URL 기반 검증으로 대체 (Rule 1 Bug fix)
  - 편차: wait_until="domcontentloaded" 후 빈 제목 — SPA 특성. URL 기반 검증으로 대체 (Rule 1 Bug fix)

- [Phase 1 Plan 03] _base.py 수정 및 ARCHITECTURE.md 전면 재작성
  - [_base.py] D-04 → D-04b SUPERSEDED 처리
    - SUPERSEDED: D-04 (browser_evaluate로 매 navigate 전 webdriver 주입) → D-04b (context.add_init_script 1회 등록)로 대체
    - 사유: BrowserContext 생성 시 1회만 등록하면 모든 신규 페이지에 자동 적용 — 더 안정적이고 간결함
  - [_base.py] RETRY_LIMIT, DEFAULT_TIMEOUT_MS 상수 제거 — 호출처 0회 확인 (CLAUDE.md 하네스 원칙 2)
  - [_base.py] headless 기본값 True → False 변경 (D-14 — 네이버 봇 탐지 회피)
  - [_base.py] _create_context(browser) 메서드 신규 추가 (D-05 — locale/timezone/UA/webdriver 패치 단일화)
  - [ARCHITECTURE.md] 전면 재작성 — src/ 전체 모듈 역할, 공개 API, 데이터 흐름, 수정 이력(SUPERSEDED) 반영
  - [tests] test_base_crawler.py 추가 — mock 기반 6개 단위 테스트 전체 통과 (TDD: RED→GREEN)

- [Phase 1 Plan 02] 공통 인프라 핵심 레이어 구현 완료
  - [config.py] 7개 공통 상수 정의 (SCROLL_COUNT, REVIEW_SCROLL_COUNT, MIN/MAX_DELAY_SEC, USER_AGENT, NAVER_LOCALE, NAVER_TIMEZONE)
  - [utils/human.py] 랜덤 딜레이 함수 3개 구현 (click_delay, scroll_delay, move_delay)
  - [utils/content_validator.py] HTML 깨짐 감지 함수 구현 (is_content_broken) — 3가지 기준 (길이/대체문자/한글수)
  - [models/shopping.py] ShoppingItem Pydantic v2 모델 구현 — parse_korean_number validator 포함
  - [models/blog.py] BlogPost Pydantic v2 모델 구현
  - [storage/file_writer.py] write_json, write_html, write_md 저장 어댑터 구현 (encoding=utf-8, 디렉토리 자동 생성)
  - [tests] 단위 테스트 5개 파일, 28개 테스트 전체 통과 (TDD: RED → GREEN)
  - [ARCHITECTURE.md] 신규 모듈 구조 반영

## 2026-05-17
- [plan-phase 1] 리서치 중 브라우저 자동화 방식 모순 발견 및 결정 수정
  - [브라우저 라이브러리] 표준 `playwright` Python 라이브러리 사용 확정
    - SUPERSEDED: "Playwright MCP 사용" — MCP는 LLM 전용 프로토콜, Python 스크립트 직접 호출 불가. `pyproject.toml` 의존성(`playwright>=1.49.0`)과 일치하는 표준 API 사용
  - [webdriver 패치] `context.add_init_script()` 1회 등록으로 변경, 반환값 `undefined`
    - SUPERSEDED: D-04 "매 `browser_navigate` 전 `browser_evaluate`로 주입, `() => false` 반환" — 표준 Playwright는 `add_init_script`로 자동 적용, `false` 반환은 일부 봇 탐지기 역효과
  - [_patch_webdriver 메서드] `_create_context(browser)` 메서드로 통합 (context 생성 + UA + webdriver 패치)
    - SUPERSEDED: D-05 별도 `_patch_webdriver()` 메서드 — 단일 메서드로 통합
  - [headless] 기본값 `False` 확정 — Naver 봇 탐지 회피
    - SUPERSEDED: `BaseCrawler(headless: bool = True)` 기본값

- [discuss] Phase 1 컨텍스트 수집 — 공통 인프라 설계 결정사항 확정
  - [크롤러 구조] 모든 크롤러가 `BaseCrawler` 상속 사용, `async def crawl()` 유지
    - SUPERSEDED: 'Phase2 독립 클래스: BaseCrawler 상속 안 함' — 상속 재사용이 더 일관성 있음
  - [Pydantic 모델] Phase 2-5 전체 필드 Phase 1에서 선제 정의 (ShoppingItem, BlogPost 독립 모델)

## 2026-05-16
- [init] 프로젝트 셋업 — Playwright MCP 기반 Python 크롤러 초기 구조 구성
  - `.claude/agents/generator.md`, `evaluator.md` 생성 (CLAUDE.md Agent 생성 필수 규칙 준수)
  - `src/` 디렉토리 구조 및 `BaseCrawler` 추상 베이스 작성
  - `pyproject.toml` 의존성 정의 (playwright, pydantic)
  - `ARCHITECTURE.md` 초기 작성
