---
phase: 04-네이버-쇼핑-2차
plan: "02"
wave: 1
status: completed
date: 2026-05-20
---

# Wave 1 구현 결과 — NaverShoppingPhase2Crawler

## Task 1: naver_shopping_phase2.py 구현 (완료)

### 생성된 파일
- `src/crawlers/naver_shopping_phase2.py`

### 주요 구성
**헬퍼 함수 3종 (모듈 최상위):**
- `_load_phase1_items(json_path)` — Phase 1 JSON 로드 → list[dict]
- `_load_processed_uids(index_path)` — index.json에서 처리 완료 uid set 복원
- `_record_processed(uid, saved_path, index_path)` — 처리 완료 uid 즉시 append

**NaverShoppingPhase2Crawler 클래스:**
- `_navigate_to_product()` — 상품 상세 페이지 이동 + 봇 탐지 감지
- `_expand_detail()` — 상세정보 펼쳐보기 버튼 Optional 클릭
- `_save_detail_html()` — HTML 저장 + 깨짐 감지 시 MD 폴백
- `_collect_reviews()` — 리뷰 전체보기 클릭 + 스크롤 + 중복 제거
- `crawl()` — Phase 1 JSON 순회 + 이어하기 기록

### Wave 0 확정 셀렉터 반영
```python
DETAIL_EXPAND_SELECTOR = 'button[data-shp-area="detailitm.more"]'
REVIEW_BTN_SELECTOR    = 'button[data-shp-area="sprvrpre.more"]'
REVIEW_CARD_SELECTOR   = 'li:has([data-shp-area="sprvarevlist_l.review"])'
```

### 이어하기 로직 (index.json 스키마)
```json
[
  {"uid": 1, "saved_path": "output/naver_shopping/phase2/details/1.html"},
  {"uid": 2, "saved_path": "output/naver_shopping/phase2/details/2.md"}
]
```
- HTML + 리뷰 저장 성공 후에만 `_record_processed` 호출 (Pitfall 3 방지)
- 재실행 시 index.json 로드 → processed_uids set → 루프에서 `in` 체크로 스킵

## Task 2: 단위 테스트 7개 활성화 (완료)

- `tests/test_phase2_crawler.py` — pytest.skip() 없이 실제 구현
- 7개 모두 PASSED

### 테스트 결과
```
tests/test_phase2_crawler.py::test_load_phase1_items_returns_list PASSED
tests/test_phase2_crawler.py::test_load_processed_uids_empty PASSED
tests/test_phase2_crawler.py::test_load_processed_uids_existing PASSED
tests/test_phase2_crawler.py::test_record_processed_creates_file PASSED
tests/test_phase2_crawler.py::test_record_processed_appends PASSED
tests/test_phase2_crawler.py::test_resume_skips_processed PASSED
tests/test_phase2_crawler.py::test_detail_button_optional PASSED

7 passed in 0.05s
```

### 전체 단위 테스트
```
46 passed in 0.18s
```
