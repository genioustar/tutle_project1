---
plan: 05-02
phase: 05-네이버-블로그-2차
status: complete
completed: 2026-05-21
subsystem: crawlers
tags:
  - naver-blog
  - phase2
  - iframe
  - resume
dependency_graph:
  requires:
    - 05-01 (Wave 0 DOM 확인 — iframe src 상대URL 확정)
    - src/crawlers/_base.py (BaseCrawler)
    - src/utils/content_validator.py (is_content_broken)
    - src/storage/file_writer.py (write_html, write_md)
    - src/utils/human.py (click_delay, move_delay)
  provides:
    - src/crawlers/naver_blog_phase2.py (NaverBlogPhase2Crawler + 헬퍼 3종)
    - tests/test_phase5_crawler.py (6개 단위 테스트)
  affects:
    - output/naver_blog/phase2/ (런타임 생성)
tech_stack:
  added:
    - datetime.timezone (crawled_at UTC ISO 타임스탬프)
  patterns:
    - iframe 존재 여부 기반 구형/신형 블로그 분기 (_detect_and_navigate_blog)
    - 5개 필드 index.json 스키마 ({uid, source_url, saved_path, format, crawled_at})
    - page.content() 네이티브 API (Phase 4의 page.evaluate outerHTML 대비 개선)
key_files:
  created:
    - src/crawlers/naver_blog_phase2.py
    - tests/test_phase5_crawler.py (Wave 0 스텁 → 구현 완료)
  modified:
    - ARCHITECTURE.md (naver_blog_phase2 섹션 추가, 디렉토리 트리 갱신)
    - history.md (Phase 5 변경 이력 추가)
decisions:
  - "iframe src 절대화: 상대 URL(/PostView.naver?...) → https://blog.naver.com + src (Wave 0 확정값)"
  - "_record_processed 5인자 확장: source_url + format + crawled_at 추가 (Phase 4 3인자와 다름)"
  - "page.content() 사용: doctype 포함, Playwright 네이티브 API (Phase 4 outerHTML evaluate 대비 개선)"
  - "url 필드: Phase 3 JSON은 url 키 사용 (Phase 4 page_url과 다름 — 주석으로 명시)"
metrics:
  duration: "약 3분 30초"
  completed: "2026-05-21"
  tasks: 2
  files: 4
---

# Phase 5 Plan 02: NaverBlogPhase2Crawler 구현 + 단위 테스트 6개 활성화 Summary

## One-liner

iframe#mainFrame 상대URL 절대화 + 5개 필드 index.json으로 네이버 블로그 2차 크롤러 구현 및 단위 테스트 6개 PASS.

## What Was Built

### Task 1: src/crawlers/naver_blog_phase2.py

Wave 0 DOM 확인 결과(05-01-SUMMARY.md)를 반영해 NaverBlogPhase2Crawler를 구현했다.

**헬퍼 함수 3종:**

| 함수 | 시그니처 | 역할 |
|------|---------|------|
| `_load_phase1_items` | `(json_path: str | Path) -> list[dict]` | Phase 3 블로그 JSON 로드 |
| `_load_processed_uids` | `(index_path: Path) -> set[int]` | index.json에서 처리 완료 uid 복원 |
| `_record_processed` | `(uid, source_url, saved_path, fmt, index_path) -> None` | 5개 필드 스키마로 index.json append |

**클래스 메서드 4종:**

| 메서드 | 역할 |
|--------|------|
| `_wait_for_human_if_bot_detected` | URL/타이틀 기반 봇 탐지 감지 → input() 대기 |
| `_detect_and_navigate_blog` | iframe#mainFrame count로 구형/신형 분기, 상대URL 절대화 후 navigate |
| `_save_blog_html` | page.content() HTML 추출 + is_content_broken() 판정 + html/md 저장 |
| `crawl` | Phase 1 JSON 순회 + 이어하기 + 결과 기록 |

**Wave 0 결과 반영:**
- iframe src 형식: 상대URL(`/PostView.naver?...`) → `"https://blog.naver.com" + iframe_src` 절대화
- 타이밍: domcontentloaded만으로 충분 (navigate 후 안정화용 move_delay()는 유지)

### Task 2: tests/test_phase5_crawler.py

Wave 0에서 생성된 스텁(pytest.skip 6개)을 실제 테스트로 교체했다.

| 테스트 | 검증 내용 |
|--------|-----------|
| `test_load_phase1_items_returns_list` | Phase 3 JSON 로드 → list[dict], uid/url 키 존재 |
| `test_load_processed_uids_empty` | index.json 없을 때 빈 set 반환 |
| `test_load_processed_uids_existing` | 5개 필드 스키마 index.json에서 uid set 복원 |
| `test_record_processed_creates_file` | 신규 기록 시 index.json 생성, 5개 필드 검증 |
| `test_record_processed_appends` | 기존 레코드에 append, 손실 없음 |
| `test_resume_skips_processed` | processed_uids 복원 후 crawl 루프 skip 조건 검증 |

## Test Results

### Phase 5 단위 테스트

```
tests/test_phase5_crawler.py — 6 passed
```

### 전체 단위 테스트 (smoke 제외)

```
tests/ --ignore=tests/crawlers — 52 passed (기존 46개 + 신규 6개)
```

회귀 없음.

### 5개 필드 스키마 검증

```
스키마 OK: ['uid', 'source_url', 'saved_path', 'format', 'crawled_at']
```

## Deviations from Plan

None — 플랜대로 정확히 실행됨.

## Known Stubs

없음. 구현 완전. (smoke 테스트는 별도 파일 `tests/crawlers/test_phase5_smoke.py`에 스텁 존재 — 05-01에서 생성, 05-03에서 활성화 예정)

## Threat Flags

없음 — 플랜의 `<threat_model>` 내 mitigate 처리 대상 T-05-03이 `Path(json_path).open()` 패턴으로 정상 구현됨.

## Self-Check: PASSED

- [x] `src/crawlers/naver_blog_phase2.py` 존재
- [x] `tests/test_phase5_crawler.py` 존재
- [x] f943112 커밋 존재 (Task 1)
- [x] 2ef3724 커밋 존재 (Task 2)
- [x] 전체 단위 테스트 52개 PASS
