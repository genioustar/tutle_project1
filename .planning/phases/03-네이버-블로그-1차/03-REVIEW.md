---
phase: 03-네이버-블로그-1차
reviewed: 2026-05-19T00:00:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - src/crawlers/naver_blog_phase1.py
  - tests/crawlers/test_phase3_smoke.py
  - ARCHITECTURE.md
  - history.md
findings:
  critical: 0
  warning: 5
  info: 3
  total: 8
status: issues_found
---

# Phase 03: Code Review Report

**Reviewed:** 2026-05-19T00:00:00Z
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

---

## Summary

`src/crawlers/naver_blog_phase1.py`와 `tests/crawlers/test_phase3_smoke.py` 두 파일을 중심으로 검토했다. 크롤러의 핵심 구조(BaseCrawler 상속, 봇 탐지 우회, JSON 저장 흐름)는 Phase 2 쇼핑 크롤러 패턴과 일관성 있게 구현되어 있다.

주요 우려 사항은 다음과 같다:

1. **URL 패턴 오매칭**: `_BLOG_POST_URL_PATTERN`이 쿼리스트링이 붙은 URL을 매칭해 저장되는 URL에 불필요한 쿼리스트링이 포함될 수 있다.
2. **ARCHITECTURE.md 불일치**: 문서에 기술된 테스트 함수명이 실제 코드와 다르다 (`test_blog_crawler_site_name` 등 존재하지 않음).
3. **네트워크 테스트 4개가 crawl() 중복 호출**: 각 테스트가 독립적으로 `crawl()`을 호출해 실제 실행 시 네이버 봇 인증 프롬프트가 4회 발생한다.
4. **`get_site_name()` 테스트 누락**: `test_blog_crawler_site_name`이 ARCHITECTURE.md에 기술되어 있으나 실제 테스트 파일에 없다.
5. **`model_dump()` 두 번 호출**: `crawl()` 안에서 `posts`를 두 번 직렬화한다.

---

## Warnings

### WR-01: URL 패턴이 쿼리스트링을 포함한 URL을 매칭함

**File:** `src/crawlers/naver_blog_phase1.py:33-35`

**Issue:**
`_BLOG_POST_URL_PATTERN = re.compile(r"https://blog\.naver\.com/\w+/\d+")`에서 `match()`를 사용하면 패턴이 문자열의 시작부터 검사하지만 **끝을 강제하지 않는다**. 따라서 `https://blog.naver.com/user/123?from=search` 같은 쿼리스트링 포함 URL에서도 매칭이 성공하고, `url` 필드에 `match().group()` 대신 원본 href 전체가 저장된다(코드 라인 139: `url = href`). 결과적으로 BlogPost에 쿼리스트링이 붙은 URL이 저장된다.

```python
# 현재 동작
href = "https://blog.naver.com/user/123?from=search"
if _BLOG_POST_URL_PATTERN.match(href):  # True — 쿼리스트링 포함 href 전체 저장
    url = href  # "https://blog.naver.com/user/123?from=search"
```

**Fix:** 패턴에 `$` 앵커를 추가하거나, `match()` 대신 `fullmatch()`를 사용한다.

```python
# 방법 1: 패턴에 $ 앵커 추가
_BLOG_POST_URL_PATTERN: re.Pattern[str] = re.compile(
    r"https://blog\.naver\.com/\w+/\d+$"
)

# 방법 2: match 결과의 그룹만 사용 (더 명확)
m = _BLOG_POST_URL_PATTERN.match(href)
if m and len(text) >= _MIN_TITLE_LEN:
    title = text
    url = m.group()  # href 전체가 아닌 매칭된 부분만 사용
    break
```

---

### WR-02: ARCHITECTURE.md의 테스트 목록이 실제 코드와 불일치 (하네스 원칙 3 위반)

**File:** `ARCHITECTURE.md:200-210`

**Issue:**
ARCHITECTURE.md의 `tests/crawlers/test_phase3_smoke.py` 섹션에 기술된 테스트 함수명이 실제 코드와 다르다:

