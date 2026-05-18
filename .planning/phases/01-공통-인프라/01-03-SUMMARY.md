---
phase: "01"
plan: "03"
subsystem: "공통 인프라"
tags: [base-crawler, playwright, tdd, architecture, headless, webdriver-patch]
dependency_graph:
  requires:
    - src/config.py  # NAVER_LOCALE, NAVER_TIMEZONE, USER_AGENT (Plan 02 산출물)
  provides:
    - src/crawlers/_base.py  # headless=False, _create_context(), crawl(), get_site_name()
    - tests/test_base_crawler.py
    - ARCHITECTURE.md
  affects:
    - "Phase 2~5 모든 크롤러 (_create_context 상속, headless 기본값 False)"
tech_stack:
  added:
    - "playwright.async_api.Browser, BrowserContext (타입 힌트 + 실제 사용)"
  patterns:
    - "TDD: RED(5 failed) → GREEN(6 passed)"
    - "context.add_init_script() webdriver 패치 단일화 (D-04b)"
    - "mock-based async 테스트: AsyncMock + MagicMock"
key_files:
  created:
    - tests/test_base_crawler.py
  modified:
    - src/crawlers/_base.py
    - ARCHITECTURE.md
    - history.md
decisions:
  - "headless 기본값 False — 네이버 봇 탐지 회피 (D-14)"
  - "_create_context()에서 add_init_script 1회 등록 — 모든 신규 페이지 자동 적용 (D-04b)"
  - "RETRY_LIMIT, DEFAULT_TIMEOUT_MS 완전 제거 — 호출처 0회 (하네스 원칙 2)"
metrics:
  duration: "약 5분"
  completed_date: "2026-05-18"
  tasks_completed: 2
  files_created: 1
  files_modified: 3
  tests_passed: 34
---

# Phase 1 Plan 03: BaseCrawler 수정 및 ARCHITECTURE.md 신규 작성 Summary

**One-liner:** headless=False + _create_context(add_init_script webdriver 패치) 통합, 잔재 상수 제거, ARCHITECTURE.md 전면 재작성을 TDD(6개 mock 테스트)로 완료해 Phase 2~5 크롤러 봇 탐지 우회 기반 확립

---

## 완료된 태스크

| Task | 이름 | 커밋 | 핵심 파일 |
|------|------|------|-----------|
| 1 | _base.py 수정 + test_base_crawler.py (TDD) | f879636 | src/crawlers/_base.py, tests/test_base_crawler.py |
| 2 | ARCHITECTURE.md 전면 재작성 + history.md 업데이트 | 2cebc8a | ARCHITECTURE.md, history.md |

---

## 구현 결과

### src/crawlers/_base.py

변경 전 → 변경 후:

- `headless: bool = True` → `headless: bool = False` (D-14)
- `RETRY_LIMIT = 3`, `DEFAULT_TIMEOUT_MS = 30_000` 완전 제거 (호출처 0회 — 하네스 원칙 2)
- `_create_context(browser: Browser) -> BrowserContext` 신규 추가 (D-05):
  - `browser.new_context(locale=NAVER_LOCALE, timezone_id=NAVER_TIMEZONE, user_agent=USER_AGENT)`
  - `context.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")` (D-04b)
- `from src.config import NAVER_LOCALE, NAVER_TIMEZONE, USER_AGENT` import 추가
- 독스트링: "Playwright MCP 세션 관리" → "Playwright BrowserContext 관리"

### tests/test_base_crawler.py

6개 단위 테스트 (mock-based, asyncio_mode=auto):

| 테스트 | 검증 내용 |
|--------|-----------|
| test_headless_default_is_false | headless 기본값 False |
| test_headless_can_be_overridden | headless=True 명시 시 True |
| test_create_context_calls_new_context_with_correct_args | new_context() locale/timezone/UA 인자 검증 |
| test_create_context_adds_webdriver_init_script | add_init_script() webdriver 패치 스크립트 검증 |
| test_retry_limit_not_in_module | RETRY_LIMIT 모듈 네임스페이스에 없음 |
| test_default_timeout_ms_not_in_module | DEFAULT_TIMEOUT_MS 모듈 네임스페이스에 없음 |

### ARCHITECTURE.md

전면 재작성 — 프로젝트 개요, 실제 디렉토리 트리, 모듈별 역할/공개 API, 데이터 흐름, Phase 1 수정 이력(SUPERSEDED 포함) 반영.

---

## TDD 게이트 준수

| 게이트 | 상태 | 설명 |
|--------|------|------|
| RED | f879636 이전 확인 | 5 failed (headless=True, _create_context 없음, 잔재 상수 존재) |
| GREEN | f879636 | 6 passed — _base.py 수정 후 전체 통과 |

---

## Deviations from Plan

없음 — 플랜 그대로 실행됨.

---

## Known Stubs

없음. `_create_context()`는 실제 구현을 포함하며 mock 테스트로 검증됨. `crawl()`은 추상 메서드로 Phase 2에서 구현 예정 (스텁 아님 — 설계 의도).

---

## Threat Flags

없음. T-03-01(add_init_script 스크립트 하드코딩 단일 상수) 위협은 외부 입력 경로 없으므로 코드 리뷰로 완화됨.

---

## Self-Check: PASSED

파일 존재 확인:
- src/crawlers/_base.py: FOUND
- tests/test_base_crawler.py: FOUND
- ARCHITECTURE.md: FOUND
- history.md: FOUND (D-04b SUPERSEDED 항목 포함)

커밋 존재 확인:
- f879636 (Task 1): FOUND
- 2cebc8a (Task 2): FOUND

테스트 결과: 34 passed, 0 failed
