# Architecture Research — 2-Phase Multi-Site Crawler

**Project:** product-miner
**Researched:** 2026-05-17
**Confidence:** HIGH (Playwright 공식 문서 + 기존 scaffold 코드 기반)

---

## Recommended Module Structure

### 원칙: Phase를 클래스가 아닌 독립 모듈로 분리

각 Phase를 별도 파일로 분리한다. 이유:
- Phase1과 Phase2는 입력/출력 타입이 다르다 (Phase1: 키워드 → JSON, Phase2: JSON → HTML/MD)
- 두 Phase가 공유하는 런타임 상태가 없다 (각자 독립 실행)
- 같은 파일에 묶으면 Phase2 단독 재실행이 불편해진다

```
src/
├── crawlers/
│   ├── __init__.py
│   ├── _base.py                         # BaseCrawler ABC (현재 scaffold)
│   ├── naver_shopping_phase1.py         # 쇼핑 목록 크롤러
│   ├── naver_shopping_phase2.py         # 쇼핑 상세+리뷰 크롤러
│   ├── naver_blog_phase1.py             # 블로그 목록 크롤러
│   └── naver_blog_phase2.py             # 블로그 본문 크롤러
├── models/
│   ├── __init__.py
│   ├── shopping.py                      # ShoppingItem, ShoppingReview Pydantic 모델
│   └── blog.py                          # BlogPost Pydantic 모델
├── storage/
│   ├── __init__.py
│   └── file_writer.py                   # JSON/HTML/MD 저장 함수
├── utils/
│   ├── __init__.py
│   └── content_validator.py             # HTML 깨짐 감지 유틸
└── config.py                            # 전역 상수 (SCROLL_COUNT 등)
```

### BaseCrawler에 넣을 것 vs 사이트 클래스에 넣을 것

**BaseCrawler에 유지해야 할 것:**
- `crawl() -> list[dict]` 추상 메서드 — Phase1 전용 (목록 수집)
- `get_site_name() -> str` 추상 메서드 — 출력 경로 결정에 사용
- `RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS` 상수

**BaseCrawler에 추가할 것 (Phase2 지원):**
- Phase1과 Phase2가 모두 사용하는 공통 인터페이스는 없음
- Phase2는 `BaseDetailCrawler`를 별도로 두거나, 독립 함수로 구현하는 것이 더 단순함
- 권장: Phase2는 `BaseCrawler`를 상속하지 않고 독립 클래스로 구현

**사이트 클래스에 넣어야 할 것:**
- Playwright MCP 도구 호출 (`mcp__playwright__*`) — 사이트마다 셀렉터가 다름
- 스크롤 횟수 로드 (`config.SCROLL_COUNT`)
- 사이트별 파싱 로직 (네이버 쇼핑 vs 블로그 DOM 구조 차이)

### 실행 진입점

각 Phase 파일은 `if __name__ == "__main__": asyncio.run(main())` 패턴으로 직접 실행 가능하게 한다. `main()`에서 `input()`으로 키워드/파일 경로를 받는다.

---

## Data Flow Design

### Phase1 → Phase2 데이터 흐름

```
[사용자 입력: 키워드]
        │
        ▼
Phase1 크롤러
  - Playwright MCP로 검색 결과 수집
  - uid는 1부터 시작하는 순번 (정수)
        │
        ▼
output/{site}/phase1_{키워드}_{날짜}.json
  [
    {"uid": 1, "name": "...", "page_url": "...", "price": 0, "review_count": 0},
    {"uid": 2, ...}
  ]
        │
        ▼ (사용자가 파일 경로 입력)
Phase2 크롤러
  - JSON 파일을 읽어 각 uid별로 page_url 순회
        │
        ▼
output/{site}/phase2/
  ├── details/{uid}.html   또는 {uid}.md
  ├── reviews/{uid}_reviews.json   (쇼핑 전용)
  └── index.json           (블로그 전용: uid → 저장경로 매핑)
```

### 파일 명명 규칙

```python
# Phase1 출력
phase1_{keyword}_{YYYYMMDD}.json

# Phase2 상세 (쇼핑)
output/naver_shopping/phase2/details/{uid}.html
output/naver_shopping/phase2/details/{uid}.md   # 폴백

# Phase2 리뷰 (쇼핑)
output/naver_shopping/phase2/reviews/{uid}_reviews.json

# Phase2 본문 (블로그)
output/naver_blog/phase2/{uid}.html
output/naver_blog/phase2/{uid}.md               # 폴백

# 블로그 처리 인덱스
output/naver_blog/phase2/index.json
# 형식: [{"uid": 1, "path": "output/naver_blog/phase2/1.html", "format": "html"}, ...]
```

### uid 설계 결정

