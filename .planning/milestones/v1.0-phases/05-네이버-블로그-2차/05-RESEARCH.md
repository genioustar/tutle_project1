# Phase 5: 네이버 블로그 2차 - Research

**Researched:** 2026-05-20
**Domain:** Playwright Python async — iframe 탐지, 본문 HTML 추출, 이어하기 기록
**Confidence:** HIGH

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| BLOG2-01 | 실행 시 1차 JSON 파일 경로를 프롬프트에서 입력받아 순회한다 | Phase 4 `_load_phase1_items` 패턴 그대로 재사용 |
| BLOG2-02 | 각 블로그 url 방문 후 `iframe#mainFrame` 존재 여부 확인 — 존재하면 iframe src URL로 navigate, 없으면 `.se-main-container`에서 직접 추출 | Playwright `locator.count()` + `locator.get_attribute("src")` + `page.goto()` 패턴 확인 |
| BLOG2-03 | 본문 전체를 `output/naver_blog/phase2/{uid}.html`로 저장한다 | `page.content()` 또는 `page.evaluate("document.documentElement.outerHTML")` 확인 |
| BLOG2-04 | HTML 깨짐 감지 기준 중 하나라도 해당하면 텍스트+이미지 URL을 `{uid}.md`로 폴백 저장한다 | `is_content_broken()` Phase 4와 동일하게 재사용 가능 |
| BLOG2-05 | 처리 결과(uid, 저장 파일 경로)를 `output/naver_blog/phase2/index.json`에 append 방식으로 기록한다 | `_record_processed` 패턴 재사용 — 스키마만 확장 필요 |
</phase_requirements>

---

## Summary

Phase 5는 Phase 4(네이버 쇼핑 2차) 구조를 90% 재사용하되, 블로그 고유의 iframe 분기 로직을 추가하는 작업이다. 핵심 차이는 두 가지다.

첫째, 네이버 블로그는 구형(iframe 기반)과 신형(SPA) 두 가지 구조가 공존한다. 구형 블로그(`blog.naver.com/{username}/{postId}` URL로 이동하면)는 페이지 내에 `iframe#mainFrame`이 존재하며, 실제 본문은 iframe 내부 src URL(`m.blog.naver.com/...` 또는 `blog.naver.com/PostView.naver?...`)에 위치한다. 신형 스마트에디터 블로그는 iframe 없이 `.se-main-container`에 본문이 직접 렌더링된다. BLOG2-02 요구사항은 이 두 경로를 명시적으로 분기 처리하도록 정의했다.

둘째, index.json 스키마가 Phase 4와 다르다. ROADMAP.md Success Criteria 4에서 `{uid, source_url, saved_path, format, crawled_at}` 5개 필드를 명시했다. `_record_processed` 함수를 이 스키마에 맞게 새로 설계해야 한다.

Phase 4에서 검증된 패턴(이어하기 로직, 봇 탐지 대기, `is_content_broken()` 재사용, `write_html`/`write_md` 재사용, BaseCrawler 상속)은 변경 없이 그대로 활용 가능하다.

**Primary recommendation:** Phase 4 `naver_shopping_phase2.py` 구조를 복사 후 iframe 분기 로직(`_detect_and_navigate_blog`) + 확장된 index.json 스키마(`_record_processed`)를 교체하는 방식으로 구현한다.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Phase 1 JSON 로드 | Python 프로세스 | — | 파일 I/O — 로컬 JSON 읽기 |
| 이어하기 (processed_uids 복원) | Python 프로세스 | — | index.json 로드 → set[int] 변환 |
| 봇 탐지 대기 | Python 프로세스 | Playwright 브라우저 | page.url / page.title() 검사 후 input() 대기 |
| iframe 존재 여부 탐지 | Playwright 브라우저 | — | DOM locator.count() — 페이지 컨텍스트 |
| iframe src URL 추출 | Playwright 브라우저 | — | locator.get_attribute("src") |
| iframe src URL로 navigate | Playwright 브라우저 | — | page.goto(iframe_src_url) |
| 신형 `.se-main-container` 추출 | Playwright 브라우저 | — | page.content() 전체 HTML |
| HTML 깨짐 감지 | Python 프로세스 | — | is_content_broken() 유틸 |
| MD 폴백 생성 | Playwright 브라우저 + Python 프로세스 | — | page.evaluate innerText + img src 추출 |
| index.json 기록 | Python 프로세스 | — | 파일 I/O — append 패턴 |

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| playwright (async_api) | >=1.49.0 | 브라우저 자동화, iframe 접근, DOM 추출 | 이미 프로젝트에 설치됨 [VERIFIED: pyproject.toml 확인] |
| pydantic | >=2.0.0 | 데이터 스키마 검증 (BlogPost 재사용) | 이미 프로젝트에 설치됨 [VERIFIED: src/models/blog.py] |

