# Pitfalls Research — Naver Crawler

**Domain:** Playwright MCP 기반 네이버 쇼핑/블로그 크롤러
**Researched:** 2026-05-17
**Overall Confidence:** MEDIUM (Playwright 공식 문서 HIGH, 네이버 안티봇 MEDIUM, 인코딩/파일시스템 HIGH)

---

## 1. Anti-Bot & Detection Avoidance

### CRITICAL — Pitfall 1: `navigator.webdriver` 플래그 노출

**무엇이 잘못되는가:**
Playwright가 기본 실행하는 Chromium은 `navigator.webdriver === true`를 반환한다. 네이버는 이 값을 검사하는 JS 코드를 운영하고 있으며, 감지되면 CAPTCHA 페이지로 리디렉션하거나 빈 결과를 반환한다.

**경고 신호:**
- 검색 결과가 0개로 반환됨 (실제로는 상품이 있음)
- URL이 `nid.naver.com` 또는 `auth.naver.com`으로 리디렉션됨
- 페이지가 로딩 스피너에서 멈추고 진행되지 않음

**영향 단계:** Phase 1 (목록 수집), Phase 2 (상세 수집) 모두

**방지 전략:**
Playwright MCP는 `browser_run_code`를 통해 `page.add_init_script`를 실행할 수 있다. 컨텍스트 생성 즉시 다음 스크립트를 주입한다.

```python
# BaseCrawler 초기화 시 browser_context.add_init_script 로 주입
script = """
Object.defineProperty(navigator, 'webdriver', {
    get: () => undefined,
});
"""
```

Playwright MCP에서는 `browser_run_code` 도구로 페이지 내 JavaScript를 실행할 수 있으나, `add_init_script`는 페이지 로딩 전에 삽입되어야 하므로 `browser_navigate` 호출 전에 설정해야 한다는 점에 유의할 것. **Playwright MCP가 `add_init_script` 직접 지원 여부를 구현 단계에서 반드시 확인할 것.**

---

### CRITICAL — Pitfall 2: 요청 빈도(Rate Limiting) 차단

**무엇이 잘못되는가:**
네이버는 동일 IP에서 단시간 내 다수의 페이지 요청이 오면 속도 제한을 적용한다. Phase 2에서 상품 URL을 순차 방문 시 요청 간 지연이 없으면 수십 건 이후 403 또는 빈 응답이 반환된다.

**경고 신호:**
- Phase 2 초반 10~20개는 정상, 이후부터 HTML이 비어있거나 오류 페이지
- `page.content()`가 네이버 오류 페이지 HTML 반환
- HTTP 응답 코드 429 또는 403

**영향 단계:** Phase 2 (상세 페이지 순회), Phase 2 리뷰 스크롤

**방지 전략:**
- 각 `browser_navigate` 호출 사이에 `browser_wait_for` 또는 `time.sleep`으로 2~5초 랜덤 지연 삽입
- `config.py`에 `MIN_DELAY_SEC = 2`, `MAX_DELAY_SEC = 5` 상수 정의 (매직 넘버 금지 원칙 준수)
- Phase 2 처리 속도를 기본 3초 간격으로 설정하고, 연속 오류 감지 시 지수 백오프 적용

```python
import random
import asyncio

async def human_delay() -> None:
    delay = random.uniform(MIN_DELAY_SEC, MAX_DELAY_SEC)
    await asyncio.sleep(delay)
```

---

### MODERATE — Pitfall 3: User-Agent 패턴 탐지

**무엇이 잘못되는가:**
Playwright 기본 User-Agent에는 `HeadlessChrome` 문자열이 포함된다. 네이버 서버 측 필터링은 이 패턴을 탐지할 수 있다. 또한 `Accept-Language` 헤더가 영어(`en-US`)로 기본 설정되면 한국 사용자로 인식되지 않아 콘텐츠가 달라질 수 있다.

**경고 신호:**
- 한국어가 아닌 페이지 응답
- 쇼핑 검색 결과에 국내 상품이 표시되지 않음

**영향 단계:** Phase 1, Phase 2 모두

