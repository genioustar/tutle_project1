---
phase: 02-네이버-쇼핑-1차
plan: "01"
subsystem: crawlers
tags: [playwright, naver-shopping, dom-selector, css-modules, config, smoke-test]

requires:
  - phase: 01-공통-인프라
    provides: BaseCrawler, ShoppingItem 모델, write_json, human.py, config.py 인프라 전체

provides:
  - "src/config.py에 SCROLL_PIXELS: int = 800 상수 추가"
  - "tests/crawlers/test_phase2_smoke.py — 3개 smoke 테스트 스텁"
  - "Wave 1 구현에 사용할 네이버 쇼핑 셀렉터 전체 확정 (D-02, D-04, D-09, D-12)"

affects:
  - 02-02 (Wave 1 crawl() 구현 — 확정 셀렉터 직접 사용)
  - 02 이후 모든 Phase (ShoppingItem 모델 추가 필드 반영 필요)

tech-stack:
  added: []
  patterns:
    - "smoke 테스트 스텁: pytest.skip()으로 Wave 1 구현 전 SKIP 유지, @pytest.mark.network 마커로 CI 격리"
    - "DOM 셀렉터 확정 워크플로우: headless=False 브라우저로 실제 DOM 점검 후 Wave 구현 착수"

key-files:
  created:
    - tests/crawlers/test_phase2_smoke.py
  modified:
    - src/config.py
    - ARCHITECTURE.md

key-decisions:
  - "D-02 확정: 검색창 셀렉터 = div[class*=\"gnbSearch\"] input (input[type=\"search\"] 동작 안 함)"
  - "D-09 수정: 카드 셀렉터 = #composite-card-list > * (basicList_item 동작 안 함, product_item으로 전환 확인)"
  - "D-04 확정: 상품명 = [id^=\"basic_product_card_information_\"] strong"
  - "D-04 확정: 가격 = [class*=\"productCardPrice\"] inner_text() + 한국어 파싱"
  - "D-04 확정: 리뷰수 = [class*=\"productCardReview\"] span:nth-child(2)"
  - "D-04 확정: URL = a[class*=\"basicProductCard_link\"]의 data-shp-contents-dtl JSON에서 click_url 추출 (href는 광고 리다이렉트)"
  - "D-12 확정: scrollHeight 기준 = document.documentElement.scrollHeight"
  - "ShoppingItem 모델 확장 필요: original_price, discount_rate, mall_name, is_ad 필드 추가 (Wave 1에서 반영)"
  - "봇 탐지 인증 창 대응: goto() 직후 input() 프롬프트로 수동 인증 대기 로직 추가 필요"

patterns-established:
  - "Wave 0 체크포인트: 구현 전 실제 DOM 확인으로 셀렉터 확정 — 가정(ASSUMED) 기반 구현 방지"

requirements-completed:
  - SHOP1-01
  - SHOP1-02
  - SHOP1-05

duration: ~40min
completed: 2026-05-19
---

# Phase 02 Plan 01: Wave 0 준비 Summary

**네이버 쇼핑 DOM 셀렉터 전체 확정 + SCROLL_PIXELS 상수 추가 + smoke 테스트 스텁 3종 생성 (Wave 1 구현 즉시 착수 가능)**

## Performance

- **Duration:** ~40분 (Task 0~2 자동 실행 + Task 3 사용자 DOM 확인)
- **Started:** 2026-05-19
- **Completed:** 2026-05-19
- **Tasks:** 4 (Task 0~2 자동, Task 3 체크포인트)
- **Files modified:** 4 (src/config.py, tests/crawlers/test_phase2_smoke.py, ARCHITECTURE.md x2)

## Accomplishments

- 실제 네이버 쇼핑 DOM을 headless=False 브라우저로 직접 확인해 Wave 1 구현에 사용할 셀렉터를 전량 확정
- src/config.py에 SCROLL_PIXELS: int = 800 상수 추가 (매직 넘버 금지 원칙 준수)
- tests/crawlers/test_phase2_smoke.py 생성 — SHOP1-01/02/03/04/05 커버하는 3개 smoke 테스트 스텁 (현재 SKIP, Wave 1 완료 후 활성화)
- 기존 단위 테스트 34개 전부 통과 확인