### Supporting (재사용)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| src.utils.content_validator | 내부 | is_content_broken() HTML 깨짐 감지 | HTML 저장 전 항상 호출 |
| src.storage.file_writer | 내부 | write_html / write_md / write_json | 모든 파일 저장 |
| src.utils.human | 내부 | click_delay / scroll_delay / move_delay | 모든 asyncio.sleep 딜레이 |
| src.crawlers._base | 내부 | BaseCrawler._create_context() | webdriver 패치, UA, locale 설정 |
| src.models.blog | 내부 | BlogPost Pydantic 모델 | Phase 1 JSON 로드 시 타입 힌트용 |

### 새로 추가 불필요

Phase 5는 Phase 4와 동일한 의존성 집합으로 구현 가능하다. 신규 패키지 설치 없음. [VERIFIED: 코드베이스 분석]

---

## Architecture Patterns

### System Architecture Diagram

```
[__main__ 진입점]
        |
        v
[input() → phase1_json_path 입력]
        |
        v
[_load_phase1_items(path)] → list[dict]  (각 dict: uid, author, is_ad, title, url)
        |
[_load_processed_uids(INDEX_PATH)] → set[int]
        |
        v
[async_playwright → browser → _create_context → page]
        |
[input() 봇 탐지 초기 인증 대기]
        |
        v
[for item in items]
        │
        ├─ uid in processed_uids? → skip
        │
        v
[page.goto(blog_url, wait_until="domcontentloaded")]
[_wait_for_human_if_bot_detected(page)]
        |
        v
[_detect_and_navigate_blog(page, uid)]
        │
        ├─ iframe#mainFrame count > 0?
        │       │
        │       v (구형 블로그)
        │   iframe_src = locator("iframe#mainFrame").get_attribute("src")
        │   page.goto(iframe_src, wait_until="domcontentloaded")
        │   asyncio.sleep(move_delay())
        │
        └─ count == 0 (신형 블로그)
                │
                v
            본문은 .se-main-container에 이미 로드됨
            (추가 navigate 불필요)
        |
        v
[_save_blog_html(page, uid)]
        │
        ├─ html = page.content()  ← 전체 페이지 HTML (구형/신형 모두)
        │
        ├─ is_content_broken(html)?
        │       │
        │       v YES — MD 폴백
        │   text = page.evaluate("document.body.innerText")
        │   imgs = page.evaluate("Array.from(document.images).map(i=>i.src)")
        │   write_md(md_content, PHASE2_DIR / f"{uid}.md")
        │   saved_path = f"{uid}.md", format = "md"
        │
        └─ NO — HTML 저장
            write_html(html, PHASE2_DIR / f"{uid}.html")
            saved_path = f"{uid}.html", format = "html"
        |
        v
[_record_processed(uid, source_url, saved_path, format, crawled_at, INDEX_PATH)]
 → index.json에 즉시 append
        |
        v
[browser.close()]
```

### Recommended Project Structure

```
src/crawlers/
├── _base.py                     # 변경 없음
├── naver_blog_phase1.py         # 변경 없음 (Phase 1 JSON 생성자)
└── naver_blog_phase2.py         # Phase 5 신규 (이 파일만 생성)

output/naver_blog/phase2/
├── {uid}.html                   # 본문 HTML
├── {uid}.md                     # 깨짐 감지 시 폴백 MD
└── index.json                   # 이어하기 + 결과 기록
```

