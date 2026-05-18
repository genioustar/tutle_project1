# Requirements — product-miner

## v1 Requirements

### 공통 인프라 (CMN)

- [x] **CMN-01
**: `src/config.py`에 `SCROLL_COUNT=10`, `REVIEW_SCROLL_COUNT=100`, `MIN_DELAY_SEC`, `MAX_DELAY_SEC` 상수를 정의하고 크롤러가 이를 참조한다
- [ ] **CMN-02**: 각 크롤러 스크립트는 직접 실행 후 프롬프트에서 키워드/상품명을 입력받아 시작한다
- [x] **CMN-03
**: 모든 Playwright MCP 조작은 클릭 300~800ms, 스크롤 800~2000ms, 항목 간 이동 2000~5000ms 범위의 랜덤 딜레이를 적용한다 (`src/utils/human.py`)
- [x] **CMN-04
**: uid는 크롤링 순서대로 1부터 증가하는 정수를 사용한다
- [x] **CMN-05
**: 모든 파일 저장 시 `encoding="utf-8"` 을 명시한다
- [x] **CMN-06
**: Pydantic v2 모델로 수집 데이터의 스키마를 정의한다 (`src/models/`)

### 네이버 쇼핑 1차 (SHOP1)

- [ ] **SHOP1-01**: 사용자가 상품명을 프롬프트에서 입력하면 `https://shopping.naver.com/`에서 검색한다
- [ ] **SHOP1-02**: 검색 결과 페이지에서 `browser_mouse_wheel`로 `SCROLL_COUNT`회 스크롤하며 상품 목록을 수집한다
- [ ] **SHOP1-03**: 각 상품에서 uid(순번), 상품명, page_url, 리뷰수, 가격을 수집한다 (가격/리뷰수는 숫자만 파싱: `"12,900원"` → `12900`)
- [ ] **SHOP1-04**: 결과를 `output/naver_shopping/phase1_{키워드}_{YYYYMMDD}.json`에 저장한다
- [ ] **SHOP1-05**: 각 상품 카드 셀렉터는 `[class^="basicList_item"]` prefix 매칭 패턴을 사용한다 (CSS Modules 해시 대응)

### 네이버 쇼핑 2차 (SHOP2)

- [ ] **SHOP2-01**: 실행 시 1차 JSON 파일 경로를 프롬프트에서 입력받아 순회한다
- [ ] **SHOP2-02**: 각 상품 page_url로 이동 후 "상세정보 펼쳐보기" 버튼을 클릭해 상세정보를 펼친다 (버튼이 없으면 스킵)
- [ ] **SHOP2-03**: `browser_evaluate("() => document.documentElement.outerHTML")`로 HTML을 추출하고 `output/naver_shopping/phase2/details/{uid}.html`로 저장한다
- [ ] **SHOP2-04**: HTML 깨짐 감지 기준(콘텐츠 < 200자, U+FFFD 존재, 한글 < 10자) 중 하나라도 해당하면 텍스트+이미지 URL을 `{uid}.md`로 폴백 저장한다
- [ ] **SHOP2-05**: "리뷰 전체보기" 버튼 클릭 후 `REVIEW_SCROLL_COUNT`회 스크롤하며 리뷰를 수집한다
- [ ] **SHOP2-06**: 리뷰를 `output/naver_shopping/phase2/reviews/{uid}_reviews.json`에 저장한다
- [ ] **SHOP2-07**: 처리 완료된 uid를 즉시 기록해 중간 실패 시 재실행 시 중복 처리하지 않는다

### 네이버 블로그 1차 (BLOG1)

- [ ] **BLOG1-01**: 사용자가 키워드를 프롬프트에서 입력하면 `https://www.naver.com/`에서 검색한다
- [ ] **BLOG1-02**: 검색 결과 페이지에서 "블로그" 탭을 클릭한다
- [ ] **BLOG1-03**: 각 블로그 게시글에서 uid(순번), 글쓴이, 광고여부, 글제목, url을 수집한다
- [ ] **BLOG1-04**: 광고여부는 글쓴이와 같은 div에 svg 태그가 존재하면 `true`로 판정한다 (`li.bx .user_info svg` count > 0)
- [ ] **BLOG1-05**: 결과를 `output/naver_blog/phase1_{키워드}_{YYYYMMDD}.json`에 저장한다