## Task Commits

각 태스크는 원자적으로 커밋됨:

1. **Task 0: Generator/Evaluator 에이전트 확인** - (파일 이미 존재, 커밋 없음)
2. **Task 1: config.py SCROLL_PIXELS 상수 추가** - `b081f4f` (chore)
3. **Task 2: Phase 2 smoke 테스트 스텁 생성** - `b3e5e44` (feat)
4. **Task 3: DOM 확인 체크포인트** - 사용자 직접 실행, 결과 이 SUMMARY에 기록

## Files Created/Modified

- `src/config.py` — SCROLL_PIXELS: int = 800 상수 추가 (SCROLL_COUNT 아래)
- `tests/crawlers/test_phase2_smoke.py` — Phase 2 smoke 테스트 스텁 3개 (신규 생성)
- `ARCHITECTURE.md` — config.py 상수 테이블 + 디렉토리 트리 반영 (2회 수정)

## 확정된 셀렉터 (Wave 1 구현 입력값)

### D-02: 검색창 셀렉터

```python
SEARCH_INPUT_SELECTOR = 'div[class*="gnbSearch"] input'
```

- `input[type="search"]` 동작 안 함 (N)
- gnbSearch 클래스를 포함하는 div 내부 input으로 확정

### D-09: 상품 카드 셀렉터 (수정됨)

```python
CARD_CONTAINER_SELECTOR = '#composite-card-list'
CARD_ITEM_SELECTOR = '#composite-card-list > *'  # direct children 순회
CARD_IDENTIFIER = '[class*="product_item"]'       # 카드 내 식별용
```

- `[class^="basicList_item"]` 동작 안 함 — product_item으로 전환 확인
- 카드 컨테이너: `#composite-card-list`
- 아이템: direct children(`> *`) 순회 후 `[class*="product_item"]` 또는 `[id^="basic_product_card_information_"]` 존재로 카드 확인

### D-04: 카드 내부 필드 셀렉터

| 필드 | 셀렉터 | 파싱 방법 |
|------|--------|-----------|
| 상품명 | `[id^="basic_product_card_information_"] strong` | inner_text() 그대로 |
| 가격 (할인가) | `[class*="productCardPrice"]` | inner_text() → 마지막 숫자 추출 |
| 정가 (original_price) | `[class*="productCardPrice"]` | 텍스트에서 "원" suffix 있는 첫 번째 숫자 |
| 할인율 | `[class*="productCardPrice"]` | "%" 앞 숫자 |
| 리뷰수 | `[class*="productCardReview"] span:nth-child(2)` | inner_text() |
| URL (page_url) | `a[class*="basicProductCard_link"]` | data-shp-contents-dtl JSON → click_url 값 |
| 업체명 (mall_name) | `[class*="mall_name"]` | inner_text() |
| 광고여부 (is_ad) | `[class*="productCardMallLink"] button svg` | count() > 0 |

**가격 텍스트 형식 예시:**

```
"할인 전 판매가\n27,900원\n21%\n할인\n21,900"  # 할인 있는 경우
"21,900"                                         # 할인 없는 경우
```

**URL 주의:** `href`는 `ader.naver.com` 광고 리다이렉트 URL → `data-shp-contents-dtl` 속성 JSON의 `click_url` 값 사용

### D-12: scrollHeight 기준

```python
curr_height = await page.evaluate("document.documentElement.scrollHeight")
```

- `document.documentElement.scrollHeight` 사용 (SPA 표준)
- body.scrollHeight 아님

## ShoppingItem 모델 확장 필요사항 (Wave 1 반영)

기존 5개 필드에 아래 4개 추가 필요:

```python
original_price: int | None = None   # 정상가격 (할인 없으면 None)
discount_rate: int | None = None    # 할인율 % (할인 없으면 None)
mall_name: str = ""                 # 업체명
is_ad: bool = False                 # 광고여부
```

## 봇 탐지 인증 대응 (Wave 1 필수)