**방지 전략:**
BrowserContext 생성 시 명시적으로 설정:

```python
context = browser.new_context(
    user_agent=(
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    locale="ko-KR",
    timezone_id="Asia/Seoul",
    extra_http_headers={
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }
)
```

Playwright MCP를 사용하는 경우, `browser_run_code`를 통해 위 설정을 적용하거나, MCP 설정 파일에서 기본 컨텍스트 옵션을 지정할 것. **MCP에서 context 옵션 설정 방법은 구현 단계에서 반드시 검증할 것.**

---

### MODERATE — Pitfall 4: CAPTCHA / 스마트봇 체크

**무엇이 잘못되는가:**
네이버는 행동 패턴 분석 기반의 Smart CAPTCHA를 운영한다. 스크롤이 너무 일정하거나, 클릭 패턴이 기계적이거나, 요청 헤더가 불완전하면 CAPTCHA가 표시된다.

**경고 신호:**
- 페이지에 `보안 문자 입력` 또는 슬라이더 CAPTCHA UI 등장
- `document.title`이 "로봇이 아님을 인증" 계열 텍스트 포함
- `browser_snapshot` 결과에 captcha 관련 요소 등장

**영향 단계:** Phase 1 (무한스크롤), Phase 2 (리뷰 스크롤)

**방지 전략:**
- 스크롤 간격을 일정하게 고정하지 말고 `random.uniform(1.5, 3.0)` 초 지연
- 스크롤 양도 매번 동일하게 하지 말고 `random.randint(300, 800)` px 변동
- CAPTCHA 감지 시 크롤링을 즉시 중단하고 `CaptchaError`를 발생시켜 상위로 전파

---

## 2. Naver-Specific Technical Issues

### CRITICAL — Pitfall 5: 네이버 블로그 iframe 내부 접근 실패

**무엇이 잘못되는가:**
네이버 블로그(`blog.naver.com/PostView.naver`)의 본문 콘텐츠는 `<iframe id="mainFrame">` 내부에 렌더링된다. `page.inner_html("body")`를 호출하면 iframe 외부의 껍데기 HTML만 반환되고 실제 본문은 빠진다.

**경고 신호:**
- 저장된 HTML에 본문 텍스트가 없고 iframe 태그만 존재
- `{uid}.html` 파일 크기가 비정상적으로 작음 (1~3KB)
- 저장 파일을 열면 빈 페이지

**영향 단계:** Phase 2 (블로그 상세 수집 — BLOG2-02)

**방지 전략:**
Playwright의 `frame_locator`를 사용하여 iframe 내부에 접근해야 한다.

```python
# iframe 내부 콘텐츠 접근
frame = page.frame_locator("#mainFrame")
content = frame.locator("body").inner_html()
```

Playwright MCP에서는 `browser_snapshot`이 기본적으로 accessible iframe까지 포함할 수 있으나, `inner_html` 추출은 `browser_run_code`나 `browser_evaluate`를 통해 iframe 컨텍스트에서 실행해야 한다.

**중요:** 블로그 URL이 `m.blog.naver.com`(모바일)인지 `blog.naver.com`(PC)인지에 따라 iframe 구조가 다르다. Phase 1에서 수집한 URL이 어느 형식인지 확인하고, 동일한 경로로 접근할 것.

---

### CRITICAL — Pitfall 6: "상세정보 펼쳐보기" 버튼이 없거나 다른 셀렉터

**무엇이 잘못되는가:**
네이버 쇼핑 상품 상세 페이지(SHOP2-02)에서 "상세정보 펼쳐보기" 버튼은 모든 상품에 존재하지 않는다. 일부 판매자는 버튼 없이 전체 상세정보를 보여주고, 일부는 다른 텍스트(`더보기`, `전체보기`)를 사용하며, 일부는 JavaScript 지연 로딩으로 늦게 나타난다.

**경고 신호:**
- `wait_for_selector` 타임아웃 에러 빈번 발생
- 저장된 HTML이 상품마다 크기 편차가 매우 큼 (일부 상품은 상세 없음)