uid는 Phase1 수집 순서 기반 정수(1, 2, 3...)를 사용한다. `enumerate(items, start=1)`로 생성. 이유:
- 파일 시스템에서 정렬이 자연스럽다
- Phase2에서 `for item in phase1_data: uid = item["uid"]`로 단순하게 참조 가능
- 문자열 UID(UUID 등)보다 파일명으로 쓰기 적합하다

---

## HTML/MD Fallback Strategy

### 깨짐 감지 기준

HTML 저장 후 다음 조건 중 하나라도 해당하면 MD 폴백으로 전환한다:

```python
# src/utils/content_validator.py

def is_html_broken(html: str) -> bool:
    """HTML이 깨진 상태인지 판단한다."""
    if len(html.strip()) < 200:          # 1. 내용이 너무 짧음 (렌더링 실패)
        return True

    # 2. 한국어 인코딩 깨짐 — 유니코드 대체 문자(U+FFFD) 존재
    if "�" in html:
        return True

    # 3. 한국어 텍스트가 전혀 없음 (가나/한자 제외 한글 기준)
    korean_chars = sum(1 for c in html if "가" <= c <= "힣")
    if korean_chars < 10:
        return True

    return False
```

### MD 폴백 내용 구성

```
# {title}

## 본문
{inner_text}  # page.inner_text() 또는 frame.inner_text()

## 이미지
- {img_src_1}
- {img_src_2}
```

Playwright `page.inner_text()`는 DOM을 텍스트로 추출하며 인코딩 문제에 강하다. 이미지는 `img[src]` 속성값만 목록으로 기록한다.

### 저장 흐름

```python
html = mcp__playwright__browser_get_content()
if is_html_broken(html):
    md = build_markdown_fallback(page)
    write_file(f"{uid}.md", md)
    result_format = "md"
else:
    write_file(f"{uid}.html", html)
    result_format = "html"
```

---

## Playwright MCP Session Pattern

### Playwright MCP의 세션 특성

Playwright MCP(`mcp__playwright__*`)는 MCP 서버 프로세스 수명 동안 단일 브라우저 인스턴스를 유지한다. 즉:
- `browser_navigate`, `browser_click` 등 모든 도구는 동일한 브라우저 컨텍스트를 공유한다
- 명시적으로 새 탭을 열지 않는 한 단일 페이지에서 순차 실행된다
- 브라우저 재시작은 MCP 서버 재시작과 동일하므로 크롤러 코드에서 직접 제어하지 않는다

### 권장 세션 패턴: 순차 탐색, 탭 재사용

```python
# Phase2 루프 패턴 (권장)
for item in phase1_items:
    # 새 탭을 열지 않고 동일 페이지에서 navigate
    mcp__playwright__browser_navigate(url=item["page_url"])
    mcp__playwright__browser_wait_for(...)
    # 상세 정보 수집
    ...
    # 다음 항목으로 넘어가기 전 짧은 지연 (anti-bot)
    await asyncio.sleep(random.uniform(1.5, 3.0))
```

**탭을 재사용해야 하는 이유:**
- 각 상품/블로그마다 새 브라우저 컨텍스트를 여는 것은 MCP 도구에서 지원하지 않음
- `browser_navigate`로 같은 탭에서 이동하면 세션 쿠키·헤더가 유지되어 더 자연스럽다
- 새 탭 열기(`browser_new_tab`)는 팝업/리뷰 등 오버레이 처리에만 사용한다

### 블로그 iframe 처리

네이버 블로그 본문은 `iframe#mainFrame` 내부에 렌더링된다. Playwright MCP에서는:

```python
# iframe 내부 접근 패턴
# 1. 페이지 로드 대기
mcp__playwright__browser_wait_for(selector="iframe#mainFrame")
# 2. frame 콘텐츠 접근 (MCP는 frame 자동 전환 지원 여부 확인 필요)
# LOW CONFIDENCE: MCP 도구의 iframe 자동 감지 여부는 구현 시 검증 필요
# 폴백: page.evaluate()로 iframe.contentDocument.body.innerHTML 추출
```

MEDIUM confidence: MCP `browser_get_content` 도구가 활성 frame을 자동으로 탐지한다면 추가 코드 불필요. 구현 시 실제 동작으로 확인할 것.

### anti-bot 고려사항

```python
# src/utils/content_validator.py 또는 별도 human_delay.py
import random, asyncio

async def human_delay(min_s: float = 1.0, max_s: float = 3.0) -> None:
    """사람처럼 보이는 랜덤 지연."""
    await asyncio.sleep(random.uniform(min_s, max_s))
```

무한스크롤 루프에서 매 스크롤마다 `human_delay(0.5, 1.5)`를 삽입한다.

---

## config.py Design

### 위치 및 구조

`src/config.py` (패키지 루트, `crawlers/` 와 동일 레벨):