### Pattern 1: iframe 존재 여부 탐지 + navigate

**What:** `locator.count()` > 0 체크 후 `get_attribute("src")` → `page.goto()`
**When to use:** BLOG2-02 — 구형 블로그 처리

```python
# Source: Playwright Python 공식 문서 (locator.count, get_attribute, page.goto)
MAIN_FRAME_SELECTOR: str = "iframe#mainFrame"
SE_CONTAINER_SELECTOR: str = ".se-main-container"

async def _detect_and_navigate_blog(self, page, uid: int) -> None:
    """구형(iframe) vs 신형(SPA) 블로그 분기 처리."""
    iframe_count = await page.locator(MAIN_FRAME_SELECTOR).count()
    if iframe_count > 0:
        # 구형 블로그 — iframe src URL로 navigate
        iframe_src = await page.locator(MAIN_FRAME_SELECTOR).get_attribute("src")
        if iframe_src:
            await page.goto(iframe_src, wait_until="domcontentloaded")
            await asyncio.sleep(move_delay())
            logger.info("구형 블로그 iframe navigate 완료 (uid=%d)", uid)
        else:
            logger.warning("iframe src 없음 (uid=%d) — 현재 페이지에서 추출", uid)
    else:
        # 신형 블로그 — .se-main-container 직접 추출 (추가 navigate 불필요)
        logger.info("신형 블로그 SPA 구조 감지 (uid=%d)", uid)
```

**주의:** `get_attribute("src")` 반환이 None일 수 있음 — None 가드 필수.

**iframe src URL 형식 (관찰 기반, ASSUMED):**
- 구형: `https://m.blog.naver.com/{username}/{postId}` 또는 `https://blog.naver.com/PostView.naver?blogId=...&logNo=...`
- URL이 상대경로일 경우: `https://blog.naver.com` 기준으로 절대경로 조합 필요

### Pattern 2: 본문 HTML 추출 — page.content() 사용

**What:** `page.content()` — doctype 포함 전체 HTML 반환 [VERIFIED: Playwright Python docs]
**When to use:** iframe navigate 이후, 또는 신형 SPA에서 직접 추출

```python
# Source: Playwright Python 공식 docs (page.content)
async def _save_blog_html(self, page, uid: int) -> tuple[str, str]:
    """HTML 추출 + 저장. 깨짐 감지 시 MD 폴백. (saved_path, format) 반환."""
    html: str = await page.content()  # page.content() = doctype 포함 전체 HTML
    if is_content_broken(html):
        text_content: str = await page.evaluate("() => document.body.innerText")
        img_urls: list[str] = await page.evaluate(
            "() => Array.from(document.images).map(img => img.src)"
        )
        md_content = f"# 블로그 본문 (uid={uid})\n\n"
        md_content += text_content + "\n\n## 이미지\n"
        md_content += "\n".join(f"- {url}" for url in img_urls)
        save_path = PHASE2_DIR / f"{uid}.md"
        write_md(md_content, save_path)
        logger.warning("HTML 깨짐 감지 — MD 폴백 저장 (uid=%d)", uid)
        return str(save_path), "md"
    else:
        save_path = PHASE2_DIR / f"{uid}.html"
        write_html(html, save_path)
        logger.info("블로그 HTML 저장 완료 (uid=%d)", uid)
        return str(save_path), "html"
```

**page.content() vs page.evaluate("document.documentElement.outerHTML") 비교:**

| 방법 | 차이점 | 권장 여부 |
|------|--------|-----------|
| `page.content()` | doctype 포함, Playwright 네이티브 API | 권장 [CITED: playwright.dev/python/docs] |
| `page.evaluate("document.documentElement.outerHTML")` | doctype 미포함, JS eval 경유 | Phase 4에서 사용 — 동작하지만 불필요한 JS 경유 |

**결론:** Phase 5에서는 `page.content()` 사용.

### Pattern 3: _record_processed — 확장된 index.json 스키마