**영향 단계:** Phase 2 (쇼핑 상세 수집 — SHOP2-02)

**방지 전략:**
버튼 클릭을 Optional 처리하고, 없으면 현재 상태의 HTML을 저장한다.

```python
try:
    # 다양한 텍스트 변형을 모두 시도
    btn = page.locator("text=상세정보 펼쳐보기, text=더보기, text=전체보기").first
    btn.wait_for(state="visible", timeout=5_000)
    btn.click()
    page.wait_for_load_state("networkidle", timeout=10_000)
except PlaywrightTimeoutError:
    # 버튼 없음 — 정상 케이스로 처리
    logger.info(f"uid={uid}: 펼쳐보기 버튼 없음, 현재 상태로 저장")
```

---

### MODERATE — Pitfall 7: 무한스크롤 조기 종료 / 스크롤 감지 실패

**무엇이 잘못되는가:**
네이버 쇼핑 무한스크롤(SHOP1-02)에서 `window.scrollTo(0, document.body.scrollHeight)`를 반복 호출해도 새 상품이 로딩되지 않는 경우가 발생한다. 이는 두 가지 원인이 있다.

1. 로딩 완료를 기다리지 않고 다음 스크롤 실행 → 같은 위치를 반복 스크롤
2. 네이버 쇼핑이 최대 결과 수(보통 2,000개)에 도달하면 추가 로딩 중단

**경고 신호:**
- 스크롤 후 추가된 상품 수가 계속 0
- `document.body.scrollHeight` 값이 스크롤 후에도 변하지 않음

**영향 단계:** Phase 1 (쇼핑 목록 수집 — SHOP1-02)

**방지 전략:**
스크롤 전후 `scrollHeight`를 비교하여 변화가 없으면 조기 종료:

```python
async def scroll_and_wait(page, config: ScrollConfig) -> bool:
    """True = 새 콘텐츠 로딩됨, False = 더 이상 로딩 없음"""
    prev_height = await page.evaluate("document.body.scrollHeight")
    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    await page.wait_for_load_state("networkidle", timeout=8_000)
    await asyncio.sleep(random.uniform(1.5, 3.0))
    curr_height = await page.evaluate("document.body.scrollHeight")
    return curr_height > prev_height
```

---

### MODERATE — Pitfall 8: 광고 상품 vs 일반 상품 셀렉터 혼재

**무엇이 잘못되는가:**
네이버 쇼핑 검색 결과에는 광고 상품(`[data-ad="true"]` 또는 유사 속성)과 일반 상품이 섞여있다. 단순 CSS 클래스 셀렉터로 수집하면 광고 상품이 포함되고, 가격/리뷰 데이터 구조가 일반 상품과 다를 수 있다. 블로그의 경우 광고여부 필드(svg 태그 존재)를 수집해야 하므로(BLOG1-03) 이를 정확히 판별해야 한다.

**경고 신호:**
- 동일 상품이 여러 번 수집됨 (광고 + 일반 중복)
- 특정 상품의 가격 필드가 null

**영향 단계:** Phase 1 (쇼핑/블로그 목록 수집)

**방지 전략:**
- 광고 상품은 별도 플래그(`is_ad: bool`)를 두고 제외하지 말고 수집하되 명시
- 블로그 광고 판별: 부모 `div`에 `svg` 태그 존재 여부로 판단 (BLOG1-03 요구사항)
- 실제 셀렉터는 `browser_snapshot` 결과를 분석하여 구현 단계에서 확정

---

### MODERATE — Pitfall 9: 네이버 쇼핑 가격/리뷰수 동적 로딩

**무엇이 잘못되는가:**
일부 상품의 가격과 리뷰수는 초기 HTML에 포함되지 않고, 별도 API 호출로 비동기 로딩된다. `page.inner_html()`을 즉시 호출하면 빈 값 또는 로딩 스피너 텍스트가 캡처된다.

**경고 신호:**
- 리뷰수가 모두 0 또는 null
- 가격 필드에 "로딩 중" 또는 빈 문자열

