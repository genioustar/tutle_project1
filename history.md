# 변경 이력

## 2026-05-23 (로깅 인프라)
- [로깅] src/utils/log_config.py 신설 — setup_logging() 공통 로깅 설정 함수
  - 포맷: `[%(asctime)s] %(levelname)-8s %(name)s (%(filename)s:%(lineno)d) - %(message)s`
  - datefmt 미지정으로 asctime에 밀리초(',083')까지 출력
  - LOG_FORMAT, LOG_LEVEL 상수를 src/config.py에 추가
- [로깅] 엔트리포인트 4곳(naver_shopping_list, naver_shopping_detail, naver_blog_list, naver_blog_detail)에 setup_logging() 1회 호출 추가
- [로깅] 크롤링 진행 중 항목 제목 INFO 로그 4곳 추가
  - naver_shopping_list._extract_visible(): 수집 확정 직후 `logger.info("수집: %s", product_name)`
  - naver_blog_list._extract_posts(): posts.append 직전 `logger.info("수집: %s", title)`
  - naver_shopping_detail.crawl(): 페이지 이동 직전 `logger.info("크롤링 중: %s", item.get("product_name", ""))`
  - naver_blog_detail.crawl(): page.goto 직전 `logger.info("크롤링 중: %s", item.get("title", ""))`

## 2026-05-23 (버그 수정)
- [버그 수정] naver_blog_list.py — 블로그 탭 상단 파워컨텐츠 광고 카드 누락 문제 수정
  - 원인: 파워컨텐츠 광고 카드는 `._fe_view_power_content` 클래스를 사용하지만 모든 링크가 `ader.naver.com` 추적 URL을 사용 → `_BLOG_POST_URL_PATTERN` 미매칭 → uid가 복원되어 실질적으로 skip됨
  - 수정: `_AD_HREF_PATTERN`(`ader.naver.com`) 추가로 광고 카드 명시적 판별
  - 수정: `_resolve_ad_url()` 메서드 추가 — `page.context.request.get()`으로 redirect follow → 실제 landing URL 추출
  - 수정: `_extract_posts()` 광고/일반 분기 처리, 광고는 `is_ad=True`로 포함
  - 제거: `_DEFAULT_IS_AD: bool = False` 상수 — 실제 광고 판별 로직으로 대체
- [네이버 블로그 상세] 봇 탐지를 페이지 본문 "보안 확인을 완료해 주세요" 텍스트 감지로 변경 — 본문에만 뜨는 보안 확인 페이지를 키워드 매칭이 놓치는 문제 해결
  - SUPERSEDED: URL(nid/login) + 타이틀(보안/captcha/인증/로그인) 키워드 매칭 — 본문에만 나타나는 보안 확인 문구를 감지하지 못함
- [네이버 블로그 상세] crawl() 초기 무조건 input() 인증 대기 제거 — 텍스트 기반 조건부 감지로 대체

## 2026-05-22
- [문서] ARCHITECTURE.md 최신화 — 파일명 리네임 이후 누적된 불일치 전면 정정
  - 디렉토리 구조 테스트 파일명 구버전(test_phase*.py) → 현재 이름으로 수정
  - config.py 상수 6개 누락 추가 (REVIEW_CAPTURE_TIMEOUT_SEC, REVIEW_DEDUP_KEY_MAX_LEN, CLICK_DELAY_MAX, SCROLL_DELAY_MIN, SCROLL_DELAY_MAX, MOVE_DELAY_MIN)
  - human.py scroll_delay 범위 오기재 수정 (2.0~5.0초 → 실제 1.0~2.0초)
  - naver_blog_detail.py DETAIL_DIR 경로 오기재 수정 (phase2 → detail)
  - naver_shopping_list.py 의존성에서 SCROLL_PIXELS 제거 (window.scrollTo 방식 사용, 미import)
  - 테스트 섹션 헤더 2개 현재 파일명으로 갱신
- [코드 정리] asyncio.get_event_loop() → get_running_loop() 통일
  - naver_shopping_list.py, naver_shopping_detail.py(2곳)에서 deprecated API 사용 중
  - 블로그 크롤러(naver_blog_list.py, naver_blog_detail.py)는 이미 get_running_loop() 사용 중
  - asyncio.get_event_loop()는 Python 3.10+에서 코루틴 내 호출 시 DeprecationWarning 발생
- [코드 정리] naver_shopping_detail._collect_reviews() 매직 넘버 0.75 제거
  - `scroll_delay()-0.75` → `scroll_delay()` (CLAUDE.md 매직 넘버 금지 원칙)
