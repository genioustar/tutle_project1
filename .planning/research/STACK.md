# Stack Research — Playwright MCP Python Crawler

**Project:** product-miner (네이버 쇼핑/블로그 크롤러)
**Researched:** 2026-05-17
**Sources:** Context7 `/microsoft/playwright-mcp`, `/pydantic/pydantic`, `/wention/beautifulsoup4`

---

## Recommended Stack

| Component | Library | Version | Rationale |
|-----------|---------|---------|-----------|
| 브라우저 자동화 | Playwright MCP (`mcp__playwright__*`) | 최신 (이미 로컬 등록됨) | 요구사항 필수. 사람처럼 동작하는 브라우저 조작. accessibility snapshot 기반으로 anti-bot 우회 |
| 데이터 스키마 | pydantic | `>=2.0.0` (이미 pyproject.toml에 고정) | 요구사항 필수. `model_dump_json()`으로 JSON 직렬화, 필드 타입 강제 |
| HTML 파싱 | beautifulsoup4 | `>=4.12.0` | `browser_evaluate`로 가져온 innerHTML을 파싱. lxml보다 관대한 파서라 깨진 HTML에서도 동작. 한국어 UTF-8 자동 감지 |
| HTML 파서 백엔드 | lxml | `>=5.0.0` | BeautifulSoup4의 `html.parser`보다 5-10배 빠름. BS4와 함께 `BeautifulSoup(html, 'lxml')`으로 사용 |
| HTTP 클라이언트 | 없음 (불필요) | — | 이미지 URL 저장 방식 채택 시 별도 HTTP 다운로드 불필요. Playwright MCP가 렌더링된 페이지를 제공 |
| 파일 I/O | Python stdlib (`pathlib`, `json`) | Python 3.11+ | 외부 라이브러리 추가 없이 JSON/HTML/MD 파일 저장 |
| 설정 관리 | `config.py` (상수 파일) | — | 요구사항 지정. `SCROLL_COUNT = 10`, `REVIEW_SCROLL_COUNT = 100` |
| 테스트 | pytest + pytest-asyncio | `>=8.0.0`, `>=0.23.0` | 이미 pyproject.toml에 포함 |
| 빌드 | hatchling | 최신 | 이미 pyproject.toml에 지정 |

---

## Playwright MCP Tool Reference

### 핵심 패턴: 이 크롤러에서 사용하는 도구

Playwright MCP는 `mcp__playwright__<tool_name>` 형식으로 호출한다.  
**중요:** 도구 이름이 Claude MCP 환경에서는 `mcp__playwright__browser_navigate` 등이 아닌  
`.claude.json`에 등록된 서버 이름에 따라 달라질 수 있다. 아래는 표준 도구명 기준.

| 도구 | 주요 파라미터 | 이 프로젝트에서 용도 |
|------|-------------|-------------------|
| `browser_navigate` | `url: str` | 네이버 쇼핑/블로그 URL 이동 |
| `browser_snapshot` | `filename?: str`, `depth?: int` | 페이지 accessibility tree 캡처 → 요소 ref ID 획득 |
| `browser_click` | `element: str`, `target: str` | 블로그 탭 클릭, "상세정보 펼쳐보기" 버튼, "리뷰 전체보기" 버튼 |
| `browser_type` | `target: str`, `text: str`, `submit?: bool`, `slowly?: bool` | 검색창에 키워드 입력 (`submit: true`로 Enter) |
| `browser_mouse_wheel` | `deltaX: int`, `deltaY: int` | 무한스크롤 구현. `deltaY: 800` 정도씩 반복 |
| `browser_wait_for` | `time?: float`, `text?: str`, `textGone?: str` | 스크롤 후 로딩 대기. `time: 1.5` 등 랜덤 지연 |
| `browser_evaluate` | `function: str`, `filename?: str` | `() => document.documentElement.outerHTML` 로 HTML 소스 추출. `() => document.body.innerHTML` 로 본문 추출 |
| `browser_take_screenshot` | `fullPage?: bool`, `filename?: str` | 디버깅 목적 스크린샷 |
| `browser_mouse_move_xy` | `x: int`, `y: int` | 사람처럼 마우스 이동 (선택적, anti-bot 강화 시) |
| `browser_mouse_click_xy` | `x: int`, `y: int`, `delay?: int` | 좌표 기반 클릭 (ref 없는 요소 대상) |
| `browser_press_key` | `key: str` | `End` 키로 페이지 끝 이동 (스크롤 대안) |
| `browser_network_requests` | `filter?: str`, `static?: bool` | 네이버가 내부 API를 쓰는지 확인용 (SHOP1 스크롤 중 XHR 캡처) |

