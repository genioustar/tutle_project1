---
phase: 01-공통-인프라
reviewed: 2026-05-18T00:00:00Z
depth: standard
files_reviewed: 21
files_reviewed_list:
  - ARCHITECTURE.md
  - history.md
  - pyproject.toml
  - src/config.py
  - src/crawlers/_base.py
  - src/crawlers/naver_shopping_phase1.py
  - src/models/__init__.py
  - src/models/blog.py
  - src/models/shopping.py
  - src/storage/__init__.py
  - src/storage/file_writer.py
  - src/utils/__init__.py
  - src/utils/content_validator.py
  - src/utils/human.py
  - tests/crawlers/__init__.py
  - tests/crawlers/test_phase1_smoke.py
  - tests/test_base_crawler.py
  - tests/test_config.py
  - tests/test_content_validator.py
  - tests/test_file_writer.py
  - tests/test_human.py
  - tests/test_models.py
findings:
  critical: 0
  warning: 5
  info: 4
  total: 9
status: issues_found
---

# Phase 01: Code Review Report

**Reviewed:** 2026-05-18T00:00:00Z
**Depth:** standard
**Files Reviewed:** 21
**Status:** issues_found

## Summary

Phase 1 공통 인프라 레이어 전체를 리뷰했다. 구조는 전반적으로 깔끔하고, 단일 책임 원칙을 잘 지키고 있다. Critical 수준의 보안 취약점이나 데이터 손실 위험은 없다. 그러나 아래 5개의 Warning 이슈가 발견되었다:

1. `crawl()` 내부에서 브라우저/컨텍스트를 명시적으로 닫지 않는 예외 경로 — `browser.close()`가 `try/finally`로 보호되지 않아 예외 발생 시 리소스 누수 가능.
2. `parse_korean_number` validator에서 빈 문자열 입력 시 `price=0` 으로 무음 처리 — 크롤링 결과의 데이터 품질 문제를 조용히 은폐.
3. `is_content_broken`에 `None` 입력 시 `TypeError` 발생 — 호출자가 방어 코드를 갖추지 않으면 크롤러 전체 크래시 가능.
4. smoke test의 `test_naver_shopping_page_loads`에서 `selector_count >= 0` 어설션이 항상 참 — 실질적 검증 기능을 하지 않음.
5. `human.py` 딜레이 하한/상한 값이 `config.py`의 `MIN_DELAY_SEC`, `MAX_DELAY_SEC` 상수와 연결되지 않고 하드코딩됨.

---

## Warnings

### WR-01: `crawl()` 예외 발생 시 브라우저 리소스 누수

**File:** `src/crawlers/naver_shopping_phase1.py:36-44`

**Issue:** `async with async_playwright() as p:` 블록 내부에서 `browser.close()`가 `goto()` 이후에만 호출된다. `page.goto()`에서 네트워크 오류나 `TimeoutError` 등 예외가 발생하면 `browser.close()`가 실행되지 않고 chromium 프로세스가 종료되지 않은 채 남는다. `async_playwright` 컨텍스트 매니저가 `Playwright` 객체만 정리하며 `browser` 객체를 자동으로 닫아주지 않는다.

**Fix:**
```python
async def crawl(self) -> list[dict[str, Any]]:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=self.headless)
        try:
            context = await self._create_context(browser)
            page = await context.new_page()
            await page.goto("https://shopping.naver.com/")
            logger.info("shopping.naver.com 접근 성공 (keyword=%s)", self.keyword)
        finally:
            await browser.close()
    return []
```

---

### WR-02: `parse_korean_number`에서 빈 문자열 입력 시 무음으로 0 반환

**File:** `src/models/shopping.py:29-30`

**Issue:** `digits = re.sub(r"[^\d]", "", value)` 후 `digits`가 빈 문자열이면 `int(digits) if digits else 0`으로 `0`을 반환한다. `price=""`(빈 문자열)나 `price="가격없음"` 같이 실질적으로 데이터 누락인 경우에 `price=0`으로 저장되어 이후 분석 단계에서 "실제 무료 상품"과 구별할 수 없다. CLAUDE.md 코드 품질 기준 "에러를 console.log로만 처리하고 넘어가지 말 것"과 동일한 맥락의 조용한 실패 패턴이다.

