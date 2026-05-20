# ROADMAP — product-miner

**Project:** Playwright MCP 기반 네이버 쇼핑·블로그 2단계 크롤러
**Granularity:** standard
**Coverage:** 28/28 requirements mapped

---

## Phases

- [x] **Phase 1: 공통 인프라** — config/models/utils/storage 기반 레이어 구축 + Playwright MCP 연결 스모크 테스트
- [x] **Phase 2: 네이버 쇼핑 1차** — 키워드 입력 → 무한스크롤 → 상품 목록 JSON 저장
- [x] **Phase 3: 네이버 블로그 1차** — 키워드 입력 → 블로그 탭 → 목록(광고여부 포함) JSON 저장
- [x] **Phase 4: 네이버 쇼핑 2차** — 1차 JSON → 상세 HTML/MD + 리뷰 JSON 저장
- [x] **Phase 5: 네이버 블로그 2차** — 1차 JSON → 본문 HTML/MD + index.json 저장

---

## Phase Details

### Phase 1: 공통 인프라
**Goal**: 모든 크롤러가 공유하는 기반 레이어가 완성되고, Playwright MCP가 네이버에서 차단 없이 동작함을 실제 브라우저로 확인한다
**Depends on**: 없음 (첫 단계)
**Requirements**: CMN-01, CMN-02, CMN-03, CMN-04, CMN-05, CMN-06
**Success Criteria** (what must be TRUE):
  1. `python src/crawlers/naver_shopping_phase1.py` 실행 시 키워드 입력 프롬프트가 나타나고, Playwright MCP 브라우저가 열려 `shopping.naver.com`에 접근한다 — `navigator.webdriver` 패치와 한국어 User-Agent가 적용되어 CAPTCHA/차단 없이 검색 결과가 렌더링된다
  2. `src/config.py`를 열면 `SCROLL_COUNT=10`, `REVIEW_SCROLL_COUNT=100`, `MIN_DELAY_SEC`, `MAX_DELAY_SEC` 상수가 정의되어 있고, 크롤러에서 import해 사용한다 (매직 넘버 없음)
  3. `src/utils/human.py`의 랜덤 딜레이 함수가 클릭(300~800ms), 스크롤(800~2000ms), 항목 이동(2000~5000ms) 범위를 각각 올바르게 생성한다
  4. `src/models/shopping.py`와 `src/models/blog.py`에 Pydantic v2 모델이 정의되어 있고, 잘못된 데이터(URL 없음, 음수 가격 등) 입력 시 `ValidationError`가 발생한다
  5. `src/storage/file_writer.py`의 저장 함수가 `encoding="utf-8"`로 JSON/HTML/MD를 기록하고, 출력 디렉토리가 없어도 자동으로 생성한다
**Plans**: 3 plans
Plans:
- [x] 01-02-PLAN.md — config/utils/models/storage 공통 레이어 구현 + 단위 테스트 5개
- [x] 01-03-PLAN.md — BaseCrawler 수정 (_create_context, headless=False) + ARCHITECTURE.md 신규 작성
- [x] 01-04-PLAN.md — NaverShoppingPhase1Crawler Phase 2 쉘 + smoke test (실제 브라우저)

### Phase 2: 네이버 쇼핑 1차
**Goal**: 사용자가 상품명을 입력하면 네이버 쇼핑에서 무한스크롤로 상품 목록을 수집해 JSON으로 저장한다
**Depends on**: Phase 1
**Requirements**: SHOP1-01, SHOP1-02, SHOP1-03, SHOP1-04, SHOP1-05
**Success Criteria** (what must be TRUE):
  1. `python src/crawlers/naver_shopping_phase1.py` 실행 후 "에어팟"을 입력하면 `https://shopping.naver.com/`에서 검색이 실행되고, `SCROLL_COUNT`회 스크롤 후 `output/naver_shopping/phase1_에어팟_{YYYYMMDD}.json`이 생성된다
  2. 저장된 JSON을 열면 각 항목에 `uid`(1부터 시작 정수), `product_name`, `page_url`, `review_count`(정수), `price`(정수, "12,900원" → 12900) 필드가 모두 존재한다
  3. `#composite-card-list > *`를 순회하며 `[id^="basic_product_card_information_"]` count() > 0인 요소만 상품 카드로 확인한다 (`[class^="basicList_item"]`는 Wave 0 DOM 확인에서 매칭 0개로 판명 — 02-01-SUMMARY.md D-09)
  4. `scrollHeight` 비교로 더 이상 새 상품이 로드되지 않으면 `SCROLL_COUNT` 이전에도 루프가 조기 종료된다
  5. URL 없는 상품 카드는 `if not page_url: logger.warning(...); continue`로 스킵되어 JSON에 포함되지 않고 경고 로그가 출력된다 (Pydantic ValidationError는 숫자 파싱 실패 등 다른 잘못된 데이터에서 발생)