**영향 단계:** Phase 1 (SHOP1-03 필드 수집), Phase 2 (리뷰 수집)

**방지 전략:**
`page.wait_for_load_state("networkidle")` 또는 특정 셀렉터가 나타날 때까지 대기:

```python
# 리뷰수 요소가 나타날 때까지 대기
page.wait_for_selector(".review-count:not(:empty)", timeout=10_000)
```

---

## 3. Data Quality Issues

### CRITICAL — Pitfall 10: 인코딩 — EUC-KR HTML 저장 시 깨짐

**무엇이 잘못되는가:**
네이버 일부 구형 페이지(특히 블로그 내부 프레임 일부)는 HTTP 헤더 또는 메타 태그에 `charset=euc-kr`을 선언한다. `page.content()`가 Python `str`로 반환하는 값은 이미 Unicode이므로 Python에서 직접 처리하면 문제없으나, `open(path, "w")`로 저장 시 `encoding` 인자를 생략하면 플랫폼 기본 인코딩(macOS/Linux: UTF-8, 일부 환경: ASCII)으로 써지고 이후 읽을 때 깨진다.

**경고 신호:**
- 저장된 HTML을 브라우저로 열면 한글이 `???` 또는 `ìëë`로 표시
- `UnicodeEncodeError` 예외 발생

**영향 단계:** Phase 2 (HTML/MD 파일 저장 — SHOP2-03, BLOG2-02)

**방지 전략:**
모든 파일 쓰기에 `encoding="utf-8"` 명시:

```python
# 올바른 저장 방식 — encoding 반드시 명시
with open(filepath, "w", encoding="utf-8") as f:
    f.write(html_content)
```

또한 저장할 HTML에 UTF-8 메타 태그를 삽입하면 브라우저에서 올바르게 렌더링됨:

```python
UTF8_META = '<meta charset="utf-8">'

def ensure_utf8_meta(html: str) -> str:
    if "charset" not in html.lower():
        return html.replace("<head>", f"<head>{UTF8_META}", 1)
    return html
```

---

### MODERATE — Pitfall 11: HTML 엔티티 이중 인코딩

**무엇이 잘못되는가:**
`page.inner_html()`이 반환하는 텍스트에서 한국어 텍스트가 `&lt;`, `&amp;`, `&#xAC00;` 같은 HTML 엔티티로 이중 인코딩된 상태일 수 있다. 특히 리뷰 텍스트에서 특수문자나 이모지 포함 시 빈번하다.

**경고 신호:**
- JSON에 저장된 리뷰 텍스트에 `&lt;` 같은 엔티티가 그대로 포함
- 리뷰 내 이모지가 `&#x1F600;` 형태로 저장

**영향 단계:** Phase 2 (리뷰 저장 — SHOP2-05)

**방지 전략:**
`html.unescape()`로 정규화 후 저장:

```python
import html as html_lib

def clean_review_text(raw: str) -> str:
    return html_lib.unescape(raw).strip()
```

---

### MODERATE — Pitfall 12: 이미지 URL 만료 / 인증 필요 URL

**무엇이 잘못되는가:**
네이버 상품 이미지 URL 일부는 서명된 CDN URL로 일정 시간 후 만료된다. 또한 일부 이미지는 `Referer: https://shopping.naver.com` 헤더 없이 직접 요청하면 403을 반환한다. HTML 내부에 이미지 src가 저장되어도 나중에 렌더링되지 않을 수 있다.

**경고 신호:**
- 저장된 HTML을 열었을 때 이미지 자리에 깨진 아이콘 표시
- URL에 `?type=...&timestamp=...` 같은 시간 기반 파라미터 포함

**영향 단계:** Phase 2 (상세 HTML 저장 — SHOP2-03, BLOG2-02)

**방지 전략:**
HTML 저장 방식에서는 이미지를 다운로드하지 않고 URL만 보존하는 것이 기본 전략이다. MD 폴백 시에도 이미지 URL을 `![img](url)` 형태로 기록하되, 만료 가능성을 `index.json`의 메타데이터에 `crawled_at` 타임스탬프로 기록한다. 이미지 다운로드는 Out of Scope이므로 구현하지 않는다.