- [Chromium 샌드박스] `chromium_sandbox=True` 명시 — `--no-sandbox` 경고 제거 + 봇 핑거프린트 축소
  - 원인: Playwright `launch()`의 `chromium_sandbox` 기본값이 `False` → `--no-sandbox` 플래그 자동 부여 → 노란 경고 배너 표시
  - 수정: 4개 크롤러(naver_shopping_detail, naver_blog_detail, naver_shopping_list, naver_blog_list) + 봇 우회 스모크 테스트 2곳에 `chromium_sandbox=True` 추가
  - 효과: 경고 배너 제거, 실제 사용자 브라우저와 동일한 샌드박스 환경으로 봇 탐지 핑거프린트 표면 축소
- [리뷰 수집] 스크롤 대상을 window → 리뷰 컨테이너로 수정
  - 원인: 리뷰 위젯이 별도 overflow:scroll 컨테이너에 렌더링되어 window.scrollTo는 무한스크롤을 트리거하지 못함
  - 수정: REVIEW_SCROLL_JS / REVIEW_HEIGHT_JS 추가 — 리뷰 카드([data-shp-area="sprvarevlist_l.review"])에서 조상 방향으로 overflow:auto/scroll 컨테이너 탐색 후 해당 컨테이너 scrollTo. 컨테이너 미발견 시 window fallback
  - SUPERSEDED: window.scrollTo(0, document.documentElement.scrollHeight) — 리뷰 컨테이너 스크롤에 반응하지 않아 무효
- [리뷰 수집] page 2+를 fetch 리플레이 → 무한 스크롤 트리거 + 응답 캡처로 전환
  - SUPERSEDED: in-browser fetch 리플레이(REVIEW_FETCH_JS) — :authority 에러는 해소됐으나 빠른 순차 요청이 429(Too Many Requests)로 차단. window 스크롤로 위젯이 정상 흐름으로 다음 페이지를 fetch하게 하고 그 응답을 캡처(human-like scroll_delay로 rate limit 회피).
  - 제거: REVIEW_FETCH_JS, REVIEW_REPLAY_HEADER_ALLOWLIST, REVIEW_TOTAL_PAGES_FIELD, _set_page_in_body(호출처 0)
  - 추가: config SHOPPING_REVIEW_SCROLL_COUNT=60 + test_review_scroll_count
- [리뷰 수집] page 2+ 리플레이를 context.request.post → 브라우저 내 fetch(page.evaluate)로 전환
  - SUPERSEDED: context.request.post 리플레이 — all_headers의 :authority 가상 헤더를 필터해도 Node 드라이버가 거부(serialize_headers는 헤더 미추가, post가 HTTP/2 가상 헤더 재생성 추정), 2회 실패. 동일 origin(smartstore) in-browser fetch는 라이브 MCP에서 page 2/50/200 검증됨.
  - 제거: `context = page.context` (호출처 0), `req_headers` `:` prefix 필터 → `fetch_headers` allowlist로 교체
  - 추가: `REVIEW_REPLAY_HEADER_ALLOWLIST`, `REVIEW_FETCH_JS` 모듈 상수
- [리뷰 수집] page=2 리플레이 :authority 에러 수정 시도 — all_headers()가 HTTP/2 가상 헤더 포함, `not k.startswith(":")` 필터 추가했으나 드라이버가 여전히 거부 (SUPERSEDED by 위 항목)
- [리뷰 수집] query-pages API 계약 고정 — 자동탐지 휴리스틱 제거, reviewContent 본문 추출로 정정
  - 버그1: text_field 자동탐지가 reviewContent 대신 reviewType("AFTER_USE"/"NORMAL") enum을 본문으로 저장
  - 버그2: dict(req.headers)가 x-client-* 안티봇 헤더 누락 → 리플레이가 HTML로 튕겨 1페이지에서 중단(차단 오인)
  - 버그3: 첫 매칭 휴리스틱이 query-pages 아닌 엉뚱한 JSON(숫자 ID)을 캡처
  - 수정: 인터셉트를 "/contents/reviews/query-pages" URL로 한정, await req.all_headers()로 완전헤더 확보(content-length 제외 후 리플레이), POST 전용, contents[]→reviewContent/id/extras 하드코딩 계약, totalPages·count·빈배치·HTML 감지로 graceful 종료
  - 라이브 검증(Playwright MCP): page 2/50/200 모두 200 + 정상 reviewContent 반환 → API 차단 아님 확정
  - SUPERSEDED: list_key/text_field 자동탐지 휴리스틱 — 엉뚱한 필드·엔드포인트를 잡아 본문 대신 enum/ID 수집
  - 제거: _build_page_url(GET용, 호출처 0), urllib.parse import 4종, GET 리플레이 분기, import math, REVIEW_PAGE_SIZE import(detail.py) + config.py 정의 + test_config.py 검증(사용처 0회 — 캡처한 POST 바디 재사용으로 불필요)