**Plans**: 3 plans
Plans:
- [x] 02-01-PLAN.md — config.py SCROLL_PIXELS 추가 + smoke 테스트 스텁 + DOM 셀렉터 확인 체크포인트
- [x] 02-02-PLAN.md — crawl() 메서드 전체 구현 (_search, _scroll_to_bottom, _extract_items) + smoke 테스트 활성화
- [x] 02-03-PLAN.md — ARCHITECTURE.md + history.md Phase 2 반영 업데이트

### Phase 3: 네이버 블로그 1차
**Goal**: 사용자가 키워드를 입력하면 네이버 블로그 검색 결과에서 글 목록(광고여부 포함)을 수집해 JSON으로 저장한다
**Depends on**: Phase 1
**Requirements**: BLOG1-01, BLOG1-02, BLOG1-03, BLOG1-04, BLOG1-05
**Success Criteria** (what must be TRUE):
  1. `python src/crawlers/naver_blog_phase1.py` 실행 후 "맛집"을 입력하면 `https://www.naver.com/`에서 검색 후 "블로그" 탭이 클릭되고, `output/naver_blog/phase1_맛집_{YYYYMMDD}.json`이 생성된다
  2. 저장된 JSON 각 항목에 `uid`(1부터 시작), `author`(글쓴이), `is_ad`(bool), `title`(글제목), `url` 필드가 모두 존재한다
  3. `is_ad` 판별이 `li.bx .user_info svg` 존재 여부로 수행되며, 광고 포스트는 `"is_ad": true`로 저장되고 일반 포스트는 `"is_ad": false`로 저장된다
  4. 파일명에 사용된 키워드가 `/`, `\`, `:` 등 파일시스템 금지 문자를 포함해도 sanitize 처리 후 정상 저장된다
**Plans**: 3 plans
Plans:
- [x] 03-01-PLAN.md — smoke 테스트 스텁 생성 + Wave 0 DOM 셀렉터 확인 체크포인트
- [x] 03-02-PLAN.md — NaverBlogPhase1Crawler 전체 구현 (_search, _click_blog_tab, _extract_posts, crawl)
- [x] 03-03-PLAN.md — ARCHITECTURE.md + history.md Phase 3 반영 업데이트

### Phase 4: 네이버 쇼핑 2차
**Goal**: Phase 2 JSON을 입력받아 각 상품의 상세 HTML과 리뷰를 수집하고, 중간 실패 시 재실행해도 이미 처리한 항목을 건너뛴다
**Depends on**: Phase 2
**Requirements**: SHOP2-01, SHOP2-02, SHOP2-03, SHOP2-04, SHOP2-05, SHOP2-06, SHOP2-07
**Success Criteria** (what must be TRUE):
  1. `python src/crawlers/naver_shopping_phase2.py` 실행 후 1차 JSON 경로를 입력하면, 각 상품 `page_url`을 순회하며 `output/naver_shopping/phase2/details/{uid}.html`(또는 `{uid}.md`)가 생성된다
  2. "상세정보 펼쳐보기" 버튼이 있는 상품은 클릭 후 전체 상세정보가 펼쳐진 HTML로 저장되고, 버튼이 없는 상품은 스킵 로그 출력 후 현재 상태로 저장된다
  3. HTML 깨짐 기준(콘텐츠 < 200자, U+FFFD 존재, 한글 < 10자) 중 하나 이상 해당 시 자동으로 `{uid}.md` 폴백이 생성된다
  4. `output/naver_shopping/phase2/reviews/{uid}_reviews.json`을 열면 `REVIEW_SCROLL_COUNT`회 스크롤로 수집된 리뷰가 중복 없이 저장되어 있다
  5. 처리 중 50번째 상품에서 중단 후 재실행해도 1~49번은 다시 처리하지 않고 50번부터 이어서 실행된다
**Plans**: TBD

### Phase 5: 네이버 블로그 2차
**Goal**: Phase 3 JSON을 입력받아 각 블로그 본문을 HTML로 저장하고, 처리 결과를 index.json에 기록한다
**Depends on**: Phase 3
**Requirements**: BLOG2-01, BLOG2-02, BLOG2-03, BLOG2-04, BLOG2-05
**Success Criteria** (what must be TRUE):
  1. `python src/crawlers/naver_blog_phase2.py` 실행 후 1차 JSON 경로를 입력하면, 각 블로그 url을 순회하며 `output/naver_blog/phase2/{uid}.html`(또는 `{uid}.md`)가 생성된다
  2. `iframe#mainFrame`이 존재하는 구형 블로그는 iframe src URL로 `browser_navigate` 후 본문을 추출하고, 없는 신형 블로그는 `.se-main-container`에서 직접 추출한다 — 두 경우 모두 본문 텍스트가 HTML에 포함된다
  3. HTML 깨짐 기준 해당 시 `{uid}.md`로 폴백 저장되며, 본문 텍스트와 이미지 URL 목록이 MD 형식으로 기록된다
  4. 처리가 완료된 항목마다 즉시 `output/naver_blog/phase2/index.json`에 `{uid, source_url, saved_path, format, crawled_at}` 레코드가 append된다
