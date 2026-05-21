---
phase: 05-네이버-블로그-2차
reviewed: 2026-05-21T00:00:00Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/crawlers/naver_blog_phase2.py
  - tests/crawlers/test_phase5_smoke.py
  - tests/test_phase5_crawler.py
findings:
  critical: 1
  warning: 3
  info: 1
  total: 5
status: issues_found
---

# Phase 05: Code Review Report

**Reviewed:** 2026-05-21T00:00:00Z
**Depth:** standard
**Files Reviewed:** 3
**Status:** issues_found

## Summary

`naver_blog_phase2.py`는 전체적으로 구조가 명확하고 이어하기(resume) 패턴이 잘 설계되어 있습니다.
단, `_record_processed`의 파일 쓰기 원자성 문제는 index.json 전체를 파괴할 수 있는 Critical 버그입니다.
그 외 미사용 import, `processed_uids` in-memory 미갱신, SPA 분기 주석-코드 불일치가 Warning 수준으로 발견되었습니다.

테스트 파일 `test_phase5_smoke.py`는 전부 `pytest.skip()`으로 구현이 비어 있고, `test_phase5_crawler.py`는 핵심 헬퍼 함수를 정상적으로 검증합니다.

---

## Critical Issues

### CR-01: _record_processed — index.json 파괴 가능성 (원자적 쓰기 미적용)

**File:** `src/crawlers/naver_blog_phase2.py:79`

**Issue:**
`open("w")` 호출 시점에 파일이 즉시 truncate(잘림)됩니다. 이후 `json.dump` 도중 예외(디스크 용량 부족, 인터럽트 등)가 발생하면 기존에 정상 저장되어 있던 index.json이 빈 파일 또는 부분 JSON으로 남습니다. 이어하기(resume) 기능 전체가 리셋되는 데이터 손실입니다.

```python
# 현재 코드 (위험)
with index_path.open("w", encoding="utf-8") as f:   # 이 순간 파일 truncate
    json.dump(records, f, ensure_ascii=False, indent=2)  # 실패 시 빈 파일 남음
```

**Fix:** 임시 파일에 먼저 쓰고 `replace()`로 원자적 교체합니다.

```python
import tempfile
import os

def _record_processed(
    uid: int,
    source_url: str,
    saved_path: str,
    fmt: str,
    index_path: Path,
) -> None:
    records: list[dict] = []
    if index_path.exists():
        with index_path.open(encoding="utf-8") as f:
            records = json.load(f)
    records.append(
        {
            "uid": uid,
            "source_url": source_url,
            "saved_path": saved_path,
            "format": fmt,
            "crawled_at": datetime.now(tz=timezone.utc).isoformat(),
        }
    )
    index_path.parent.mkdir(parents=True, exist_ok=True)
    # 임시 파일에 쓴 뒤 원자적으로 교체 (쓰기 실패 시 기존 파일 유지)
    tmp_path = index_path.with_suffix(".tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    tmp_path.replace(index_path)
```

---

## Warnings

### WR-01: click_delay — 미사용 import

**File:** `src/crawlers/naver_blog_phase2.py:19`

**Issue:**
`from src.utils.human import click_delay, move_delay`에서 `click_delay`는 파일 내 어디에도 호출되지 않습니다. CLAUDE.md 하네스 원칙 2("호출처 0회면 삭제")에 위배됩니다.

**Fix:**
```python
# 변경 전
from src.utils.human import click_delay, move_delay

# 변경 후
from src.utils.human import move_delay
```

---

### WR-02: processed_uids — 세션 내 in-memory 미갱신으로 중복 처리 가능

**File:** `src/crawlers/naver_blog_phase2.py:216`

**Issue:**
`processed_uids`는 크롤 시작 시 한 번만 로드됩니다. `_record_processed` 호출 후 `processed_uids.add(uid)`를 하지 않아서, Phase 1 JSON 파일에 동일한 `uid`가 두 번 이상 등장하면 같은 세션 안에서 중복 처리됩니다.

```python
# 현재 (중복 처리 가능)
_record_processed(uid, blog_url, saved_path, fmt, INDEX_PATH)
results.append({"uid": uid, "saved_path": saved_path})
# processed_uids는 갱신 안 됨
```

**Fix:**
```python
_record_processed(uid, blog_url, saved_path, fmt, INDEX_PATH)
processed_uids.add(uid)  # in-memory도 즉시 갱신
results.append({"uid": uid, "saved_path": saved_path})
```

---

### WR-03: _detect_and_navigate_blog — SPA 분기 주석과 실제 구현 불일치

**File:** `src/crawlers/naver_blog_phase2.py:145`

**Issue:**
145번 줄 주석은 `".se-main-container 직접 추출"`이라고 명시하지만, 실제 else 분기에는 `logger.info` 한 줄만 있고 추출 로직이 없습니다. 이 상태에서는 신형 SPA 블로그에서도 `_save_blog_html`이 `page.content()`(전체 페이지 HTML)를 저장합니다. 주석이 미구현 의도를 구현 완료인 것처럼 오인하게 만듭니다.

**Fix:**
의도에 따라 두 가지 중 하나를 선택합니다.

- **전체 HTML 저장이 의도인 경우** (추가 작업 없음):
```python
else:
    # 신형 블로그 — 전체 페이지 HTML 저장 (page.content() 사용)
    logger.info("신형 블로그 SPA 구조 감지 (uid=%d)", uid)
```

- **본문 컨테이너만 추출하는 경우**:
```python
else:
    logger.info("신형 블로그 SPA 구조 감지 (uid=%d)", uid)
    # .se-main-container 로드 대기
    await page.wait_for_selector(".se-main-container", timeout=10000)
```

---

## Info

### IN-01: asyncio.get_event_loop() — get_running_loop() 권장

**File:** `src/crawlers/naver_blog_phase2.py:104, 115, 188`

**Issue:**
`asyncio.get_event_loop()`는 Python 3.10+에서 실행 중인 루프가 없을 때 DeprecationWarning을 발생시킵니다. `crawl()`은 `asyncio.run()`으로 호출되므로 현재는 실질적 오류가 없으나, `asyncio.get_running_loop()`가 의미상 더 명확합니다.

**Fix:**
```python
# 변경 전 (3곳 동일)
loop = asyncio.get_event_loop()
await loop.run_in_executor(None, input, "...")

# 변경 후
loop = asyncio.get_running_loop()
await loop.run_in_executor(None, input, "...")
```

---

_Reviewed: 2026-05-21T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