## 2026-05-21
- [naver_shopping_list] 크롤러 4가지 버그 수정 및 가상화 대응 구조 개선
  - 크래시 수정: config.py SHOPPING_LIST_SCROLL_COUNT float 오타(2.)→int(2), range() TypeError 해결
  - 가격 오염 수정: _parse_price_text 텍스트 파싱 제거 → priceTag_price__/original_price__/discount_ratio__ 전용 셀렉터로 교체
  - 리뷰수 오염 수정: productCardReview span 첫 번째 선택(별점 오인) → productCardReview_text 중 "리뷰" 포함 요소 선택
  - 가상화 대응: 스크롤 후 일괄 추출 → 스크롤 중 점진 추출 + page_url dedup (_collect_items/_extract_visible)
    - SUPERSEDED: _scroll_to_bottom + _extract_items (스크롤 후 일괄 추출) — 페이지 윈도잉 가상화로 이전 카드가 언마운트되어 마지막 윈도우만 수집되는 구조적 누락 확인

## 2026-05-21
- [셀렉터] 쇼핑 목록 추출 정밀화 — review/price/discount/is_ad 각 필드 전용 셀렉터로 직접 추출
  - review_count: [class*="productCardReview_shown_review_text"] span:nth-child(2)
    - SUPERSEDED: 동적 탐색(숫자 있는 첫 span) — 47/53건 0 추출 문제. shown_review_text 클래스로 div를 좁혀 별점 레이블 회피
  - price: [class*="priceTag_price"] 직접 추출
    - SUPERSEDED: _parse_price_text의 numbers[-1] 파싱 — 부정확한 가격 반환
  - discount_rate: [class*="priceTag_discount_ratio"] 직접 추출
    - SUPERSEDED: _parse_price_text의 % 라인 파싱
  - is_ad: [class*="productCardMallLink"] > div 텍스트에 '광고' 포함 여부
    - SUPERSEDED: productCardMallLink button svg count > 0 — 53건 전부 False 탐지 실패
  - original_price: _parse_price_text 유지 (변경 없음)

## 2026-05-21
- [config/크롤러] 스크롤 상수 4개로 전면 통일 및 블로그 스크롤 로직 추가
  - SHOPPING_LIST_SCROLL_COUNT=10 / SHOPPING_REVIEW_SCROLL_COUNT=100 / BLOG_LIST_SCROLL_COUNT=10 / BLOG_DETAIL_SCROLL_COUNT=5
  - SUPERSEDED: SCROLL_COUNT — SHOPPING_LIST_SCROLL_COUNT로 이름 변경 (네이밍 일관성)
  - SUPERSEDED: REVIEW_SCROLL_COUNT — SHOPPING_REVIEW_SCROLL_COUNT로 이름 변경 (네이밍 일관성)
  - naver_blog_list.py에 _scroll_to_bottom() 추가 — 블로그 목록 무한스크롤 트리거
  - naver_blog_detail.py에 _scroll_for_lazy_load() 추가 — 본문 lazy-load 콘텐츠 로드

## 2026-05-21: phase1/phase2 → list/detail 리네임 + 불필요 코드 정리

### 파일 리네임 (런타임 도메인 단계)
- `naver_shopping_phase1.py` → `naver_shopping_list.py` (NaverShoppingListCrawler)
- `naver_shopping_phase2.py` → `naver_shopping_detail.py` (NaverShoppingDetailCrawler)
- `naver_blog_phase1.py` → `naver_blog_list.py` (NaverBlogListCrawler)
- `naver_blog_phase2.py` → `naver_blog_detail.py` (NaverBlogDetailCrawler)

### 식별자 변경
- `_load_phase1_items` → `_load_list_items`, `phase1_json_path` → `list_json_path`
- `PHASE2_BASE/PHASE2_DIR` → `DETAIL_BASE/DETAIL_DIR`
- 출력 경로: `phase1_*.json` → `list_*.json`, `phase2/` → `detail/`