```python
# src/config.py

# 네이버 쇼핑 Phase1 — 검색 결과 스크롤 횟수
SCROLL_COUNT: int = 10

# 네이버 쇼핑 Phase2 — 리뷰 스크롤 횟수
REVIEW_SCROLL_COUNT: int = 100

# Playwright MCP 공통 타임아웃 (밀리초)
DEFAULT_TIMEOUT_MS: int = 30_000

# Phase2 상세 저장 경로 루트
OUTPUT_DIR: str = "output"
```

### 크롤러에서 읽는 방법

```python
# src/crawlers/naver_shopping_phase1.py
from src.config import SCROLL_COUNT

# 사용
for _ in range(SCROLL_COUNT):
    mcp__playwright__browser_scroll(...)
```

`_base.py`의 `DEFAULT_TIMEOUT_MS`는 `config.py`와 중복된다. 구현 시 `_base.py`의 상수를 제거하고 `config.py`로 단일화할 것 (ARCHITECTURE.md 동기화 필요).

### config 확장 패턴

사이트별 고유 설정이 생기면 네스팅하지 않고 접두사로 구분한다:

```python
NAVER_SHOPPING_SCROLL_COUNT: int = 10
NAVER_SHOPPING_REVIEW_SCROLL_COUNT: int = 100
NAVER_BLOG_SCROLL_COUNT: int = 10
```

단순한 프로젝트이므로 환경변수나 YAML 기반 설정 파일은 불필요하다.

---

## Build Order (dependencies between components)

컴포넌트 간 의존 관계 기반 구현 순서:

```
1. src/config.py
   └── 의존성 없음. 모든 크롤러가 참조하므로 가장 먼저.

2. src/models/shopping.py, src/models/blog.py
   └── config.py만 참조. 데이터 계약을 먼저 정의해야 저장/크롤러 구현이 가능.

3. src/utils/content_validator.py
   └── 외부 의존성 없음. Phase2 저장 로직에서 필요.

4. src/storage/file_writer.py
   └── models, config 참조. 저장 로직을 공통화.

5. src/crawlers/naver_shopping_phase1.py
   └── config, models, storage 참조.

6. src/crawlers/naver_blog_phase1.py
   └── config, models, storage 참조.

7. src/crawlers/naver_shopping_phase2.py
   └── config, models, storage, content_validator 참조.
   Phase1 JSON 출력 형식이 확정된 후에 구현.

8. src/crawlers/naver_blog_phase2.py
   └── config, models, storage, content_validator 참조.
   Phase1 JSON 출력 형식이 확정된 후에 구현.
```

Phase1을 먼저 구현하고 검증한 뒤 Phase2를 구현하는 이유:
- Phase2 입력이 Phase1 출력 스키마(uid, page_url 필드명)에 의존한다
- Phase1 단독으로도 동작 가치가 있어 조기 검증 가능하다

---

## 최종 디렉토리 구조 (목표 상태)

```
product-miner/
├── src/
│   ├── config.py                            # 전역 상수
│   ├── crawlers/
│   │   ├── __init__.py
│   │   ├── _base.py                         # BaseCrawler (Phase1용 ABC)
│   │   ├── naver_shopping_phase1.py
│   │   ├── naver_shopping_phase2.py
│   │   ├── naver_blog_phase1.py
│   │   └── naver_blog_phase2.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── shopping.py                      # ShoppingItem, ShoppingReview
│   │   └── blog.py                          # BlogPost
│   ├── storage/
│   │   ├── __init__.py
│   │   └── file_writer.py                   # save_json, save_html, save_md
│   └── utils/
│       ├── __init__.py
│       └── content_validator.py             # is_html_broken, build_markdown_fallback
├── output/
│   ├── naver_shopping/
│   │   ├── phase1_{keyword}_{date}.json
│   │   └── phase2/
│   │       ├── details/
│   │       │   ├── 1.html
│   │       │   └── 2.md
│   │       └── reviews/
│   │           └── 1_reviews.json
│   └── naver_blog/
│       ├── phase1_{keyword}_{date}.json
│       └── phase2/
│           ├── 1.html
│           ├── index.json
│           └── ...
└── tests/
    └── crawlers/
```

## 검증이 필요한 항목 (구현 시 확인)

| 항목 | 불확실성 | 검증 방법 |
|------|---------|---------|
| MCP iframe 자동 감지 | MEDIUM: `browser_get_content`가 iframe 내부를 포함하는지 불명확 | 블로그 Phase2 첫 실행 시 실제 콘텐츠 확인 |
| anti-bot 탐지 임계치 | LOW: 네이버 봇 감지 기준 불명확 | 스크롤 간 지연 1-3초 적용 후 차단 여부 모니터링 |
| HTML 깨짐 기준 한글 10자 | MEDIUM: 이미지 전용 페이지에서 오탐 가능 | 실제 상품 상세 페이지 10개 샘플링 후 조정 |
