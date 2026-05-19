---
phase: 02-네이버-쇼핑-1차
plan: "02"
subsystem: crawlers
tags: [playwright, naver-shopping, crawl, pydantic, smoke-test, wave1]

requires:
  - phase: 02-01
    provides: "Wave 0 확정 셀렉터 전체 (D-02, D-04, D-09, D-12)"

provides:
  - "src/crawlers/naver_shopping_phase1.py — crawl() 전체 구현 (검색+스크롤+추출+저장)"
  - "src/models/shopping.py — ShoppingItem 9개 필드 완성 (original_price, discount_rate, mall_name, is_ad 추가)"
  - "tests/crawlers/test_phase2_smoke.py — pytest.skip() 제거, 실제 검증 로직 활성화"

affects:
  - "02-03 이후: ShoppingItem 모델 9개 필드 기준"

tech-stack:
  added: []
  patterns:
    - "_parse_price_text(): 가격 영역 inner_text에서 할인가/정가/할인율 동시 추출"
    - "data-shp-contents-dtl JSON 파싱으로 click_url 추출 (href 광고 리다이렉트 우회)"
    - "봇 탐지 인증 대기: run_in_executor(None, input, ...) 패턴"
    - "카드 식별: #composite-card-list > * 순회 후 [id^=basic_product_card_information_] count() 체크"

key-files:
  created: []
  modified:
    - src/models/shopping.py
    - src/crawlers/naver_shopping_phase1.py
    - tests/crawlers/test_phase2_smoke.py

key-decisions:
  - "parse_korean_number validator에 original_price 추가 — None은 그대로 통과 처리"
  - "_parse_price_text() 모듈 레벨 헬퍼로 분리 — 단일 책임 원칙 준수"
  - "봇 탐지 인증 대기를 _search() 내에 배치 — goto() 직후 가장 빠른 시점"
  - "smoke 테스트에 EXTENDED_FIELDS 상수 추가 — 9개 필드 전체 검증"

metrics:
  duration: "~3분 (154초)"
  completed: "2026-05-19"
  tasks: 2
  files: 3
---

# Phase 02 Plan 02: crawl() 전체 구현 + smoke 테스트 활성화 Summary

**Wave 0 확정 셀렉터로 NaverShoppingPhase1Crawler crawl() 완전 구현, ShoppingItem 9개 필드 확장, smoke 테스트 3종 활성화**

## Performance

- **Duration:** ~3분 (154초)
- **Started:** 2026-05-19T00:42:08Z
- **Completed:** 2026-05-19T00:44:42Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- ShoppingItem 모델에 original_price, discount_rate, mall_name, is_ad 4개 필드 추가 (총 9개)
- parse_korean_number validator에 original_price 포함, None 통과 처리 추가
- naver_shopping_phase1.py를 4개 메서드(_search, _scroll_to_bottom, _extract_items, crawl) 구조로 완전 구현
- Wave 0 확정 셀렉터 8개를 모듈 레벨 상수로 선언
- _parse_price_text() 헬퍼로 가격 영역 텍스트 파싱 (할인가/정가/할인율 동시 추출)
- 봇 탐지 인증 대기 로직(run_in_executor + input()) _search()에 포함
- test_phase2_smoke.py pytest.skip() 3개 전량 제거, 9개 필드 검증 로직 활성화
- 기존 단위 테스트 34개 전부 통과

## Task Commits

| Task | 이름 | 커밋 | 파일 |
|------|------|------|------|
| 1 | ShoppingItem 모델 + crawl() 전체 구현 | 8bedcaa | src/models/shopping.py, src/crawlers/naver_shopping_phase1.py |
| 2 | smoke 테스트 활성화 | 7f70a70 | tests/crawlers/test_phase2_smoke.py |

## 구현된 셀렉터 상수 (최종값)

| 상수 | 값 | 출처 |
|------|----|------|
| SEARCH_INPUT_SELECTOR | `div[class*="gnbSearch"] input` | D-02 |
| CARD_CONTAINER_SELECTOR | `#composite-card-list` | D-09 |
| NAME_SELECTOR | `[id^="basic_product_card_information_"] strong` | D-04 |
| PRICE_SELECTOR | `[class*="productCardPrice"]` | D-04 |
| REVIEW_SELECTOR | `[class*="productCardReview"] span:nth-child(2)` | D-04 |
| LINK_SELECTOR | `a[class*="basicProductCard_link"]` | D-04 |
| MALL_NAME_SELECTOR | `[class*="mall_name"]` | D-04 |
| AD_INDICATOR_SELECTOR | `[class*="productCardMallLink"] button svg` | D-04 |

## 구현된 메서드 목록

- `_parse_price_text(text)` — 모듈 레벨 헬퍼. 가격 영역 inner_text에서 (price, original_price, discount_rate) 튜플 반환
- `_search(page)` — goto() + 인증 대기 + 키워드 fill + Enter
- `_scroll_to_bottom(page)` — SCROLL_COUNT회 wheel, scrollHeight 비교 조기 종료
- `_extract_items(page)` — #composite-card-list > * 순회, 카드 확인 후 9개 필드 추출
- `crawl()` — 위 3개 오케스트레이션 + write_json 저장

## SHOP1 요구사항 충족 여부

| 요구사항 | 내용 | 상태 |
|----------|------|------|
| SHOP1-01 | 검색 실행 후 상품 목록 수집 | 충족 (_search + _extract_items) |
| SHOP1-02 | 스크롤 루프 SCROLL_COUNT회 또는 조기 종료 | 충족 (_scroll_to_bottom) |
| SHOP1-03 | JSON에 5개 기본 필드 존재 | 충족 (ShoppingItem + write_json) |
| SHOP1-04 | review_count/price가 정수 | 충족 (parse_korean_number validator) |
| SHOP1-05 | URL 없는 카드 스킵 + 경고 로그 | 충족 (_extract_items continue) |

## Deviations from Plan

None - 플랜 사양대로 정확히 실행됨.

CLAUDE.md 준수 확인:
- 잔재 코드("???", "Phase 2에서 구현" 주석) 전량 제거
- 매직 넘버 없음 (SCROLL_COUNT, SCROLL_PIXELS 상수 참조)
- `any` 타입 미사용
- 함수별 단일 책임 원칙 준수

## Known Stubs

없음 — smoke 테스트 3개 모두 실제 검증 로직으로 전환 완료.

## Self-Check: PASSED

| 항목 | 결과 |
|------|------|
| src/models/shopping.py 존재 | FOUND |
| src/crawlers/naver_shopping_phase1.py 존재 | FOUND |
| tests/crawlers/test_phase2_smoke.py 존재 | FOUND |
| 02-02-SUMMARY.md 존재 | FOUND |
| 커밋 8bedcaa 존재 | FOUND |
| 커밋 7f70a70 존재 | FOUND |