### 죽은 코드 제거
- `_base.py`: 미사용 `import logging`, `logger`, 툼스톤 주석 삭제
- `naver_shopping_detail.py`: 미사용 `click_delay` import 제거
- `tests/crawlers/test_phase4_smoke.py`, `test_phase5_smoke.py`: 전부 skip인 죽은 스텁 삭제
- `test_phase1_smoke.py` 내 주석처리된 죽은 셀렉터 블록 삭제

### 테스트 리네임
- `test_phase1_smoke.py` → `test_naver_shopping_bypass_smoke.py`
- `test_phase2_smoke.py` → `test_naver_shopping_list_smoke.py`
- `test_phase3_smoke.py` → `test_naver_blog_list_smoke.py`
- `test_phase2_crawler.py` → `test_naver_shopping_detail_crawler.py`
- `test_phase5_crawler.py` → `test_naver_blog_detail_crawler.py`

### 잡파일 삭제
- `tmp/`, `.playwright-mcp/`, `logs/`, 루트 `*.png` 스크린샷, `output/uat_test.json`, `.DS_Store`

### 배경
- "phase1/phase2"가 런타임 도메인 단계(1차/2차)와 GSD 개발 마일스톤(Phase 1~5) 두 의미로 혼용되어 혼란 야기
- list/detail로 교체하여 직관성 확보. GSD 마일스톤 표기(history.md, .planning/)는 역사 기록으로 보존.

---

## Phase 5: 네이버 블로그 2차 (완료: 2026-05-21)

### 신규 파일
- `src/crawlers/naver_blog_phase2.py` — NaverBlogPhase2Crawler 구현
  - Phase 1 JSON 순회 → 구형(iframe) / 신형(SPA) 블로그 분기 → HTML/MD 저장 → index.json 이어하기
  - `_load_phase1_items()`, `_load_processed_uids()`, `_record_processed()` 헬퍼 3종
  - `_detect_and_navigate_blog()`: iframe#mainFrame 존재 시 상대 URL 절대화(`https://blog.naver.com` + src) 후 navigate
  - `_save_blog_html()`: `page.content()`로 HTML 추출, `is_content_broken()` 판정, 깨짐 시 MD 폴백
  - 5개 필드 index.json 스키마: `{uid, source_url, saved_path, format, crawled_at}` (Phase 4 3인자 → 5인자 확장)
- `tests/test_phase5_crawler.py` — 이어하기 로직 단위 테스트 6종 활성화 (Wave 0 스텁 → 구현 완료)

### 주요 결정
- [iframe 처리] Wave 0 DOM 확인 결과: iframe src가 상대 URL(`/PostView.naver?...`) 형식 → `"https://blog.naver.com" + iframe_src` 절대화 필수 (05-01-SUMMARY.md 확정값)
- [타이밍] `domcontentloaded`만으로 iframe 탐지 충분 — move_delay() 추가 불필요 (navigate 후 안정화용 sleep은 유지)
- [HTML 추출] `page.content()` 사용 — doctype 포함 전체 HTML, Playwright 네이티브 API (Phase 4의 `page.evaluate("outerHTML")` 대비 개선)
- [스키마 확장] `_record_processed` 인자 3개→5개: `source_url`, `format`, `crawled_at` 추가 — 원본 URL 추적 및 html/md 구분 가능
- [url 필드] Phase 3 블로그 JSON은 `"url"` 필드 사용 (Phase 4 쇼핑 JSON의 `"page_url"`과 다름)

### 요구사항 완료
- BLOG2-01, BLOG2-02, BLOG2-03, BLOG2-04, BLOG2-05

---

## Phase 4: 네이버 쇼핑 2차 (완료: 2026-05-20)

### 신규 파일
- `src/crawlers/naver_shopping_phase2.py` — NaverShoppingPhase2Crawler 구현
  - Phase 1 JSON 순회 → 상세 페이지 방문 → HTML/MD 저장 → 리뷰 수집 → index.json 이어하기
  - `_load_phase1_items()`, `_load_processed_uids()`, `_record_processed()` 헬퍼 3종
  - `_wait_for_human_if_bot_detected()`: URL/타이틀 기반 봇 탐지 감지 → 사람 입력 대기
- `tests/test_phase2_crawler.py` — 이어하기 로직 단위 테스트 7종 (Wave 1 활성화 완료, 전체 PASSED)
- `tests/crawlers/test_phase4_smoke.py` — Phase 4 smoke 테스트 스텁 4종