---

### MODERATE — Pitfall 13: 리뷰 무한스크롤 중복 수집

**무엇이 잘못되는가:**
SHOP2-04에서 "리뷰 전체보기" 클릭 후 스크롤 100회를 수행할 때, 이미 수집한 리뷰가 스크롤 후 DOM에 재등장하는 경우가 있다. 단순히 스크롤마다 현재 DOM에서 리뷰 전체를 추출하면 동일 리뷰가 중복 포함된다.

**경고 신호:**
- 리뷰 JSON에 동일한 리뷰어 이름 + 날짜의 항목이 여러 번 등장
- 리뷰 총 수가 페이지에 표시된 수보다 훨씬 많음

**영향 단계:** Phase 2 (리뷰 수집 — SHOP2-04, SHOP2-05)

**방지 전략:**
리뷰 식별자(리뷰어 + 날짜 + 텍스트 해시)로 중복 제거:

```python
seen_review_ids: set[str] = set()

def is_duplicate(review: dict) -> bool:
    review_id = f"{review['author']}_{review['date']}_{review['text'][:20]}"
    if review_id in seen_review_ids:
        return True
    seen_review_ids.add(review_id)
    return False
```

---

## 4. File System & Output Issues

### MODERATE — Pitfall 14: uid 순번 충돌 — 재실행 시 덮어쓰기

**무엇이 잘못되는가:**
uid를 단순 순번(1, 2, 3...)으로 사용할 때(합의된 방안 A), 동일 키워드로 크롤링을 다시 실행하면 uid가 1번부터 다시 시작하여 이전 결과를 덮어쓴다. `output/naver_shopping/phase2/details/1.html`이 다른 상품의 결과로 교체된다.

**경고 신호:**
- Phase 1 JSON과 Phase 2 파일 간 uid가 불일치
- 이전 크롤링의 파일이 사라진 것 발견

**영향 단계:** Phase 2 (파일 저장 — SHOP2-03, SHOP2-05, BLOG2-02)

**방지 전략:**
Phase 2는 반드시 Phase 1 JSON을 읽어서 해당 JSON의 uid를 그대로 사용한다. Phase 1 JSON 파일명에 날짜가 포함되어 있으므로(`phase1_{키워드}_{날짜}.json`) 실행마다 독립적이다. Phase 2 출력 디렉토리를 Phase 1 JSON 파일명과 연동시키는 것을 검토:

```
output/naver_shopping/
    phase1_에어팟_20260517.json
    phase2_에어팟_20260517/
        details/1.html
        reviews/1_reviews.json
```

---

### MODERATE — Pitfall 15: 대용량 HTML 파일로 디스크 초과

**무엇이 잘못되는가:**
네이버 쇼핑 상세 페이지는 inline CSS, Base64 인코딩된 이미지, 추적 스크립트 등이 포함되어 단일 HTML이 5~20MB에 달하는 경우가 있다. 100개 상품 Phase 2 실행 시 최대 2GB가 될 수 있다.

**경고 신호:**
- `du -sh output/` 결과가 수 GB로 급증
- 저장된 HTML을 브라우저로 열면 탭이 느려짐

**영향 단계:** Phase 2 (상세 HTML 저장)

**방지 전략:**
- `page.content()` 대신 `page.inner_html("main")` 또는 상세정보 영역 셀렉터를 지정하여 필요한 부분만 추출
- Base64 임베드 이미지는 URL 참조로 교체하는 정규화 미적용 (복잡도 과다) → 대신 저장 전 파일 크기 경고 로그 출력

```python
MAX_HTML_SIZE_BYTES = 5 * 1024 * 1024  # 5MB

if len(html_content.encode("utf-8")) > MAX_HTML_SIZE_BYTES:
    logger.warning(f"uid={uid}: HTML 크기 {len(html_content)//1024}KB 초과")
```

---

### MODERATE — Pitfall 16: Phase 2 중간 실패 시 부분 결과 손실