**What:** ROADMAP.md Success Criteria 4의 `{uid, source_url, saved_path, format, crawled_at}` 스키마
**Phase 4 차이점:** `source_url`, `format`, `crawled_at` 3개 필드 추가

```python
# Source: ROADMAP.md Phase 5 Success Criteria 4 (verified)
from datetime import datetime, timezone

def _record_processed(
    uid: int,
    source_url: str,
    saved_path: str,
    fmt: str,  # "html" 또는 "md"
    index_path: Path,
) -> None:
    """처리 완료 uid를 index.json에 즉시 append."""
    records: list[dict] = []
    if index_path.exists():
        with index_path.open(encoding="utf-8") as f:
            records = json.load(f)
    records.append({
        "uid": uid,
        "source_url": source_url,
        "saved_path": saved_path,
        "format": fmt,
        "crawled_at": datetime.now(tz=timezone.utc).isoformat(),
    })
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with index_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
```

**이어하기 로직:** `_load_processed_uids()` 함수는 Phase 4와 동일 — `{r["uid"] for r in records}` 패턴 그대로 사용.

### Anti-Patterns to Avoid

- **frame_locator("#mainFrame").locator(...) 방식으로 요소 추출 시도**: iframe 내부에서 특정 요소만 추출하려 할 때 사용하는 패턴이지만, Phase 5는 본문 전체 HTML이 필요하므로 page.goto(iframe_src)로 navigate 후 page.content()가 더 적합하다. frame_locator는 요소 클릭 등 상호작용에 쓰고 전체 HTML 추출에는 쓰지 않는다.
- **page.frame("mainFrame") 방식**: Frame 객체를 직접 얻어 frame.content()를 호출하는 방식도 가능하나, page.goto(iframe_src)가 더 단순하고 page.content()와 일관성이 있다. [ASSUMED — frame.content() API가 존재하는지 Context7에서 명시적 확인 불가]
- **asyncio.sleep 매직 넘버 직접 사용**: 반드시 `click_delay()`, `scroll_delay()`, `move_delay()` 경유.
- **index.json uid만 저장**: Phase 4 스키마(`{uid, saved_path}`)를 그대로 쓰면 BLOG2-05 요구사항 미충족. 5개 필드 전부 저장 필요.
- **HTML 저장 성공 전 index.json 기록**: 저장 실패 시 이어하기 uid가 잘못 기록됨. 반드시 HTML/MD 저장 완료 후 `_record_processed` 호출.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTML 깨짐 감지 | 직접 len/regex 구현 | `is_content_broken()` (content_validator.py) | Phase 4에서 검증됨, 재사용 가능 [VERIFIED: 코드베이스] |
| 파일 저장 | 직접 open().write() | `write_html`, `write_md`, `write_json` (file_writer.py) | UTF-8 + mkdir 자동 처리, Phase 1~4에서 재사용 패턴 확립 [VERIFIED] |
| 딜레이 생성 | `random.uniform(0.3, 0.8)` 직접 코딩 | `click_delay()`, `scroll_delay()`, `move_delay()` | CMN-03 요구사항, 매직 넘버 금지 원칙 [VERIFIED: config.py + human.py] |
| webdriver 패치 / UA 설정 | BrowserContext 직접 생성 | `BaseCrawler._create_context()` | 봇 탐지 우회, 모든 신규 페이지 자동 적용 [VERIFIED: _base.py] |
| 봇 탐지 대기 | 새로운 로직 설계 | Phase 4 `_wait_for_human_if_bot_detected()` 패턴 복사 | URL/타이틀 기반 감지 + input() 대기 패턴 검증됨 [VERIFIED: naver_shopping_phase2.py] |

**Key insight:** Phase 4에서 이미 검증된 모든 공통 패턴을 그대로 가져온다. Phase 5 고유 로직은 iframe 분기 + index.json 스키마 확장 두 가지뿐이다.

---

## Common Pitfalls

### Pitfall 1: iframe src가 상대 URL인 경우