### 네이버 블로그 2차 (BLOG2)

- [ ] **BLOG2-01**: 실행 시 1차 JSON 파일 경로를 프롬프트에서 입력받아 순회한다
- [ ] **BLOG2-02**: 각 블로그 url 방문 후 iframe(`#mainFrame`) 존재 여부를 확인한다 — 존재하면 iframe src URL로 `browser_navigate`, 없으면 `.se-main-container`에서 직접 추출한다
- [ ] **BLOG2-03**: 본문 전체를 `output/naver_blog/phase2/{uid}.html`로 저장한다
- [ ] **BLOG2-04**: HTML 깨짐 감지 기준 중 하나라도 해당하면 텍스트+이미지 URL을 `{uid}.md`로 폴백 저장한다
- [ ] **BLOG2-05**: 처리 결과(uid, 저장 파일 경로)를 `output/naver_blog/phase2/index.json`에 append 방식으로 기록한다

---

## v2 Requirements (미래 고려, 현재 범위 외)

- 처리 완료 uid 추적 기반 이어하기(resume) 기능 — Phase 2 중간 실패 후 재실행 시 이미 처리한 uid를 건너뜀
- 네이버 쇼핑 1차 수집 시 `crawled_at` 타임스탬프 추가 (stale URL 감지용)
- 스케줄러/자동 반복 실행
- DB 저장 (현재 JSON 파일로 충분)

---

## Out of Scope

- 로그인 기반 크롤링 — 세션 관리 복잡도 과다
- 네이버 쇼핑/블로그 외 다른 사이트 — 현재 요구사항 외
- 이미지 파일 로컬 다운로드 — URL 참조 방식으로 충분 (합의됨)
- CLI 파서 (`argparse`, `click`) — 프롬프트 입력 방식으로 충분 (합의됨)

---

## Traceability

| REQ-ID | Phase | Status |
|--------|-------|--------|
| CMN-01 | Phase 1 — 공통 인프라 | Pending |
| CMN-02 | Phase 1 — 공통 인프라 | Pending |
| CMN-03 | Phase 1 — 공통 인프라 | Pending |
| CMN-04 | Phase 1 — 공통 인프라 | Pending |
| CMN-05 | Phase 1 — 공통 인프라 | Pending |
| CMN-06 | Phase 1 — 공통 인프라 | Pending |
| SHOP1-01 | Phase 2 — 네이버 쇼핑 1차 | Pending |
| SHOP1-02 | Phase 2 — 네이버 쇼핑 1차 | Pending |
| SHOP1-03 | Phase 2 — 네이버 쇼핑 1차 | Pending |
| SHOP1-04 | Phase 2 — 네이버 쇼핑 1차 | Pending |
| SHOP1-05 | Phase 2 — 네이버 쇼핑 1차 | Pending |
| BLOG1-01 | Phase 3 — 네이버 블로그 1차 | Pending |
| BLOG1-02 | Phase 3 — 네이버 블로그 1차 | Pending |
| BLOG1-03 | Phase 3 — 네이버 블로그 1차 | Pending |
| BLOG1-04 | Phase 3 — 네이버 블로그 1차 | Pending |
| BLOG1-05 | Phase 3 — 네이버 블로그 1차 | Pending |
| SHOP2-01 | Phase 4 — 네이버 쇼핑 2차 | Pending |
| SHOP2-02 | Phase 4 — 네이버 쇼핑 2차 | Pending |
| SHOP2-03 | Phase 4 — 네이버 쇼핑 2차 | Pending |
| SHOP2-04 | Phase 4 — 네이버 쇼핑 2차 | Pending |
| SHOP2-05 | Phase 4 — 네이버 쇼핑 2차 | Pending |
| SHOP2-06 | Phase 4 — 네이버 쇼핑 2차 | Pending |
| SHOP2-07 | Phase 4 — 네이버 쇼핑 2차 | Pending |
| BLOG2-01 | Phase 5 — 네이버 블로그 2차 | Pending |
| BLOG2-02 | Phase 5 — 네이버 블로그 2차 | Pending |
| BLOG2-03 | Phase 5 — 네이버 블로그 2차 | Pending |
| BLOG2-04 | Phase 5 — 네이버 블로그 2차 | Pending |
| BLOG2-05 | Phase 5 — 네이버 블로그 2차 | Pending |

**Coverage: 28/28 requirements mapped**
