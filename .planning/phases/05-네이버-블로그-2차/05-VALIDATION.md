---
phase: 5
slug: 네이버-블로그-2차
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-05-20
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | pyproject.toml |
| **Quick run command** | `.venv/bin/python -m pytest tests/test_phase5_crawler.py -x -q` |
| **Full suite command** | `.venv/bin/python -m pytest tests/ -x --ignore=tests/crawlers -q` |
| **Estimated runtime** | ~1 second (단위 테스트), smoke 제외 |

---

## Sampling Rate

- **After every task commit:** Run `.venv/bin/python -m pytest tests/test_phase5_crawler.py -x -q`
- **After every plan wave:** Run `.venv/bin/python -m pytest tests/ -x --ignore=tests/crawlers -q`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** ~2 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 05-01-T1 | 01 | 0 | BLOG2-02 | smoke stub | `pytest tests/crawlers/test_phase5_smoke.py -x` (skipped) | ❌ W0 | ⬜ pending |
| 05-01-T2 | 01 | 0 | BLOG2-01, BLOG2-05 | unit stub | `pytest tests/test_phase5_crawler.py -x` (skipped) | ❌ W0 | ⬜ pending |
| 05-01-T3 | 01 | 0 | BLOG2-02 | manual (DOM 확인) | N/A — Wave 0 체크포인트 | N/A | ⬜ pending |
| 05-02-T1 | 02 | 1 | BLOG2-01~05 | unit + smoke stub | `pytest tests/test_phase5_crawler.py -x -v` | ❌ W0 | ⬜ pending |
| 05-02-T2 | 02 | 1 | BLOG2-01, BLOG2-05 | unit | `pytest tests/test_phase5_crawler.py -x -v` + `pytest tests/ -x --ignore=tests/crawlers -q` | ❌ W0 | ⬜ pending |
| 05-03-T1 | 03 | 2 | — | manual (문서 검증) | `grep -n "naver_blog_phase2" ARCHITECTURE.md` | ✅ | ⬜ pending |
| 05-03-T2 | 03 | 2 | — | manual (문서 검증) | `grep -n "BLOG2\|NaverBlogPhase2" history.md` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/crawlers/test_phase5_smoke.py` — smoke 테스트 스텁 4개 (pytest.skip 상태로 생성)
- [ ] `tests/test_phase5_crawler.py` — 단위 테스트 스텁 6개 (pytest.skip 상태로 생성)

*기존 테스트 인프라(pytest, pyproject.toml) 재사용 — 신규 설치 불필요.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Wave 0 DOM 확인: iframe#mainFrame src URL 형식 | BLOG2-02 | 실제 브라우저 접근 필요 | 실제 블로그 URL 2개 방문 후 iframe src 출력 확인 (05-01 Task 3) |
| 구형 블로그 iframe navigate 후 HTML 저장 | BLOG2-02, BLOG2-03 | 실제 브라우저 + 네이버 접근 필요 | `pytest tests/crawlers/test_phase5_smoke.py::test_iframe_blog_html_saved` (smoke) |
| 신형 블로그 .se-main-container 직접 추출 | BLOG2-02, BLOG2-03 | 실제 브라우저 + 네이버 접근 필요 | `pytest tests/crawlers/test_phase5_smoke.py::test_spa_blog_html_saved` (smoke) |
| 이어하기: 중단 후 재실행 시 처리 완료 항목 스킵 | BLOG2-05 | 상태 지속성 확인 필요 | 단위 테스트 `test_resume_skips_processed`로 커버 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 2s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