### 수정 파일
- `src/crawlers/naver_shopping_phase1.py` — `_parse_price_text` price 버그 픽스
  - 버그: productCardPrice 영역에서 배송비가 마지막 숫자로 파싱되어 price로 저장됨 (27/47개 영향)
  - 픽스: "배송" 키워드 포함 라인 제거 후 가격 파싱 (방향 B)

### 주요 결정
- [크롤러] Phase 1 JSON uid를 키로 재사용 — 상세 파일명 `{uid}.html`, 리뷰 파일명 `{uid}_reviews.json`으로 1:1 연결 (SHOP2-01)
- [상세 HTML] "상세정보 펼쳐보기" 버튼 Optional 처리 — `locator.all()` count 체크 후 클릭, 없으면 스킵 (SHOP2-02)
- [깨짐 감지] `is_content_broken()` 재사용 → True면 `{uid}.md` 폴백 저장 (SHOP2-04)
- [이어하기] `output/naver_shopping/phase2/index.json` append 방식 — HTML+리뷰 저장 성공 후에만 기록 (SHOP2-07)
- [봇 탐지 대기] `_wait_for_human_if_bot_detected()` 신규 추가 — 각 상품 페이지 이동 후 URL/타이틀 기반 CAPTCHA 감지 시 `input()` 대기
- [리뷰 전체보기] 동일 페이지 인라인 SPA 로드 확인 (URL 변경 없음) — `button[data-shp-area="sprvrpre.more"]` 클릭 후 `li:has([data-shp-area="sprvarevlist_l.review"])` 등장

### Wave 0 셀렉터 확정 (Playwright MCP 직접 분석)
- `DETAIL_EXPAND_SELECTOR`: `button[data-shp-area="detailitm.more"]`
- `REVIEW_BTN_SELECTOR`: `button[data-shp-area="sprvrpre.more"]`
- `REVIEW_CARD_SELECTOR`: `li:has([data-shp-area="sprvarevlist_l.review"])`

### 요구사항 완료
- SHOP2-01, SHOP2-02, SHOP2-03, SHOP2-04, SHOP2-05, SHOP2-06, SHOP2-07

---

## 2026-05-20 (Phase 4 — Plan 01 Task 1~2)
- [Phase 4 Task 1] `_parse_price_text` 배송비 역전 버그 픽스 (naver_shopping_phase1.py)
  - `"79,900원\n2,500원 배송"` → 기존 `(2500, 79900, None)` 오파싱 → 수정 후 `(79900, None, None)` 정상 반환
  - 수정 내용: '배송' 키워드가 포함된 라인을 가격 파싱에서 제외하는 로직 추가 (방향 B)
  - `tests/test_parse_price_text.py` 신규 추가 — 배송비 관련 테스트 5개 (TDD RED→GREEN)
  - 기존 34개 + 신규 5개 = 39개 전체 통과 확인
- [Phase 4 Task 2] 단위 테스트 스텁 + smoke 테스트 스텁 생성
  - `tests/test_phase2_crawler.py` 신규 생성 — 이어하기 로직 단위 테스트 7개 스텁 (Wave 1 활성화 예정)
  - `tests/crawlers/test_phase4_smoke.py` 신규 생성 — smoke 테스트 4개 스텁 (@pytest.mark.network, Wave 1 활성화 예정)

---

## 2026-05-19 (Phase 3 완료)
- [Phase 3] 네이버 블로그 1차 크롤러 구현 완료 (NaverBlogPhase1Crawler)

### 신규 파일
- `src/crawlers/naver_blog_phase1.py` — NaverBlogPhase1Crawler 구현
  - naver.com 홈 검색 → 블로그 탭 클릭 → `._fe_view_power_content` 카드 추출 → JSON 저장
  - `_sanitize_filename()` 헬퍼: 파일명 금지문자(`/ \\ : * ? " < > |`) → 언더스코어 치환
- `tests/crawlers/test_phase3_smoke.py` — Phase 3 smoke 테스트 5종

