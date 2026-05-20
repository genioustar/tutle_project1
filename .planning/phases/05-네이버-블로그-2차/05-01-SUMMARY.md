---
plan: 05-01
phase: 05-네이버-블로그-2차
status: complete
completed: 2026-05-21
---

# Plan 05-01 Summary: 테스트 스텁 생성 + Wave 0 DOM 확인

## What Was Built

- `tests/crawlers/test_phase5_smoke.py` — 4개 smoke 테스트 스텁 (4 skipped)
- `tests/test_phase5_crawler.py` — 6개 단위 테스트 스텁 (ImportError 시 모듈 스킵)

## Wave 0 DOM 확인 결과

### 구형 블로그 (URL 1)
- URL: https://blog.naver.com/althwkd97/224216663456
- iframe#mainFrame count (domcontentloaded 직후): **1**
- iframe#mainFrame count (3초 후): **1**
- iframe src URL: `/PostView.naver?blogId=althwkd97&logNo=224216663456&redirect=Dlog&widgetTypeCall=true&noTrackingCode=true&directAccess=false`
- iframe src 형식: **상대URL** (`/`로 시작)

### 구형 블로그 (URL 2~4, 추가 확인)
- https://blog.naver.com/subinxxxx/224264324057 → iframe count=1, 상대URL
- https://blog.naver.com/jh_11_03/224260044814 → iframe count=1, 상대URL
- https://blog.naver.com/aggggpark/224082368782 → iframe count=1, 상대URL

**Phase 3 수집 데이터 27개 전체가 구형 블로그 패턴(iframe 있음)**

### iframe 내부 확인
- `https://blog.naver.com` + iframe_src 로 직접 접근 시 `.se-main-container` count=1 확인
- HTML 길이 319,628 bytes — 실제 콘텐츠 포함 확인

### 신형 블로그 (현재 데이터셋 내 없음)
- Phase 3 수집 데이터에 신형 SPA 패턴(외부 페이지에 직접 `.se-main-container`) 없음
- 코드에서는 분기 처리 유지 (미래 대비)

## Wave 1 구현 지침

| 항목 | 확정값 |
|------|--------|
| iframe src 처리 | **상대URL → 절대화 필수**: `"https://blog.naver.com" + iframe_src` |
| 타이밍 처리 | **domcontentloaded만으로 충분** (move_delay() 추가 불필요, 단 페이지 이동 후 안정화용 sleep은 유지) |
| 콘텐츠 추출 위치 | iframe src URL로 navigate 후 `page.content()` |
| 신형 분기 조건 | `iframe#mainFrame count == 0` → `.se-main-container`에서 직접 추출 |

## key-files

### created
- tests/crawlers/test_phase5_smoke.py
- tests/test_phase5_crawler.py

## Self-Check: PASSED

- [x] tests/crawlers/test_phase5_smoke.py 존재, 4 skipped
- [x] tests/test_phase5_crawler.py 존재, ImportError 시 모듈 스킵
- [x] Wave 0 DOM 확인 완료 — iframe src 형식(상대URL) 확정, 타이밍 확정
- [x] 05-01-SUMMARY.md 생성