**Plans**: 3 plans
Plans:
- [x] 05-01-PLAN.md — smoke/단위 테스트 스텁 생성 + Wave 0 iframe DOM 확인 체크포인트
- [x] 05-02-PLAN.md — NaverBlogPhase2Crawler 전체 구현 + 단위 테스트 6개 활성화
- [x] 05-03-PLAN.md — ARCHITECTURE.md + history.md Phase 5 반영 업데이트 (이미 05-02에서 완료됨 — 검증만 수행)

---

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. 공통 인프라 | 3/3 | COMPLETE | 2026-05-18 |
| 2. 네이버 쇼핑 1차 | 3/3 | COMPLETE | 2026-05-19 |
| 3. 네이버 블로그 1차 | 3/3 | COMPLETE | 2026-05-19 |
| 4. 네이버 쇼핑 2차 | 3/3 | COMPLETE | 2026-05-20 |
| 5. 네이버 블로그 2차 | 3/3 | COMPLETE | 2026-05-21 |

---

## Coverage

| REQ-ID | Phase | Status |
|--------|-------|--------|
| CMN-01 | Phase 1 | Complete |
| CMN-02 | Phase 1 | Complete |
| CMN-03 | Phase 1 | Complete |
| CMN-04 | Phase 1 | Complete |
| CMN-05 | Phase 1 | Complete |
| CMN-06 | Phase 1 | Complete |
| SHOP1-01 | Phase 2 | Complete |
| SHOP1-02 | Phase 2 | Complete |
| SHOP1-03 | Phase 2 | Complete |
| SHOP1-04 | Phase 2 | Complete |
| SHOP1-05 | Phase 2 | Complete |
| BLOG1-01 | Phase 3 | Complete |
| BLOG1-02 | Phase 3 | Complete |
| BLOG1-03 | Phase 3 | Complete |
| BLOG1-04 | Phase 3 | Complete |
| BLOG1-05 | Phase 3 | Complete |
| SHOP2-01 | Phase 4 | Complete |
| SHOP2-02 | Phase 4 | Complete |
| SHOP2-03 | Phase 4 | Complete |
| SHOP2-04 | Phase 4 | Complete |
| SHOP2-05 | Phase 4 | Complete |
| SHOP2-06 | Phase 4 | Complete |
| SHOP2-07 | Phase 4 | Complete |
| BLOG2-01 | Phase 5 | Complete |
| BLOG2-02 | Phase 5 | Complete |
| BLOG2-03 | Phase 5 | Complete |
| BLOG2-04 | Phase 5 | Complete |
| BLOG2-05 | Phase 5 | Complete |

**Total: 28/28 requirements mapped — ALL COMPLETE**

---

*Last updated: 2026-05-21 — Phase 5 완료 (05-03 문서 정합성 검증 완료, 전체 프로젝트 완료)*