### 주요 결정
- [크롤러] naver.com 홈에서 검색 후 블로그 탭 클릭 방식 사용 — URL 직접 접근 대신 사람처럼 동작 일관성 유지 (BLOG1-01, BLOG1-02)
- [파싱] `._fe_view_power_content` 카드 순회 + URL 패턴(re.compile) 기반 제목/작성자 추출 (BLOG1-03, BLOG1-04)
  - SUPERSEDED: `li.bx` 카드 셀렉터 — 네이버가 SDS 컴포넌트로 전환해 DOM에 존재하지 않음 (03-01 Wave 0 A1 확인)
  - SUPERSEDED: `.api_txt_lines` 제목 셀렉터 — SDS 전환으로 무효화, URL 패턴 기반 추출로 교체 (03-01 A2)
  - SUPERSEDED: `.user_info .name` 작성자 셀렉터 — SDS 전환으로 무효화, `blog.naver.com/{username}$` 패턴으로 교체 (03-01 A3)
  - SUPERSEDED: `.user_info svg count > 0` 광고 판별 — 블로그 결과 내 광고 배지 DOM 없음, `is_ad=False` 기본값 확정 (03-01 A4)
  - SUPERSEDED: `a[href*="where=blog"]` 블로그탭 셀렉터 — `a.tab[href*="ssc=tab.blog.all"]` / `role="tab" name="블로그"` 로 교체 (03-01 A7)
- [저장] `_sanitize_filename()` 적용 후 `output/naver_blog/phase1_{keyword}_{YYYYMMDD}.json` 저장 (BLOG1-05)
- [패턴] NaverShoppingPhase1Crawler 구조 복제 후 차이점(URL, 블로그탭, 셀렉터) 교체 — `_scroll_to_bottom()` 미포함 (블로그탭 페이지네이션 방식)

### 요구사항 완료
- BLOG1-01, BLOG1-02, BLOG1-03, BLOG1-04, BLOG1-05

---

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
    - REVIEW_SELECTOR: [class*="productCardReview"] span (span 전체 순회 후 숫자 있는 첫 span 선택)
      - SUPERSEDED: span:nth-child(2) — 실제 실행 시 "별점" 레이블 텍스트를 반환해 ValidationError 발생. 동적 탐색으로 교체
    - CARD_SELECTOR: li[class*="composite_card_container"] (DOM 진단 스크립트로 확정 — LI가 실제 카드 단위)
      - SUPERSEDED: a[class*="basicProductCard_link"] — URL 전용 링크로 내부에 strong 없음 (innerHTML: "새 창에서 열림" span만)
      - SUPERSEDED: [id^="basic_product_card_information_"] — 업체명/광고 섹션이며 링크가 외부에 있어 TimeoutError 발생
      - SUPERSEDED: CARD_CONTAINER_SELECTOR(#composite-card-list) + locator("> *") — outer wrapper DIV 1개만 반환
    - LINK_SELECTOR: a[class*="basicProductCard_link"] (카드 내 URL 전용 링크 — data-shp-contents-dtl → click_url 추출)
    - NAME_SELECTOR: strong (카드 LI 내 첫 strong — DOM 진단에서 상품명 위치 확인)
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

### 2026-05-22
- [리뷰 수집] API 인터셉트/리플레이로 전환 — 스크롤 카운트 루프가 비동기 배치 로딩과 타이밍 레이스를 일으켜 40 vs 20건 불안정했음. 1000건 결정론적 수집을 위해 교체
  - SUPERSEDED: 스크롤+카드 count 비교 수집(SHOPPING_REVIEW_MAX_PAGES) — 단일 관찰 조기종료가 타이밍 의존이라 무효
- [리뷰 수집] 메인 페이지 scrollHeight 비교 → 컨테이너 스크롤 + 카드 count 비교로 전환
  - 원인: 리뷰 목록이 별도 컨테이너에 로드되어 메인 scrollHeight 불변 → 1페이지(~20개)만 수집되던 버그
  - 수정: JS 조상 컨테이너 탐색(`_SCROLL_REVIEW_CONTAINER_JS`) + count 변화 감지로 종료
  - SUPERSEDED: 스크롤 기반 scrollHeight 감지(SHOPPING_REVIEW_SCROLL_COUNT) — 메인 페이지 scrollHeight가 리뷰 컨테이너 스크롤에 반응하지 않아 항상 1회만 수집됨

## 2026-05-16
- [init] 프로젝트 셋업 — Playwright MCP 기반 Python 크롤러 초기 구조 구성
  - `.claude/agents/generator.md`, `evaluator.md` 생성 (CLAUDE.md Agent 생성 필수 규칙 준수)
  - `src/` 디렉토리 구조 및 `BaseCrawler` 추상 베이스 작성
  - `pyproject.toml` 의존성 정의 (playwright, pydantic)
  - `ARCHITECTURE.md` 초기 작성