**Fix:** 0으로 폴백하는 대신 `ValidationError`를 발생시켜 Phase 2 크롤러에서 명시적으로 스킵 처리하도록 하거나, 최소한 경고 로그를 남긴다.
```python
@field_validator("price", "review_count", mode="before")
@classmethod
def parse_korean_number(cls, value: Any) -> Any:
    """'12,900원' → 12900, '1,234개' → 1234 변환."""
    if isinstance(value, str):
        digits = re.sub(r"[^\d]", "", value)
        if not digits:
            raise ValueError(f"숫자를 추출할 수 없습니다: {value!r}")
        return int(digits)
    return value
```
단, ARCHITECTURE.md 데이터 흐름에서 `ValidationError → 스킵 + 경고 로그`로 이미 처리 방침이 명시되어 있으므로, Phase 2 크롤러에서 `try/except ValidationError`로 스킵하는 패턴과 일관성 있게 설계해야 한다.

---

### WR-03: `is_content_broken`에 `None` 입력 시 `TypeError` 발생

**File:** `src/utils/content_validator.py:20`

**Issue:** 함수 시그니처가 `html: str`로 선언되어 있으나 런타임에 `None`이 전달되면 `len(html)`에서 `TypeError: object of type 'NoneType' has no len()`이 발생한다. Playwright `page.content()`는 페이지 로드 실패 시 `None`을 반환할 수 있고, Phase 2/4/5에서 이 함수를 방어 코드 없이 호출하면 크롤러 전체가 비정상 종료된다.

**Fix:**
```python
def is_content_broken(html: str | None) -> bool:
    """콘텐츠가 깨진 것으로 판단되면 True 반환."""
    if html is None:
        return True
    if len(html) < MIN_CONTENT_LENGTH:
        return True
    if REPLACEMENT_CHAR in html:
        return True
    if len(HANGUL_PATTERN.findall(html)) < MIN_HANGUL_COUNT:
        return True
    return False
```

---

### WR-04: smoke test의 `selector_count >= 0` 어설션이 항상 참

**File:** `tests/crawlers/test_phase1_smoke.py:79`

**Issue:** `assert selector_count >= 0, "locator count 조회 실패"` 는 `locator().count()`가 절대 음수를 반환하지 않으므로 항상 통과한다. 주석에도 "항상 통과"라고 명시되어 있다. 이 어설션은 실질적인 검증 기능을 하지 않으며, 테스트가 있다는 착각을 준다. 특히 "must_haves truth 5번" 성공 기준을 검증한다고 주석에 적혀 있어 혼란을 가중시킨다.

**Fix:** Phase 1에서는 해당 어설션을 삭제하거나, 의도를 명확히 드러내는 주석으로 대체한다. Phase 2에서 실제 selector가 존재한다면 `selector_count > 0`으로 강화한다.
```python
# Phase 1에서는 URL 검증만 수행. selector 존재 여부는 Phase 2에서 검증.
# (Phase 2 구현 후 아래 주석을 해제하고 > 0으로 변경할 것)
# assert selector_count > 0, "상품 카드 selector를 찾을 수 없음"
```

---

### WR-05: `human.py` 딜레이 범위 값이 `config.py` 상수와 연결되지 않음

**File:** `src/utils/human.py:9,14,19`

**Issue:** `click_delay()`, `scroll_delay()`, `move_delay()`의 범위 값(`0.3`, `0.8`, `2.0`, `5.0`)이 하드코딩되어 있다. `config.py`에는 `MIN_DELAY_SEC = 0.3`, `MAX_DELAY_SEC = 5.0`가 이미 정의되어 있으나 `human.py`에서 import하지 않는다. 나중에 딜레이 설정을 바꿀 때 두 파일을 모두 수정해야 하는 유지보수 문제가 발생한다. CLAUDE.md의 "매직 넘버는 반드시 상수로 추출" 규칙에도 어긋난다.