**무엇이 잘못되는가:**
Phase 2는 수백 개 URL을 순차 처리한다. 50번째 항목에서 네트워크 오류나 예외로 프로그램이 종료되면, 1~49번은 이미 저장되었으나 50번 이후는 수집되지 않았다. 재실행 시 처음부터 다시 시작하면 1~49번을 중복으로 재처리한다.

**경고 신호:**
- Phase 2 실행이 중간에 종료됨
- `index.json`이 불완전하게 작성됨

**영향 단계:** Phase 2 (쇼핑/블로그 상세 수집)

**방지 전략:**
처리 완료된 uid를 즉시 `index.json`에 기록하고, 재실행 시 이를 읽어 건너뛴다:

```python
def load_processed_uids(index_path: Path) -> set[int]:
    if not index_path.exists():
        return set()
    data = json.loads(index_path.read_text(encoding="utf-8"))
    return {item["uid"] for item in data}

async def process_phase2(items: list[dict], index_path: Path) -> None:
    processed = load_processed_uids(index_path)
    for item in items:
        if item["uid"] in processed:
            logger.info(f"uid={item['uid']}: 이미 처리됨, 건너뜀")
            continue
        # ... 처리 ...
        append_to_index(index_path, result)  # 즉시 기록
```

---

### MINOR — Pitfall 17: 파일명의 특수문자 (키워드에 `/`, `\`, `:` 포함)

**무엇이 잘못되는가:**
Phase 1 파일명 `phase1_{키워드}_{날짜}.json`에서 키워드가 `USB-C 허브 3.0`처럼 특수문자를 포함하면 파일 시스템 오류가 발생한다.

**영향 단계:** Phase 1 (파일 저장)

**방지 전략:**
파일명 생성 시 sanitize 적용:

```python
import re

def sanitize_filename(keyword: str) -> str:
    # 파일시스템 비허용 문자 → 언더스코어
    return re.sub(r'[\\/:*?"<>|]', "_", keyword).strip()
```

---

## 5. Phase Coordination Issues

### CRITICAL — Pitfall 18: Phase 2가 Phase 1의 stale 데이터를 읽음

**무엇이 잘못되는가:**
Phase 1 JSON에는 `page_url`이 저장되지만, 네이버 쇼핑 상품 URL은 세션 기반 파라미터를 포함하는 경우가 있다. 수집 시점으로부터 시간이 지나면 URL이 만료되거나 상품이 품절/삭제되어 Phase 2에서 오류 페이지를 저장하게 된다.

**경고 신호:**
- Phase 2 저장 HTML에 "상품을 찾을 수 없습니다" 페이지 내용
- Phase 1과 Phase 2 실행 시간 차이가 24시간 이상

**영향 단계:** Phase 2 (URL 순회 — SHOP2-01, BLOG2-01)

**방지 전략:**
- Phase 1 JSON에 `crawled_at` 타임스탬프를 반드시 기록
- Phase 2 시작 시 `crawled_at`과 현재 시각의 차이가 설정값(기본 24시간)을 초과하면 경고 출력
- 오류 페이지 감지 로직으로 "상품 없음" / "페이지 없음" 키워드 포함 여부 검사

```python
STALE_DATA_HOURS = 24  # config.py 상수

def check_stale_data(phase1_path: Path) -> None:
    data = json.loads(phase1_path.read_text(encoding="utf-8"))
    crawled_at = datetime.fromisoformat(data["meta"]["crawled_at"])
    age_hours = (datetime.now() - crawled_at).total_seconds() / 3600
    if age_hours > STALE_DATA_HOURS:
        logger.warning(f"Phase 1 데이터가 {age_hours:.1f}시간 경과됨")
```

---

### MODERATE — Pitfall 19: Phase 1 JSON에서 URL 누락

**무엇이 잘못되는가:**
무한스크롤 중 일부 상품 카드가 렌더링되지 않은 상태에서 셀렉터로 URL을 추출하면 `href` 속성이 없는 항목이 발생한다. 이때 None이 JSON에 저장되면 Phase 2에서 `browser_navigate(None)` 호출로 예외가 발생한다.