**What goes wrong:** `locator.get_attribute("src")`가 `"/PostView.naver?..."` 같은 상대 URL을 반환할 때 `page.goto()`에 그대로 전달하면 잘못된 URL로 이동.

**Why it happens:** 일부 구형 블로그 iframe은 상대 경로 src를 사용할 수 있음. [ASSUMED — 실제 DOM 확인 필요]

**How to avoid:** Wave 0 체크포인트에서 실제 블로그 URL을 방문해 iframe src 형식 확인. 절대 URL이면 그대로 사용, 상대 URL이면 `https://blog.naver.com` 기준으로 조합.

**Warning signs:** Wave 0에서 `iframe_src` 출력값이 `//` 또는 `/`로 시작하면 상대 URL.

### Pitfall 2: 구형/신형 판별 실패 — 로딩 타이밍

**What goes wrong:** `page.goto(blog_url, wait_until="domcontentloaded")` 후 바로 `iframe#mainFrame` count 체크하면, iframe이 동적으로 삽입되는 경우 count=0으로 잘못 판별.

**Why it happens:** `domcontentloaded` 시점에 iframe이 아직 DOM에 없을 수 있음.

**How to avoid:** `wait_until="domcontentloaded"` + `asyncio.sleep(move_delay())` 후 count 체크. 또는 `page.wait_for_selector("iframe#mainFrame", timeout=5000)` try/except 패턴. [ASSUMED — 실제 동작 Wave 0에서 검증 필요]

**Warning signs:** 신형/구형 분류가 일관되지 않게 뒤바뀌는 경우.

### Pitfall 3: iframe navigate 후 본문이 없는 경우

**What goes wrong:** iframe src URL로 navigate했는데 해당 URL이 로그인 요구 또는 오류 페이지인 경우, `is_content_broken(html) == True`가 되어 MD 폴백 생성 — MD도 내용 없음.

**Why it happens:** 비공개 블로그, 삭제된 포스트, 봇 탐지 리다이렉션.

**How to avoid:** `_wait_for_human_if_bot_detected()` 호출은 blog_url navigate 후뿐만 아니라 iframe_src navigate 후에도 호출. `is_content_broken()` 반환 True 시 경고 로그 출력.

**Warning signs:** MD 파일이 본문 없이 `# 블로그 본문 (uid=N)\n\n\n\n## 이미지\n` 형태인 경우.

### Pitfall 4: index.json 스키마를 Phase 4 패턴 그대로 복사

**What goes wrong:** `_record_processed(uid, saved_path, index_path)` 시그니처를 Phase 4에서 그대로 가져오면 `source_url`, `format`, `crawled_at` 누락 → BLOG2-05 요구사항 미충족.

**Why it happens:** Phase 4 코드 복사 시 스키마 확인 누락.

**How to avoid:** `_record_processed` 함수 시그니처를 `(uid, source_url, saved_path, fmt, index_path)` 5개 인자로 정의. Phase 4 스키마와 명시적으로 다름을 주석으로 기록.

**Warning signs:** `index.json` 레코드에 `source_url` 키가 없는 경우.

### Pitfall 5: STATE.md Pitfall 5 재확인

**STATE.md에 기록된 내용:** "Pitfall 5: 블로그 iframe 내부 접근 실패 → Phase 5에서 `frame_locator("#mainFrame")` 검증"

**Research 결론:** `frame_locator`를 통한 요소 상호작용 대신 `page.goto(iframe_src)` navigate 방식을 권장한다. navigate 방식은 전체 HTML을 `page.content()`로 단순하게 추출 가능하고, frame 컨텍스트 전환 오류 위험이 없다. Wave 0에서 두 방식 모두 테스트 후 동작하는 방식으로 확정할 것. [ASSUMED — navigate 방식이 frame_locator보다 단순하다는 추론, Wave 0 실증 필요]

---

## Code Examples

### 전체 크롤러 스켈레톤