| ARCHITECTURE.md | 실제 코드 |
|----------------|-----------|
| `test_blog_crawler_site_name` | **없음** — 코드에 구현되지 않음 |
| `test_blog_search_and_tab` | `test_blog_search_and_tab_click` (이름 다름) |
| `test_blog_extract_posts` | `test_blog_posts_extracted` (이름 다름) |
| `test_blog_crawl_saves_json` | `test_json_output_saved` (이름 다름) |

또한 `test_is_ad_field_is_bool`은 실제 코드에 있으나 ARCHITECTURE.md에 기술되어 있지 않다.

CLAUDE.md 하네스 원칙 3: "ARCHITECTURE.md와 코드는 1:1 일치해야 한다."

**Fix:** ARCHITECTURE.md의 테스트 목록을 실제 함수명으로 교체한다.

```markdown
| 테스트 | 검증 내용 |
|--------|-----------|
| test_filename_sanitize_unit | `_sanitize_filename()` 금지문자 → 언더스코어 치환 검증 (로컬 실행 가능) |
| test_blog_search_and_tab_click | naver.com 검색 + 블로그 탭 이동 성공 확인 (`@pytest.mark.network`) |
| test_blog_posts_extracted | 게시글 1개 이상 수집, 5개 필드 모두 존재 확인 (`@pytest.mark.network`) |
| test_is_ad_field_is_bool | 모든 항목의 is_ad 필드가 bool 타입임 확인 (`@pytest.mark.network`) |
| test_json_output_saved | JSON 파일 저장 + 반환값 필드 검증 (`@pytest.mark.network`) |
```

---

### WR-03: get_site_name() 동작에 대한 테스트가 없음

**File:** `tests/crawlers/test_phase3_smoke.py`

**Issue:**
`get_site_name()` → `"naver_blog"` 반환 검증이 ARCHITECTURE.md 계획에는 있었으나 실제 테스트 파일에 구현되지 않았다. 이 메서드는 출력 파일명 경로 결정에 직접 관여하지 않지만 (`get_site_name()`이 `crawl()`에서 호출되지 않음), 추후 BaseCrawler 확장 시 회귀 방지를 위해 필요하다. 동시에 ARCHITECTURE.md에 `test_blog_crawler_site_name`이 기술되어 있어 의도적으로 구현하기로 한 기능이 누락된 상태다.

**Fix:** 네트워크 불필요한 단순 단위 테스트를 추가한다.

```python
def test_blog_crawler_site_name():
    """get_site_name() → 'naver_blog' 반환 검증."""
    crawler = NaverBlogPhase1Crawler(keyword=TEST_KEYWORD)
    assert crawler.get_site_name() == "naver_blog"
```

---

### WR-04: 네트워크 테스트 4개가 각각 crawl()을 독립 호출하여 봇 인증 프롬프트 4회 발생

**File:** `tests/crawlers/test_phase3_smoke.py:28-75`

**Issue:**
`@pytest.mark.network` 테스트 4개 (`test_blog_search_and_tab_click`, `test_blog_posts_extracted`, `test_is_ad_field_is_bool`, `test_json_output_saved`)가 모두 `NaverBlogPhase1Crawler(keyword=TEST_KEYWORD).crawl()`을 독립 호출한다. `crawl()` 내부에서 `_search()` → `run_in_executor(None, input, "인증 완료 후 Enter...")` 프롬프트가 실행되므로, 네트워크 테스트를 모두 실행하면 사용자가 봇 인증을 4회 완료해야 한다. Phase 2 `test_phase2_smoke.py`와 동일한 구조적 문제다.

**Fix (단기):** 테스트 독스트링에 이 동작을 명시한다.

```python
# 파일 상단 docstring에 추가
"""
주의: @pytest.mark.network 테스트는 각각 독립적으로 crawl()을 호출한다.
전체 실행 시 봇 인증 프롬프트가 4회 발생한다.
단일 테스트 실행: pytest tests/crawlers/test_phase3_smoke.py::test_json_output_saved -v -s
"""
```

**Fix (장기):** `@pytest.fixture(scope="module")`로 `crawl()` 결과를 한 번만 생성해 공유한다.

```python
@pytest.fixture(scope="module")
async def crawl_results():
    """모듈 내 모든 네트워크 테스트가 공유하는 crawl() 결과."""
    crawler = NaverBlogPhase1Crawler(keyword=TEST_KEYWORD)
    return await crawler.crawl()

@pytest.mark.network
async def test_blog_search_and_tab_click(crawl_results):
    assert len(crawl_results) > 0, "검색 결과 0개 — 크롤링 실패"
```

