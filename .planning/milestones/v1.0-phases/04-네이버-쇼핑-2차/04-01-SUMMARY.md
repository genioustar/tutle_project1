---
phase: 04-네이버-쇼핑-2차
plan: "01"
wave: 0
status: completed
date: 2026-05-20
---

# Wave 0 체크포인트 — DOM 셀렉터 확정 결과

## Task 1: _parse_price_text 버그 픽스 (완료)

- 버그: `productCardPrice` 영역 텍스트에서 배송비 라인이 마지막 숫자로 파싱되어 price로 저장
- 픽스: "배송" 키워드 포함 라인을 건너뜀
- 영향: phase1_에어팟_20260519.json 기준 47개 중 27개 상품이 price=2500(배송비)으로 잘못 저장되던 것 수정
- 커밋: 753ea3b

## Task 2: 테스트 스텁 생성 (완료)

- `tests/test_phase2_crawler.py` — 이어하기 로직 단위 테스트 7종 (pytest.skip 상태)
- `tests/crawlers/test_phase4_smoke.py` — smoke 테스트 4종 (pytest.skip 상태)
- 커밋: 95e45ec

## Task 3: DOM 셀렉터 확정 (완료)

### 분석 방법
- Playwright MCP를 활용해 실제 smartstore.naver.com 상품 상세 페이지 접근
- 대상 URL: `https://smartstore.naver.com/newpods/products/11467173830` (에어팟4세대 상품)
- Phase 1 JSON의 `page_url` 필드 직접 활용 → 봇 탐지 없이 접근 성공

### 확정된 셀렉터 (D-01~D-04)

#### D-01: 상세정보 펼쳐보기 버튼
```
DETAIL_EXPAND_SELECTOR = 'button[data-shp-area="detailitm.more"]'
```
- `aria-expanded="false"` 상태일 때 존재 (이미 펼쳐진 경우 없을 수 있음)
- Optional 처리 필수: `locator.all()` count 체크 후 클릭

#### D-02: 리뷰 전체보기 버튼
```
REVIEW_BTN_SELECTOR = 'button[data-shp-area="sprvrpre.more"]'
```
- 클릭 시 동일 페이지 내 인라인으로 전체 리뷰 로드 (URL 변경 없음)
- 클릭 후 `[data-shp-area="sprvarevlist_l.review"]` 요소가 등장

#### D-03: 리뷰 카드 셀렉터
```
REVIEW_CARD_SELECTOR = 'li:has([data-shp-area="sprvarevlist_l.review"])'
```
- 리뷰 전체보기 클릭 후 로드됨
- 18개 리뷰 모두 동시 로드 (소규모 상품 기준; 대형 상품은 스크롤 페이지네이션 가능)

### 리뷰 카드 내부 필드 추출 방법

각 `li` 카드 내부 구조:

| 필드 | 추출 방법 | 비고 |
|------|-----------|------|
| 별점 | `div` 직접 텍스트 노드 중 `/^[1-5]$/` 매칭 | CSS Module hash 클래스 불안정 |
| 리뷰 텍스트 | `[data-shp-area="sprvarevlist_l.review"]` inner_text | 안정적 셀렉터 |
| 날짜 | `inner_text()` 전체에서 `\d{2}\.\d{2}\.\d{2}\.` regex | 구조 추출 대신 regex |
| 리뷰어명 | `inner_text()` 전체 파싱 또는 구조적 span | 2번째 또는 3번째 span |
| 옵션 | `[data-shp-area="sprvarevlist_l.optmore"]` 또는 "옵션선택:" 포함 텍스트 | |

### 확인된 동작 패턴

1. **봇 탐지**: Phase 1 JSON의 `page_url` 직접 접근 → CAPTCHA 없이 통과
   - 단, 세션 만료 또는 반복 접근 시 `nid.naver.com` 리다이렉트 가능
   - 감지 조건: URL에 `nid.naver.com` 포함 또는 페이지 타이틀에 "보안" 포함

2. **상세정보 펼쳐보기**: 존재하지 않는 경우 있음 (짧은 상품 설명 시)
   - `locator.all()` count == 0이면 스킵

3. **리뷰 전체보기**: 동일 페이지 SPA 로드
   - 클릭 후 `[data-shp-area="sprvarevlist_l.review"]` 출현까지 대기 필요

4. **HTML 저장**: `page.content()` 또는 `page.inner_html("body")` 사용
   - 깨짐 감지: `is_content_broken()` 재사용 (BaseCrawler 또는 utils)

### A1~A3 가정 검증 결과

| 가정 | 결과 |
|------|------|
| A1: 리뷰가 동일 페이지에 로드됨 | **확인** — URL 변경 없이 인라인 로드 |
| A2: set[int] dedup으로 이어하기 가능 | **유지** — uid 기반 |
| A3: 배송 키워드가 productCardPrice에 항상 포함 | **확인** — "배송" 포함 라인 필터링 픽스 완료 |