```python
# Source: naver_shopping_phase2.py 패턴 기반 (VERIFIED: 코드베이스)
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright

from src.crawlers._base import BaseCrawler
from src.storage.file_writer import write_html, write_json, write_md
from src.utils.content_validator import is_content_broken
from src.utils.human import click_delay, move_delay, scroll_delay

logger = logging.getLogger(__name__)

MAIN_FRAME_SELECTOR: str = "iframe#mainFrame"
BOT_DETECTION_URL_KEYWORDS: tuple[str, ...] = ("nid.naver.com", "login.naver.com")
BOT_DETECTION_TITLE_KEYWORDS: tuple[str, ...] = ("보안", "captcha", "인증", "로그인")

PHASE2_DIR: Path = Path("output") / "naver_blog" / "phase2"
INDEX_PATH: Path = PHASE2_DIR / "index.json"


def _load_phase1_items(json_path: str | Path) -> list[dict]:
    with Path(json_path).open(encoding="utf-8") as f:
        return json.load(f)


def _load_processed_uids(index_path: Path) -> set[int]:
    if not index_path.exists():
        return set()
    with index_path.open(encoding="utf-8") as f:
        records: list[dict] = json.load(f)
    return {r["uid"] for r in records}


def _record_processed(
    uid: int,
    source_url: str,
    saved_path: str,
    fmt: str,
    index_path: Path,
) -> None:
    """처리 완료 uid를 index.json에 즉시 append.
    
    스키마: {uid, source_url, saved_path, format, crawled_at}
    Phase 4와 다름 — source_url, format, crawled_at 추가.
    """
    records: list[dict] = []
    if index_path.exists():
        with index_path.open(encoding="utf-8") as f:
            records = json.load(f)
    records.append({
        "uid": uid,
        "source_url": source_url,
        "saved_path": saved_path,
        "format": fmt,
        "crawled_at": datetime.now(tz=timezone.utc).isoformat(),
    })
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with index_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


class NaverBlogPhase2Crawler(BaseCrawler):
    def __init__(self, phase1_json_path: str | Path, headless: bool = False) -> None:
        super().__init__(headless=headless)
        self.phase1_json_path = Path(phase1_json_path)

    def get_site_name(self) -> str:
        return "naver_blog_phase2"

    async def _wait_for_human_if_bot_detected(self, page) -> None:
        # Phase 4와 동일 패턴
        ...

    async def _detect_and_navigate_blog(self, page, uid: int) -> None:
        # iframe#mainFrame count → 구형/신형 분기
        ...

    async def _save_blog_html(self, page, uid: int) -> tuple[str, str]:
        # page.content() + is_content_broken() + write_html/write_md
        # 반환: (saved_path, format)
        ...

    async def crawl(self) -> list[dict[str, Any]]:
        # Phase 4 crawl() 구조 동일
        ...
```

### index.json 결과 형식 (Wave 1 완료 후 예시)

```json
[
  {
    "uid": 1,
    "source_url": "https://blog.naver.com/username/12345",
    "saved_path": "output/naver_blog/phase2/1.html",
    "format": "html",
    "crawled_at": "2026-05-20T10:30:00+00:00"
  },
  {
    "uid": 2,
    "source_url": "https://blog.naver.com/username2/67890",
    "saved_path": "output/naver_blog/phase2/2.md",
    "format": "md",
    "crawled_at": "2026-05-20T10:32:15+00:00"
  }
]
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Phase 4 index.json `{uid, saved_path}` | Phase 5 `{uid, source_url, saved_path, format, crawled_at}` | Phase 5 신규 | source_url로 원본 추적 가능, format으로 html/md 구분 |
| `page.evaluate("document.documentElement.outerHTML")` | `page.content()` | Phase 5 | Playwright 네이티브 API 사용, doctype 포함 |

**Deprecated/outdated:**
- Phase 4 `_record_processed(uid, saved_path, index_path)` 3인자 시그니처: Phase 5에서 5인자로 확장 필요.

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | iframe src URL이 상대 URL일 수 있음 | Pitfall 1, Pattern 1 | Wave 0에서 실제 iframe src 형식 확인 필요 — 절대 URL이면 문제 없음 |
| A2 | `domcontentloaded` + `move_delay()` 후 iframe count 체크로 구형/신형 판별 가능 | Pitfall 2 | iframe이 동적 삽입되면 추가 wait_for_selector 필요 |
| A3 | `page.goto(iframe_src)` navigate 방식이 `frame_locator` + `frame.content()` 방식보다 단순하고 동등하게 작동함 | Pitfall 5, Anti-Patterns | Wave 0에서 두 방식 모두 실증 필요 |
| A4 | Phase 1 JSON의 `url` 필드가 `https://blog.naver.com/{username}/{postId}` 형식으로 저장되어 있음 | System Diagram | naver_blog_phase1.py 코드 확인 — `_BLOG_POST_URL_PATTERN` 패턴으로 추출된 URL [VERIFIED: naver_blog_phase1.py] |