**경고 신호:**
- Phase 1 JSON의 `page_url` 필드 중 `null` 값 존재
- Phase 2 시작 직후 첫 번째 항목에서 예외 발생

**영향 단계:** Phase 1 → Phase 2 인터페이스

**방지 전략:**
Pydantic 모델로 Phase 1 데이터를 검증하고 URL 없는 항목을 저장 전에 필터링:

```python
from pydantic import BaseModel, HttpUrl

class ShoppingItem(BaseModel):
    uid: int
    name: str
    page_url: HttpUrl  # None 허용 안 함, 파싱 실패 시 ValidationError
    review_count: int | None = None
    price: int | None = None
    crawled_at: str
```

Phase 1 저장 시 `ValidationError` 발생 항목은 로그에 경고 기록 후 제외.

---

### MINOR — Pitfall 20: Phase 1/2 출력 디렉토리 미생성

**무엇이 잘못되는가:**
`output/naver_shopping/phase2/details/` 디렉토리가 존재하지 않을 때 `open(path, "w")`를 호출하면 `FileNotFoundError`가 발생한다.

**영향 단계:** Phase 2 (첫 실행 시)

**방지 전략:**
파일 저장 전 `Path.mkdir(parents=True, exist_ok=True)` 호출:

```python
filepath.parent.mkdir(parents=True, exist_ok=True)
```

---

## 6. Prevention Checklist

### Phase 1 구현 시 반드시 확인

- [ ] `navigator.webdriver` 패치 스크립트가 navigate 이전에 주입되는가
- [ ] User-Agent에 `HeadlessChrome` 문자열이 없는가
- [ ] `Accept-Language: ko-KR` 헤더 설정 여부
- [ ] 스크롤 후 `networkidle` 또는 충분한 지연 대기 적용 여부
- [ ] `scrollHeight` 비교로 조기 종료 조건 구현 여부
- [ ] 광고 상품 구분 플래그 포함 여부 (블로그: svg 태그 존재 여부)
- [ ] 가격/리뷰수 비동기 로딩 완료 대기 여부
- [ ] `crawled_at` 타임스탬프 포함 여부
- [ ] 파일명 sanitize 적용 여부
- [ ] Pydantic 모델로 URL 필드 검증 여부

### Phase 2 구현 시 반드시 확인

- [ ] 블로그 iframe 내부 접근에 `frame_locator("#mainFrame")` 사용 여부
- [ ] "상세정보 펼쳐보기" 버튼 부재 시 Optional 처리 여부
- [ ] 각 URL 방문 사이 2~5초 랜덤 지연 적용 여부
- [ ] 모든 파일 저장에 `encoding="utf-8"` 명시 여부
- [ ] HTML에 `<meta charset="utf-8">` 보장 여부
- [ ] 리뷰 중복 제거 로직 존재 여부
- [ ] 처리 완료 uid를 즉시 index.json에 기록하여 재실행 시 skip 가능 여부
- [ ] Phase 1 데이터의 `crawled_at` 기반 stale 경고 여부
- [ ] 출력 디렉토리 `mkdir(parents=True, exist_ok=True)` 적용 여부
- [ ] CAPTCHA 감지 로직 및 조기 종료 처리 여부
- [ ] 대용량 HTML(>5MB) 경고 로그 여부

---

## Sources

- Playwright Python 공식 문서 (Context7 /microsoft/playwright.dev) — HIGH confidence
  - frame_locator, add_init_script, set_extra_http_headers, TimeoutError 처리
- Playwright MCP 도구 문서 (Context7 /microsoft/playwright.dev mcp/tools) — HIGH confidence
  - browser_run_code, browser_navigate, browser_wait_for 등 MCP 도구 목록
- 네이버 안티봇 행동 특성 — MEDIUM confidence (공식 문서 없음, 커뮤니티 패턴 기반)
  - navigator.webdriver 감지, rate limiting, CAPTCHA 트리거 조건
- Python 인코딩 (공식 Python 문서) — HIGH confidence
  - open() encoding 파라미터, html.unescape()