### 무한스크롤 구현 패턴

```
반복(SCROLL_COUNT번):
  1. browser_mouse_wheel(deltaX=0, deltaY=800)   # 스크롤 다운
  2. browser_wait_for(time=1.5~2.5)              # 랜덤 대기 (로딩 + human-like)
  3. browser_snapshot()                           # 새 요소 확인
  4. 새 상품 ref 수집
```

### HTML 소스 추출 패턴

```
browser_evaluate(function="() => document.documentElement.outerHTML")
```

결과를 Python에서 받아 BeautifulSoup으로 파싱.  
`filename` 파라미터 지정 시 서버 측 파일로 저장되므로, **filename 없이** 문자열로 반환받아 Python이 처리한다.

### 네이버 블로그 iframe 처리

네이버 블로그 본문은 `https://blog.naver.com/{id}/{postNo}` 접근 시  
`<iframe id="mainFrame" src="/PostView.naver?...">` 내부에 실제 콘텐츠가 있다.

**접근 방법:**
```
browser_evaluate(function="() => document.getElementById('mainFrame').src")
→ iframe src URL 추출
→ browser_navigate(url=iframe_src)  # iframe URL을 직접 탐색
→ browser_evaluate(function="() => document.documentElement.outerHTML")
→ HTML 파싱
```

Playwright MCP는 iframe 내부로 직접 context 전환하는 도구(`switchToFrame` 등)를 제공하지 않는다.  
iframe을 직접 navigate하는 방식이 가장 신뢰성 높다.

---

## HTML 저장 접근법

### 권장: URL 참조 방식 (이미지 src 그대로 유지)

```python
# browser_evaluate로 HTML 추출
html = mcp_evaluate("() => document.documentElement.outerHTML")
# charset meta 태그 확인/삽입
if '<meta charset' not in html.lower():
    html = html.replace('<head>', '<head>\n<meta charset="utf-8">', 1)
# pathlib으로 UTF-8 저장
Path(output_path).write_text(html, encoding='utf-8')
```

**이유:**
- 네이버 쇼핑 상세 이미지는 CDN URL(`shopping.pstatic.net`)로 제공됨. 로컬 저장 불필요
- base64 인코딩 시 HTML 파일 크기 10-50배 증가 (이미지 多)
- 네이버 CDN은 대부분 공개 접근 가능 (인증 불필요)

**폴백 조건 (MD 저장):**
- `browser_evaluate` 결과가 너무 커서 반환 실패
- HTML 내 `<iframe>` 중첩으로 본문 파싱 불가
- 한국어 깨짐 감지: 파싱 후 `len([c for c in text if '가' <= c <= '힣']) < threshold`

```python
# MD 폴백: BeautifulSoup으로 텍스트 + 이미지 URL 추출
soup = BeautifulSoup(html, 'lxml')
text = soup.get_text(separator='\n', strip=True)
img_urls = [img.get('src', '') for img in soup.find_all('img') if img.get('src')]
md_content = f"# {title}\n\n{text}\n\n## Images\n" + '\n'.join(f"![]({u})" for u in img_urls)
Path(output_path.with_suffix('.md')).write_text(md_content, encoding='utf-8')
```

### 한국어 인코딩 처리

- `browser_evaluate`는 JavaScript String(UTF-16 내부)을 반환 → MCP 프로토콜은 UTF-8 JSON
- Python `str.write_text(encoding='utf-8')`으로 저장 시 문제 없음
- BeautifulSoup4는 `from_encoding='utf-8'` 명시 또는 자동 감지 모두 지원
- 네이버 HTML은 `<meta charset="UTF-8">`이 있어 자동 감지 신뢰성 HIGH

---

## 파일 구성 패턴

