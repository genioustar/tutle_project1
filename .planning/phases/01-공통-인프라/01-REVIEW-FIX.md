---
phase: 01-공통-인프라
fixed_at: 2026-05-18T00:00:00Z
review_path: .planning/phases/01-공통-인프라/01-REVIEW.md
iteration: 1
findings_in_scope: 5
fixed: 5
skipped: 0
status: all_fixed
---

# Phase 01: Code Review Fix Report

**Fixed at:** 2026-05-18T00:00:00Z
**Source review:** .planning/phases/01-공통-인프라/01-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 5
- Fixed: 5
- Skipped: 0

## Fixed Issues

### WR-01: `crawl()` 예외 발생 시 브라우저 리소스 누수

**Files modified:** `src/crawlers/naver_shopping_phase1.py`
**Commit:** 53e2859
**Applied fix:** `browser.close()` 호출을 `try/finally` 블록으로 감싸, `page.goto()` 등에서 예외 발생 시에도 chromium 프로세스가 반드시 종료되도록 수정.

---

### WR-02: `parse_korean_number`에서 빈 문자열 입력 시 무음으로 0 반환

**Files modified:** `src/models/shopping.py`
**Commit:** fd662c3
**Applied fix:** `digits`가 빈 문자열일 때 `0`을 반환하던 로직을 `raise ValueError(f"숫자를 추출할 수 없습니다: {value!r}")`로 교체. 빈 문자열이나 숫자 없는 문자열이 조용히 0으로 저장되는 것을 방지.

---

### WR-03: `is_content_broken`에 `None` 입력 시 `TypeError` 발생

**Files modified:** `src/utils/content_validator.py`
**Commit:** 84b8401
**Applied fix:** 함수 시그니처를 `html: str | None`으로 변경하고, 함수 진입 시 `if html is None: return True` 가드를 추가. docstring에도 None 기준 명시.

---

### WR-04: smoke test의 `selector_count >= 0` 어설션이 항상 참

**Files modified:** `tests/crawlers/test_phase1_smoke.py`
**Commit:** 4210461
**Applied fix:** 항상 참인 `assert selector_count >= 0` 어설션과 관련 locator 호출을 제거하고, Phase 2에서 `> 0`으로 강화할 수 있도록 주석 처리된 코드로 교체. Phase 1에서는 URL 검증이 주 기준임을 명시.

---

### WR-05: `human.py` 딜레이 범위 값이 `config.py` 상수와 연결되지 않음

**Files modified:** `src/utils/human.py`
**Commit:** bfe683a
**Applied fix:** `from src.config import MAX_DELAY_SEC, MIN_DELAY_SEC` import 추가. 중간 딜레이 경계값(`CLICK_DELAY_MAX`, `SCROLL_DELAY_MIN`, `SCROLL_DELAY_MAX`, `MOVE_DELAY_MIN`)을 모듈 수준 상수로 추출. 각 딜레이 함수가 하드코딩 대신 상수를 참조하도록 수정.

---

_Fixed: 2026-05-18T00:00:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