브라우저 오픈 후 네이버 봇 탐지 인증 창이 먼저 뜸. `_search()` 또는 `crawl()` 메서드에 인증 대기 로직 추가:

```python
# goto() 직후 삽입
await asyncio.get_event_loop().run_in_executor(
    None,
    input,
    "브라우저에서 인증을 완료한 후 Enter를 눌러주세요... "
)
```

## Decisions Made

- D-02 최종: `div[class*="gnbSearch"] input` (gnbSearch prefix 패턴, class 기반 안정성 확보)
- D-09 수정: `#composite-card-list > *` + `[class*="product_item"]` 식별 (basicList_item 완전 교체)
- D-04 최종: productCardPrice 텍스트 전체를 파싱해 할인가/정가/할인율 모두 추출
- D-04 URL: data 속성 JSON에서 click_url 추출 (href 광고 리다이렉트 우회)
- D-12 최종: documentElement.scrollHeight 사용 (body.scrollHeight 아님)
- ShoppingItem 모델: 4개 필드 추가 확정 (original_price, discount_rate, mall_name, is_ad)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] D-09 카드 셀렉터 변경 — basicList_item 동작 안 함 확인**

- **Found during:** Task 3 (체크포인트 DOM 확인)
- **Issue:** CONTEXT.md D-09에서 확정된 `[class^="basicList_item"]` 셀렉터가 현재 네이버 쇼핑 DOM에서 매칭 0개
- **Fix:** `#composite-card-list > *` + `[class*="product_item"]` 패턴으로 교체 확정 (실제 DOM 확인값)
- **Files modified:** Wave 1 구현(02-02-PLAN.md)에서 반영 예정
- **Committed in:** 이 SUMMARY 커밋에 기록

**2. [Rule 2 - Missing Critical] ShoppingItem 모델 필드 추가 확인**

- **Found during:** Task 3 (체크포인트 DOM 확인)
- **Issue:** 실제 DOM에 original_price, discount_rate, mall_name, is_ad 필드가 존재하지만 ShoppingItem 모델에 없음
- **Fix:** Wave 1(02-02-PLAN.md)에서 ShoppingItem 모델 확장 예정
- **Files modified:** src/models/shopping.py (Wave 1에서 수정)
- **Committed in:** Wave 1 커밋에서 처리

**3. [Rule 2 - Missing Critical] 봇 탐지 인증 대기 로직 필요**

- **Found during:** Task 3 (체크포인트 DOM 확인)
- **Issue:** goto() 직후 봇 탐지 인증 창이 먼저 뜨므로, 인증 완료 전에 크롤링이 시작되면 결과 0개
- **Fix:** Wave 1 crawl() 구현 시 인증 대기 input() 프롬프트 추가 예정
- **Files modified:** src/crawlers/naver_shopping_phase1.py (Wave 1에서 수정)
- **Committed in:** Wave 1 커밋에서 처리

---

**Total deviations:** 3개 발견 (1 셀렉터 오류, 2 미구현 필수 기능)
**Impact on plan:** Wave 0 체크포인트가 정확히 이 목적(가정 검증)을 위해 설계됨. Wave 1 구현자가 확정값으로 즉시 착수 가능한 상태.

## Issues Encountered

- D-09 basicList_item 셀렉터: 커뮤니티 보고대로 product_item으로 완전 전환됨 — Wave 0 체크포인트에서 조기 발견
- URL href가 광고 리다이렉트 URL: data-shp-contents-dtl JSON에서 click_url 추출로 해결 방향 확정

## Next Phase Readiness

Wave 1 구현(02-02-PLAN.md)을 즉시 착수할 수 있는 상태:

- 검색창/카드/필드 셀렉터 전체 확정
- SCROLL_PIXELS 상수 준비됨
- smoke 테스트 스텁 준비됨 (crawl() 구현 후 pytest.skip() 제거만 하면 됨)
- ShoppingItem 모델 확장 방향 확정 (4개 추가 필드)
- 봇 탐지 인증 대응 방법 확정

---
*Phase: 02-네이버-쇼핑-1차*
*Completed: 2026-05-19*