```
product-miner/
├── config.py                              # SCROLL_COUNT, REVIEW_SCROLL_COUNT 상수
├── src/
│   ├── crawlers/
│   │   ├── _base.py                      # BaseCrawler (기존)
│   │   ├── naver_shopping_phase1.py      # 목록 크롤러
│   │   ├── naver_shopping_phase2.py      # 상세+리뷰 크롤러
│   │   ├── naver_blog_phase1.py          # 블로그 목록
│   │   └── naver_blog_phase2.py          # 블로그 본문
│   ├── models/
│   │   ├── shopping.py                   # ShoppingItem, ShoppingReview Pydantic 모델
│   │   └── blog.py                       # BlogPost Pydantic 모델
│   ├── storage/
│   │   ├── json_writer.py                # JSON 저장 (model_dump_json 활용)
│   │   └── html_writer.py                # HTML/MD 저장 + UTF-8 처리
│   └── utils/
│       └── human.py                      # scroll_with_delay(), random_wait() 헬퍼
└── output/
    ├── naver_shopping/
    │   ├── phase1_{keyword}_{date}.json
    │   └── phase2/
    │       ├── details/{uid}.html
    │       └── reviews/{uid}_reviews.json
    └── naver_blog/
        ├── phase1_{keyword}_{date}.json
        └── phase2/
            ├── {uid}.html
            └── index.json
```

---

## Confidence Levels

| 영역 | 신뢰도 | 근거 |
|------|--------|------|
| Playwright MCP 도구 목록 | HIGH | Context7 `/microsoft/playwright-mcp` 공식 문서 직접 확인 |
| `browser_evaluate`로 HTML 추출 | HIGH | README.md 및 llms.txt 모두 `() => document.documentElement.outerHTML` 지원 확인 |
| iframe 처리 (navigate 방식) | MEDIUM | Playwright MCP에 frame context 전환 도구 없음을 문서에서 확인. iframe URL 직접 navigate 방식은 합리적 대안이나 실제 네이버 블로그 동작은 구현 시 검증 필요 |
| BeautifulSoup4 + lxml | HIGH | 표준 조합. 한국어 UTF-8 처리 확인됨 |
| 네이버 이미지 CDN 공개 접근 | MEDIUM | 네이버 쇼핑/블로그 이미지 URL은 일반적으로 공개 CDN이나, 일부 상품 이미지는 리퍼러 체크 가능. 실제 실행 시 확인 필요 |
| 무한스크롤 `browser_mouse_wheel` | HIGH | 도구 파라미터 문서에서 확인 |
| Pydantic v2 직렬화 | HIGH | Context7 문서 직접 확인. `model_dump_json()`, `model_dump(mode='json')` |

---

## What NOT to Use

| 라이브러리/접근법 | 이유 |
|-----------------|------|
| `playwright` Python API 직접 호출 | 요구사항 위반. MCP 도구 호출이 아닌 직접 API는 CMN-04 위반 |
| `requests` + `httpx` | 네이버는 JavaScript 렌더링 필수 사이트. 정적 HTTP 요청으로는 상품 목록/블로그 본문 추출 불가 |
| `selenium` | Playwright MCP로 이미 역할 대체됨. 중복 의존성 |
| `scrapy` | 비동기 스케줄러가 필요없는 단순 순차 크롤링. 오버엔지니어링 |
| `aiohttp` 이미지 다운로드 | 이미지는 URL 참조 방식으로 저장하므로 불필요 |
| base64 이미지 인라인 임베딩 | HTML 파일 크기 폭증 (상세페이지 이미지 수십 장). 저장/열기 속도 저하 |
| `html.parser` (stdlib) | BeautifulSoup의 기본 파서. lxml 대비 느리고 깨진 HTML 처리가 불안정 |
| `chardet` 별도 설치 | BeautifulSoup4가 `UnicodeDammit`으로 인코딩을 자동 감지. 중복 |
| `dotenv` / `config.ini` | 환경변수/외부 설정 파일 불필요. `config.py` 상수 파일로 충분 (요구사항 CMN-01) |

---

## pyproject.toml 추가 의존성

현재 `pyproject.toml`에 없으므로 추가 필요:

```toml
dependencies = [
    "playwright>=1.49.0",   # 기존
    "pydantic>=2.0.0",      # 기존
    "beautifulsoup4>=4.12.0",  # 추가
    "lxml>=5.0.0",             # 추가
]
```

설치 명령:
```bash
pip install beautifulsoup4 lxml
```

---

*Source: Context7 /microsoft/playwright-mcp (HIGH reputation), /pydantic/pydantic (HIGH), /wention/beautifulsoup4 (HIGH)*