---

## Open Questions (RESOLVED)

1. **Wave 0 체크포인트: 구형 블로그 iframe src URL 형식**
   - What we know: 구형 블로그는 `iframe#mainFrame`이 존재하고 src에 실제 본문 URL이 있음
   - What's unclear: src가 절대 URL인지 상대 URL인지, 어떤 도메인을 사용하는지
   - RESOLVED: 05-01-PLAN.md Task 3 Wave 0 체크포인트에서 실제 DOM 확인 후 확정.
     절대 URL이면 `page.goto(iframe_src)` 그대로 사용.
     상대 URL(`//` 또는 `/`로 시작)이면 `https://blog.naver.com` 기준으로 조합 후 사용.
     확정값은 05-01-SUMMARY.md에 기록해 Wave 1 구현자에게 전달.

2. **신형 블로그에서 `.se-main-container` 항상 존재하는지**
   - What we know: 스마트에디터 기반 신형 블로그는 `.se-main-container`를 사용함 [ASSUMED]
   - What's unclear: `iframe#mainFrame` 없고 `.se-main-container`도 없는 구조가 있는지
   - RESOLVED: `page.content()`는 DOM 구조에 무관하게 전체 HTML을 반환하므로
     `.se-main-container` 존재 여부와 무관하게 저장 가능.
     `is_content_broken()`이 내용 없는 페이지를 감지해 MD 폴백으로 처리하므로 안전.
     Wave 0에서 신형 블로그 방문 시 추가 확인.

---

## Environment Availability

Step 2.6: SKIPPED (Phase 4와 동일한 환경 의존성 — Playwright, Python 3.x 이미 설치됨. 신규 외부 의존성 없음.)

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.x |
| Config file | pyproject.toml |
| Quick run command | `.venv/bin/python -m pytest tests/test_phase5_crawler.py -x -q` |
| Full suite command | `.venv/bin/python -m pytest tests/ -x --ignore=tests/crawlers -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| BLOG2-01 | _load_phase1_items가 JSON 로드해 list[dict] 반환 | unit | `pytest tests/test_phase5_crawler.py::test_load_phase1_items -x` | ❌ Wave 0 |
| BLOG2-05 | _load_processed_uids가 index.json에서 uid set 복원 | unit | `pytest tests/test_phase5_crawler.py::test_load_processed_uids -x` | ❌ Wave 0 |
| BLOG2-05 | _record_processed가 5개 필드로 index.json append | unit | `pytest tests/test_phase5_crawler.py::test_record_processed -x` | ❌ Wave 0 |
| BLOG2-05 | 이어하기 — processed_uids에 있는 uid 스킵 | unit | `pytest tests/test_phase5_crawler.py::test_resume_skips_processed -x` | ❌ Wave 0 |
| BLOG2-04 | is_content_broken 재사용 — 깨짐/정상 판별 | unit | `pytest tests/test_content_validator.py -x` (이미 존재) | ✅ |
| BLOG2-02 | iframe navigate vs SPA 분기 | smoke | `pytest tests/crawlers/test_phase5_smoke.py -x` | ❌ Wave 0 |
| BLOG2-03 | 실제 블로그 HTML 저장 | smoke | `pytest tests/crawlers/test_phase5_smoke.py -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `.venv/bin/python -m pytest tests/test_phase5_crawler.py -x -q`
- **Per wave merge:** `.venv/bin/python -m pytest tests/ -x --ignore=tests/crawlers -q`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps

- [ ] `tests/test_phase5_crawler.py` — BLOG2-01, BLOG2-05 이어하기 로직 단위 테스트
- [ ] `tests/crawlers/test_phase5_smoke.py` — BLOG2-02, BLOG2-03 실제 브라우저 smoke 테스트

---

## Security Domain

> security_enforcement 설정 미확인 — 기본값으로 포함.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | 로그인 미사용 (Out of Scope) |
| V3 Session Management | no | 로그인 미사용 |
| V4 Access Control | no | 로컬 파일 접근만 |
| V5 Input Validation | yes | input() 경로를 Path()로 래핑 — 직접 eval 없음 |
| V6 Cryptography | no | 해당 없음 |

### Known Threat Patterns for Playwright 크롤러

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 봇 탐지 리다이렉션 (nid.naver.com) | — | URL/타이틀 감지 + input() 대기 (Phase 4 패턴 재사용) |
| 경로 traversal (input() 경로 입력) | Tampering | Path() 래핑 + open() 에러 처리 |
| 인코딩 오류 (UTF-8 외 콘텐츠) | — | is_content_broken()으로 감지 + MD 폴백 |

---

## Project Constraints (from CLAUDE.md)

| 지시 | 내용 |
|------|------|
| 언어 | 응답 한국어, 주석 한국어 |
| 매직 넘버 | 상수로 추출 (`config.py`) |
| 타입 | `any` 타입 사용 금지 |
| 딜레이 | `human.py` 경유 필수 |
| 파일 저장 | `encoding="utf-8"` 명시 |
| 구현 워크플로우 | Generator/Evaluator 에이전트 분리 필수 |
| ARCHITECTURE.md | 파일 추가·삭제 시 동일 커밋 갱신 |
| history.md | 변경 내용 요약 기록 |
| 잔재 코드 금지 | 호출처 0회 함수 즉시 삭제 |
| 문서-코드 정합성 | history.md 변경 기록 = 코드 실제 상태 일치 |

---

## Sources

### Primary (HIGH confidence)
- [VERIFIED: 코드베이스 직접 분석] — `naver_shopping_phase2.py`, `naver_blog_phase1.py`, `_base.py`, `content_validator.py`, `file_writer.py`, `config.py`, `human.py`
- [VERIFIED: Playwright Python docs (Context7 /microsoft/playwright.dev)] — `page.content()`, `page.frame_locator()`, `locator.get_attribute()`, `locator.count()`, `frame.goto()`, `page.evaluate()`
- [VERIFIED: ROADMAP.md Phase 5 Success Criteria 4] — index.json 스키마 `{uid, source_url, saved_path, format, crawled_at}`
- [VERIFIED: REQUIREMENTS.md BLOG2-01~05] — 요구사항 전체
- [VERIFIED: 04-01-SUMMARY.md, 04-02-SUMMARY.md] — Phase 4 구현 패턴 확인

### Secondary (MEDIUM confidence)
- [CITED: playwright.dev/python/docs] — iframe 처리 방법 (frame_locator vs page.goto 비교)
- [CITED: STATE.md Pitfall 5] — "블로그 iframe 내부 접근 실패 — Phase 5에서 frame_locator("#mainFrame") 검증" 기록

### Tertiary (LOW confidence)
- [ASSUMED] — 네이버 블로그 구형 iframe src URL 형식 (절대/상대 URL 여부)
- [ASSUMED] — `domcontentloaded` + `move_delay()` 후 iframe 탐지가 충분한지

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 신규 의존성 없음, 기존 코드베이스 직접 확인
- Architecture: HIGH — Phase 4 패턴 90% 재사용, iframe 분기 로직만 추가
- Pitfalls: MEDIUM — iframe src 형식, 로딩 타이밍은 Wave 0 실증 필요

**Research date:** 2026-05-20
**Valid until:** 2026-06-20 (네이버 DOM 변경 가능성으로 30일 유효)
