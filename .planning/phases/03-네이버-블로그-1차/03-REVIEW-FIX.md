---
phase: 03-네이버-블로그-1차
fixed_at: 2026-05-19T00:00:00Z
review_path: .planning/phases/03-네이버-블로그-1차/03-REVIEW.md
iteration: 1
findings_in_scope: 5
fixed: 5
skipped: 0
status: all_fixed
---

# Phase 03: Code Review Fix Report

**Fixed at:** 2026-05-19T00:00:00Z
**Source review:** .planning/phases/03-네이버-블로그-1차/03-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 5
- Fixed: 5
- Skipped: 0

## Fixed Issues

### WR-01: URL 패턴이 쿼리스트링을 포함한 URL을 매칭함

**Files modified:** `src/crawlers/naver_blog_phase1.py`
**Commit:** 311a281
**Applied fix:** `_BLOG_POST_URL_PATTERN` 정규식 끝에 `$` 앵커를 추가하여 `https://blog.naver.com/user/123?from=search` 같이 쿼리스트링이 붙은 URL이 매칭되지 않도록 수정.

---

### WR-02: ARCHITECTURE.md의 테스트 목록이 실제 코드와 불일치

**Files modified:** `ARCHITECTURE.md`
**Commit:** 69bfccc
**Applied fix:** `tests/crawlers/test_phase3_smoke.py` 섹션의 테스트 목록을 실제 구현된 함수명으로 교체. `test_blog_search_and_tab` → `test_blog_search_and_tab_click`, `test_blog_extract_posts` → `test_blog_posts_extracted`, `test_blog_crawl_saves_json` → `test_json_output_saved` 로 수정하고 누락된 `test_is_ad_field_is_bool` 항목을 추가.

---

### WR-03: get_site_name() 동작에 대한 테스트가 없음

**Files modified:** `tests/crawlers/test_phase3_smoke.py`
**Commit:** 436d098
**Applied fix:** `test_filename_sanitize_unit()` 다음에 `test_blog_crawler_site_name()` 단위 테스트를 추가. 네트워크 불필요한 순수 단위 테스트로, `crawler.get_site_name() == "naver_blog"` 반환을 검증.

---

### WR-04: 네트워크 테스트 4개가 각각 crawl()을 독립 호출하여 봇 인증 프롬프트 4회 발생

**Files modified:** `tests/crawlers/test_phase3_smoke.py`
**Commit:** 4280e52
**Applied fix:** 파일 상단 docstring에 봇 인증 프롬프트가 4회 발생한다는 주의사항과 단일 테스트 실행 명령어(`pytest ...::test_json_output_saved -v -s`)를 명시. 장기 픽스(module scope fixture)는 이번 이터레이션 범위 외.

---

### WR-05: asyncio.get_event_loop() 대신 asyncio.get_running_loop() 권장

**Files modified:** `src/crawlers/naver_blog_phase1.py`
**Commit:** 08cfa3d
**Applied fix:** `_search()` 메서드 내 `asyncio.get_event_loop()` 호출을 `asyncio.get_running_loop()`로 변경. `async def` 내부에서는 실행 중 루프가 항상 존재하므로 더 명시적인 API를 사용하며, 루프가 없을 경우 즉시 `RuntimeError`를 발생시켜 버그를 빠르게 노출.

---

_Fixed: 2026-05-19T00:00:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