---

### WR-05: asyncio.get_event_loop() 대신 asyncio.get_running_loop() 권장

**File:** `src/crawlers/naver_blog_phase1.py:78-83`

**Issue:**
`_search()` 메서드에서 `asyncio.get_event_loop()`를 사용한다. 이 코드는 `async def` 함수 내부에서 호출되므로 실행 중인 이벤트 루프가 항상 존재한다. Python 3.10+에서 실행 중인 루프가 있을 때 `get_event_loop()`를 호출하면 현재는 동일한 루프를 반환하지만, `get_running_loop()`가 더 명시적이고 의도에 맞는 API다 (실행 중인 루프가 없으면 RuntimeError를 발생시켜 버그를 빠르게 노출).

같은 패턴이 `naver_shopping_phase1.py`에도 있으며, 두 파일의 일관성 문제이기도 하다.

**Fix:**
```python
# 변경 전
loop = asyncio.get_event_loop()
await loop.run_in_executor(None, input, "...")

# 변경 후
loop = asyncio.get_running_loop()
await loop.run_in_executor(None, input, "...")
```

---

## Info

### IN-01: crawl()에서 model_dump() 중복 호출

**File:** `src/crawlers/naver_blog_phase1.py:186-189`

**Issue:**
`posts` 리스트의 `model_dump()`가 두 번 호출된다 — `write_json`에 전달할 때 한 번, 반환값 생성 시 또 한 번. 데이터가 많아지면 불필요한 직렬화가 이중으로 발생한다.

```python
write_json([post.model_dump() for post in posts], output_path)  # 1회
return [post.model_dump() for post in posts]                    # 2회 (중복)
```

**Fix:**
```python
post_dicts = [post.model_dump() for post in posts]
write_json(post_dicts, output_path)
logger.info("저장 완료: %s (%d건)", output_path, len(posts))
return post_dicts
```

---

### IN-02: _sanitize_filename이 공백을 처리하지 않음

**File:** `src/crawlers/naver_blog_phase1.py:49-54`

**Issue:**
현재 `_sanitize_filename`은 Windows/Unix 금지 문자(`/ \\ : * ? " < > |`)만 처리하고 공백을 그대로 유지한다. `"맛집 추천"` 키워드는 `output/naver_blog/phase1_맛집 추천_20260519.json`으로 저장된다. Python `Path`는 공백을 허용하므로 파일 생성은 되지만, 쉘 명령어나 일부 다운스트림 처리에서 문제가 생길 수 있다.

**Fix (선택 사항):** 공백도 언더스코어로 치환하도록 패턴을 확장한다.

```python
def _sanitize_filename(text: str) -> str:
    """파일명에 사용할 수 없는 특수문자와 공백을 언더스코어로 교체."""
    return re.sub(r'[/\\:*?"<>|\s]', "_", text)
```

테스트도 함께 업데이트 필요:
```python
assert _sanitize_filename("맛집 서울") == "맛집_서울"
```

---

### IN-03: 테스트 파일 docstring의 CI 실행 제외 명령어가 부정확함

**File:** `tests/crawlers/test_phase3_smoke.py:3`

**Issue:**
docstring에 `python -m pytest tests/ --ignore=tests/crawlers`로 CI 제외 방법을 안내하고 있다. 그런데 `test_filename_sanitize_unit`은 `@pytest.mark.network` 없는 순수 단위 테스트이므로 `--ignore=tests/crawlers`로 제외하면 이 테스트도 같이 제외된다. 단위 테스트는 CI에서 실행 가능한데 함께 제외되는 것은 낭비다.

**Fix:** 마커 기반 제외로 안내를 변경한다.

```python
"""Phase 3 smoke test — 실제 브라우저 + 네트워크 필요.

CI 실행 시 네트워크 테스트 제외:
  python -m pytest tests/ -m "not network"
  (test_filename_sanitize_unit은 network 마커 없으므로 CI에서도 실행 가능)

로컬 전체 실행: python -m pytest tests/crawlers/test_phase3_smoke.py -v -s
"""
```

---

_Reviewed: 2026-05-19T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