**Fix:** `config.py`에 중간 딜레이 상수를 추가하거나, 최소한 `MIN_DELAY_SEC`, `MAX_DELAY_SEC`를 import해서 경계값으로 사용한다. 또는 `human.py` 내부에 명명된 상수를 정의한다.
```python
# human.py
from src.config import MIN_DELAY_SEC, MAX_DELAY_SEC

# 클릭 딜레이 상한 (중간값)
CLICK_DELAY_MAX: float = 0.8
# 스크롤 딜레이 하/상한
SCROLL_DELAY_MIN: float = 0.8
SCROLL_DELAY_MAX: float = 2.0

def click_delay() -> float:
    return random.uniform(MIN_DELAY_SEC, CLICK_DELAY_MAX)
```

---

## Info

### IN-01: `pyproject.toml` description이 구현과 불일치

**File:** `pyproject.toml:7`

**Issue:** `description = "Playwright MCP 기반 사람처럼 동작하는 Python 크롤러"` — history.md에서 "Playwright MCP → 표준 playwright Python 라이브러리 사용"으로 SUPERSEDED 처리되었으나 `pyproject.toml`의 description은 아직 "MCP 기반"으로 남아 있다. 하네스 원칙 3(코드와 문서의 1:1 일치)에 위배된다.

**Fix:** `description = "Playwright Python 기반 사람처럼 동작하는 네이버 쇼핑·블로그 크롤러"` 로 수정.

---

### IN-02: `test_crawl_returns_empty_list_in_phase1`이 `crawl()`을 실제로 호출하지 않음

**File:** `tests/crawlers/test_phase1_smoke.py:85-94`

**Issue:** 테스트 이름은 "Phase 1 crawl()은 빈 리스트를 반환한다"이지만, 실제 `crawl()`은 호출하지 않고 `get_site_name()`과 `keyword` 속성 타입만 검증한다. `async with async_playwright() as p: pass` 블록도 아무 의미가 없다. 테스트 이름과 실제 검증 내용이 불일치한다.

**Fix:** 테스트 이름을 검증 내용에 맞게 변경한다.
```python
async def test_phase1_crawler_attributes():
    """Phase 1 크롤러의 get_site_name()과 keyword 속성 타입을 검증한다."""
    crawler = NaverShoppingPhase1Crawler(keyword="테스트", headless=False)
    assert crawler.get_site_name() == "naver_shopping"
    assert isinstance(crawler.keyword, str)
    assert crawler.keyword == "테스트"
```

---

### IN-03: `content_validator.py`의 `HANGUL_PATTERN.findall()` 대신 `search()` 사용으로 성능 개선 가능

**File:** `src/utils/content_validator.py:24`

**Issue:** `len(HANGUL_PATTERN.findall(html)) < MIN_HANGUL_COUNT`는 HTML 전체를 스캔하여 모든 한글 문자 목록을 메모리에 올린 뒤 길이를 확인한다. `MIN_HANGUL_COUNT`(10)개를 찾는 즉시 종료할 수 있다면 더 효율적이다. 단, Phase 1에서는 처리 HTML 크기가 크지 않으므로 버그는 아니다.

**Fix:** v1 스코프 외(성능)이므로 참고용으로만 기록한다. Phase 2 이후 대용량 HTML 처리 시 `re.findall` 대신 카운팅 방식으로 교체 검토.

---

### IN-04: `BlogPost` 모델에 `url` 필드 유효성 검사 없음

**File:** `src/models/blog.py:14`

**Issue:** `url: str` 필드에 URL 형식 검증이 없다. `url=""`이나 `url="not-a-url"` 등 유효하지 않은 값이 그대로 저장된다. `ShoppingItem.page_url`도 동일 문제를 가진다. Phase 2에서 크롤링한 URL을 모델에 넣을 때 빈 문자열이 들어오면 조용히 통과된다.

**Fix:** Pydantic v2의 `AnyHttpUrl` 또는 커스텀 validator로 URL 형식을 검증하거나, 최소한 빈 문자열을 ValidationError로 처리한다.
```python
from pydantic import AnyHttpUrl, BaseModel

class BlogPost(BaseModel):
    uid: int
    author: str
    is_ad: bool
    title: str
    url: AnyHttpUrl
```

---

_Reviewed: 2026-05-18T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
