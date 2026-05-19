---
phase: 2
slug: 네이버-쇼핑-1차
status: active
nyquist_compliant: true
wave_0_complete: true
created: 2026-05-18
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.0+ + pytest-asyncio 0.23+ |
| **Config file** | pyproject.toml (`asyncio_mode = "auto"`) |
| **Quick run command** | `python -m pytest tests/ -x --ignore=tests/crawlers` |
| **Full suite command** | `python -m pytest tests/ --ignore=tests/crawlers` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/ -x --ignore=tests/crawlers`
- **After every plan wave:** Run `python -m pytest tests/ --ignore=tests/crawlers`
- **Before `/gsd-verify-work`:** Full suite must be green + smoke test `python -m pytest tests/crawlers/ -v -s` 수동 통과
- **Max feedback latency:** ~30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------------|-----------|-------------------|-------------|--------|
| 2-01-01 | 01 | 0 | SHOP1-01, SHOP1-02, SHOP1-05 | N/A | smoke/network | `pytest tests/crawlers/ -k "shopping" -v -s` | ❌ Wave 0 신규 | ⬜ pending |
| 2-01-02 | 01 | 1 | SHOP1-01 | N/A | smoke/network | `pytest tests/crawlers/ -k "search" -v -s` | ❌ Wave 0 의존 | ⬜ pending |
| 2-01-03 | 01 | 1 | SHOP1-02 | N/A | smoke/network | `pytest tests/crawlers/ -k "scroll" -v -s` | ❌ Wave 0 의존 | ⬜ pending |
| 2-01-04 | 01 | 1 | SHOP1-03 | N/A | unit | `pytest tests/test_models.py -x` | ✅ 기존 | ⬜ pending |
| 2-01-05 | 01 | 1 | SHOP1-04 | N/A | unit | `pytest tests/test_file_writer.py -x` | ✅ 기존 | ⬜ pending |
| 2-01-06 | 01 | 1 | SHOP1-05 | N/A | smoke/network | `pytest tests/crawlers/ -k "selector" -v -s` | ❌ Wave 0 의존 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/crawlers/test_phase2_smoke.py` — SHOP1-01, SHOP1-02, SHOP1-05 smoke 테스트
  - `test_search_executes_and_results_load`: 검색 실행 후 `[class^="basicList_item"]` 카드 count > 0 확인
  - `test_scroll_loop_completes`: 스크롤 루프 SCROLL_COUNT회 또는 조기 종료 동작 확인
  - `test_json_output_fields`: 저장된 JSON에 `uid`, `product_name`, `page_url`, `review_count`, `price` 5개 필드 모두 존재 확인

*기존 인프라(`test_models.py`, `test_file_writer.py`)는 SHOP1-03/04를 이미 커버.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `basicList_item` 셀렉터 실제 동작 여부 | SHOP1-05 | 네이버 쇼핑 실제 DOM은 자동화 환경에서 재현 어려움 | Wave 0: `python src/crawlers/naver_shopping_phase1.py` 실행, "에어팟" 검색 후 카드 수집 확인 |
| 스크롤 조기 종료 동작 | SHOP1-02 | scrollHeight 비교는 실제 SPA에서만 검증 가능 | Wave 0: 스크롤 루프 실행 로그에서 "조기 종료" 메시지 확인 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
