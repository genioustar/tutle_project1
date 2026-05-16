# Features Research — Naver Crawler

**Domain:** 네이버 쇼핑 + 네이버 블로그 2단계 크롤러
**Researched:** 2026-05-17
**Confidence:** MEDIUM (웹 접근 제한으로 실시간 DOM 검증 불가 — 훈련 데이터 기준 2024년 패턴 + PROJECT.md 요구사항 결합)

---

## Naver Shopping: Data Extraction Patterns

### 검색 결과 페이지 구조 (1차 크롤링)

**진입 URL 패턴:**
```
https://shopping.naver.com/search/all?query={키워드}
https://shopping.naver.com/search/all?query={키워드}&sort=rel&pagingIndex=1
```

**무한스크롤 메커니즘:**
- 네이버 쇼핑 검색 결과는 페이지 번호(pagination) 없이 스크롤 다운 시 추가 상품을 동적 로드
- 내부적으로 `pagingIndex` 파라미터를 증가시키며 XHR/Fetch 요청 발생
- 스크롤 감지 기준: 페이지 하단 `sentinel` 요소 또는 전체 높이의 80% 이상 스크롤 시 트리거
- 한 번 스크롤에 약 24~40개 상품 추가 로드 (서버 측 설정에 따라 변동)

**상품 카드 DOM 구조 (MEDIUM confidence — 2024년 기준):**
```
ul.basicList_list__  (상품 목록 컨테이너)
  └── li.basicList_item__  (개별 상품 카드)
       ├── div.product_title__  또는  strong.product_title__
       │     └── a[href]  → 상품 상세 page_url
       │         └──텍스트 노드  → 상품명
       ├── span.price_num__  또는  em.price_num__  → 가격 (숫자+단위 혼재)
       └── span.product_grade__  또는  em.count__  → 리뷰수
```

**실제 셀렉터 주의사항:**
- 네이버 쇼핑은 CSS 클래스명에 `__` suffix + 해시값(예: `basicList_list__3XCVO`)을 붙이는 CSS Modules 방식 사용
- 해시 부분은 배포 버전마다 변경됨 → `[class^="basicList_list"]` 또는 `[class*="basicList_item"]` 패턴으로 prefix 매칭 필요
- 또는 `data-*` 속성이나 역할 기반 셀렉터(`role="listitem"`) 활용 권장

**추출 필드별 셀렉터 (구현 시 실제 DOM 확인 후 보정 필요):**

| 필드 | 셀렉터 후보 | 비고 |
|------|------------|------|
| 상품명 | `[class*="product_title"] a` | 링크 텍스트 = 상품명 |
| page_url | `[class*="product_title"] a[href]` | 절대 URL 또는 상대 URL |
| 가격 | `[class*="price_num"]` | 쉼표 포함 숫자 문자열, "원" 제거 필요 |
| 리뷰수 | `[class*="product_grade"] em` 또는 `[class*="review_count"]` | "리뷰 1,234" 형식, 숫자만 추출 |

**가격 파싱 처리:**
```python
import re
price_raw = "12,900원"
price = int(re.sub(r"[^\d]", "", price_raw))  # → 12900
```

**리뷰수 파싱 처리:**
```python
review_raw = "리뷰 1,234"
review_count = int(re.sub(r"[^\d]", "", review_raw))  # → 1234
review_count = 0 if not review_raw.strip() else review_count  # 리뷰 없는 상품 처리
```

---

### 상품 상세 페이지 구조 (2차 크롤링)

**상세정보 펼쳐보기 버튼:**
- 위치: 상품 설명 섹션 하단, 텍스트 잘림 처리 영역 아래
- 셀렉터 후보: `button[class*="expandButton"]`, `button:has-text("상세정보 펼쳐보기")`, `[class*="moreButton"]`
- 동작: 클릭 시 숨겨진 이미지/텍스트 영역 펼침 (JavaScript로 높이 제한 해제)
- 클릭 후 처리: 추가 이미지 지연 로드(lazy load) 대기 필요 — `waitForLoadState("networkidle")` 또는 고정 딜레이

**상세정보 영역 저장:**
- 펼쳐진 상세정보 HTML: `[class*="product_detail"]` 또는 `[class*="detail_contents"]` 하위 전체
- 이미지는 네이버 CDN에 절대 URL로 저장됨 → HTML 그대로 저장해도 이미지 참조 가능
- MD 폴백 조건: HTML 저장 후 한글 깨짐 확인 (인코딩 이슈 시 BeautifulSoup으로 텍스트 추출)

**리뷰 전체보기 및 페이지네이션:**
- "리뷰 전체보기" 버튼: 상품 상세 페이지 내 리뷰 섹션 상단
- 셀렉터 후보: `button:has-text("리뷰 전체보기")`, `a:has-text("전체 리뷰")`
- 클릭 후: 리뷰 전용 레이어/섹션으로 포커스 이동, 또는 별도 탭 열림 가능성 있음

**리뷰 수집 스크롤 패턴:**
- 리뷰 영역이 별도 모달 또는 섹션으로 렌더링됨
- 스크롤 100회 = 약 100~300개 리뷰 수집 (회당 1~3개 리뷰 로드)
- 각 리뷰 카드 필드: 작성자, 별점, 날짜, 본문 텍스트, 이미지 URL

**리뷰 카드 셀렉터 (MEDIUM confidence):**
```
[class*="review_item"] 또는 [class*="reviewItem"]
  ├── [class*="reviewer_name"]   → 작성자
  ├── [class*="star_rating"]     → 별점
  ├── [class*="review_date"]     → 날짜
  └── [class*="review_text"]     → 본문
```

---

## Naver Blog: Data Extraction Patterns

### 블로그 검색 결과 페이지 (1차 크롤링)

**진입 경로:**
```
1. https://www.naver.com/ → 검색창에 키워드 입력 → Enter
2. 검색 결과 페이지 → "블로그" 탭 클릭
   또는 직접 URL: https://search.naver.com/search.naver?query={키워드}&where=blog
```

**블로그 검색 결과 DOM 구조 (MEDIUM confidence — 2024년 기준):**
```
ul.lst_total  또는  div.total_area
  └── li.bx  (각 블로그 포스트 카드)
       ├── div.user_info  (작성자 + 광고 표시 영역)
       │     ├── a.writer  또는  span.name  → 글쓴이
       │     └── svg  (존재 시 = 광고 포스트)
       ├── a.title  또는  a[class*="title"]  → 글제목 + href = url
       └── div.dsc_area  → 본문 미리보기 텍스트
```

**광고 감지 로직 — SVG 태그 기반:**
```python
# PROJECT.md 명시 요구사항: 같은 div에 svg 태그 존재 = 광고
# Playwright MCP로 구현 시:
# 1. user_info div 내부에 svg 요소가 있는지 확인
is_ad = await page.locator("li.bx .user_info svg").count() > 0

# 또는 각 카드별 순회:
cards = page.locator("li.bx")
for i in range(await cards.count()):
    card = cards.nth(i)
    is_ad = await card.locator(".user_info svg").count() > 0
```

**광고 판별 추가 힌트 (LOW confidence — 단일 소스):**
- `data-type="ad"` 속성이 상위 `li` 또는 `div`에 존재할 수 있음
- "파워링크", "광고" 텍스트가 별도 배지로 표시되는 경우도 있음
- SVG 방식이 가장 안정적 (PROJECT.md에서 명시)

**URL 추출:**
- 네이버 블로그 URL 형식: `https://blog.naver.com/{블로거ID}/{포스트번호}`
- 검색 결과의 href는 네이버 리디렉션 URL일 수 있음: `https://blog.naver.com/...` 또는 `/search/...?...`
- 최종 URL은 `page.url()` 또는 `response.url`로 리디렉션 후 확보

---

### 블로그 본문 추출 (2차 크롤링)

**iframe 구조 — 가장 중요한 기술적 이슈:**

네이버 블로그는 두 가지 렌더링 방식이 혼재:

1. **구형 블로그 (iframe 방식, LEGACY):**
   - URL: `https://blog.naver.com/{ID}/{번호}` 접속 시 외부 shell 로드
   - 실제 본문은 `<iframe id="mainFrame" src="/PostView.nhn?...">` 내부에 렌더링
   - Playwright에서 iframe 접근: `page.frame_locator("#mainFrame").locator("div#postViewArea")`
   - iframe 내부 DOM이 완전히 로드될 때까지 대기 필요

2. **신형 블로그 (SPA 방식, 현재 주류):**
   - URL: `https://m.blog.naver.com/{ID}/{번호}` 또는 PC에서도 React 기반
   - 직접 DOM에 본문 렌더링 (`div.se-main-container` 또는 `div[class*="se-component"]`)
   - iframe 없이 접근 가능

**실용적 처리 전략:**
```python
# 1. iframe 존재 여부 확인
iframe_count = await page.locator("#mainFrame").count()

if iframe_count > 0:
    # 구형 블로그
    frame = page.frame_locator("#mainFrame")
    content = await frame.locator("#postViewArea, div.post-view").inner_html()
else:
    # 신형 블로그 (Smart Editor)
    content = await page.locator(".se-main-container, #post-area").inner_html()
```

**본문 컨텐츠 타입별 셀렉터:**
| 에디터 버전 | 본문 셀렉터 | 이미지 셀렉터 |
|-------------|------------|--------------|
| Smart Editor One (신형) | `.se-main-container` | `.se-image img` |
| 구형 에디터 (iframe) | `#postViewArea` | `#postViewArea img` |
| 모바일 URL 강제 | `.post_ct` | `.post_ct img` |

**신뢰도 높은 접근 방법 — 모바일 URL 전환:**
- `https://m.blog.naver.com/{ID}/{번호}` 형식으로 전환 시 iframe 없이 본문 직접 접근 가능
- PC URL에서 모바일 URL로 변환: `blog.naver.com` → `m.blog.naver.com`
- 단, 일부 구형 블로그는 모바일 URL에서도 iframe 유지

**HTML 저장 vs MD 폴백 판단 기준:**
```python
html_content = await page.content()
# 한글 포함 여부로 깨짐 판단
import unicodedata
korean_chars = [c for c in html_content if unicodedata.name(c, "").startswith("HANGUL")]
if len(korean_chars) < 10:  # 한글이 거의 없으면 깨진 것으로 판단
    # MD 폴백: 텍스트만 추출
    text = await page.locator("본문셀렉터").inner_text()
    # 이미지 URL 별도 추출
    images = await page.locator("img").evaluate_all("els => els.map(e => e.src)")
```

---

## Human-like Behavior Requirements

### 네이버가 봇으로 감지하는 패턴

**고위험 봇 시그니처:**
1. 요청 간격이 균일함 (e.g., 정확히 1000ms마다)
2. 마우스 이동 없이 직접 클릭
3. 스크롤이 순간이동 (position 0 → 10000px 즉시 이동)
4. `navigator.webdriver` 속성이 `true`로 노출됨
5. User-Agent가 Playwright 기본값 (`HeadlessChrome/...`)
6. 비정상적으로 빠른 폼 입력 (타이핑 딜레이 없음)

**네이버 특수 감지 포인트:**
- 쿠키 없이 접근 (브라우저 컨텍스트 재사용 권장)
- Referer 헤더 없는 직접 상품 페이지 접근
- 검색→결과→상세 로 이어지는 자연스러운 navigation 흐름 없이 직접 URL 접근

### 사람처럼 동작하기 위한 구현 패턴

**랜덤 딜레이 (utils/human_behavior.py에서 관리):**
```python
import random
import asyncio

async def random_delay(min_ms: int = 500, max_ms: int = 2000) -> None:
    """사람의 반응속도를 모방한 랜덤 딜레이"""
    delay = random.uniform(min_ms / 1000, max_ms / 1000)
    await asyncio.sleep(delay)

# 클릭 전후 딜레이 예시
CLICK_DELAY_MIN_MS = 300
CLICK_DELAY_MAX_MS = 1200

# 스크롤 딜레이 예시
SCROLL_DELAY_MIN_MS = 800
SCROLL_DELAY_MAX_MS = 2500
```

**스크롤 패턴 — 점진적 스크롤:**
```python
# 나쁜 예: 즉각 이동
await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

# 좋은 예: 단계적 스크롤
async def human_scroll_down(page, steps: int = 5):
    current_pos = await page.evaluate("window.scrollY")
    target = current_pos + random.randint(300, 800)  # 300~800px씩
    for _ in range(steps):
        await page.evaluate(f"window.scrollBy(0, {target // steps})")
        await asyncio.sleep(random.uniform(0.05, 0.15))  # 50~150ms 미세 딜레이
```

**마우스 이동 패턴:**
```python
# Playwright MCP: 클릭 전 마우스를 근처로 먼저 이동
# mcp__playwright__mouse_move → mcp__playwright__mouse_click 순서
```

**입력 패턴 — 타이핑 딜레이:**
```python
# 검색어 입력 시 문자별 딜레이
# Playwright: type() 메서드 + delay 파라미터 사용
# delay=random.randint(50, 150)ms per character
```

**권장 딜레이 설정 (config.py에 상수로 관리):**
| 액션 | 최소(ms) | 최대(ms) | 비고 |
|------|---------|---------|------|
| 페이지 로드 후 대기 | 1500 | 3000 | 렌더링 완료 보장 |
| 클릭 전 | 300 | 800 | 자연스러운 반응 |
| 클릭 후 | 500 | 1500 | 다음 요소 인식 대기 |
| 스크롤 1회 | 800 | 2000 | 컨텐츠 로드 대기 |
| 무한스크롤 감지 후 | 1000 | 2500 | XHR 완료 대기 |
| 상품 페이지 간 이동 | 2000 | 5000 | rate limit 회피 |

**세션 유지 전략:**
- 브라우저 컨텍스트(쿠키, 로컬스토리지)를 크롤링 세션 내내 유지
- Playwright `browser_context` 재사용 (매 상품마다 새 컨텍스트 생성 금지)
- User-Agent: 실제 Chrome 버전 기반으로 설정 (Playwright 기본값 비사용)

---

## Data Flow: Phase 1 → Phase 2

### 네이버 쇼핑 데이터 흐름

**Phase 1 출력 스키마 (Pydantic 모델):**
```python
class ShoppingPhase1Item(BaseModel):
    uid: int                    # 순번 (1부터 시작)
    product_name: str           # 상품명
    page_url: str               # 상품 상세 페이지 URL
    review_count: int           # 리뷰수 (없으면 0)
    price: int                  # 가격 (원 단위 정수)
    crawled_at: str             # ISO 8601 타임스탬프
```

**Phase 1 저장 경로:**
```
output/naver_shopping/phase1_{키워드}_{YYYYMMDD}.json
```

**Phase 2 입력 → 출력 흐름:**
```
phase1_{키워드}_{날짜}.json
  → 각 item의 uid + page_url 사용
  → output/naver_shopping/phase2/
       ├── details/
       │     ├── 1.html  (또는 1.md)
       │     ├── 2.html
       │     └── ...
       └── reviews/
             ├── 1_reviews.json
             ├── 2_reviews.json
             └── ...
```

**Phase 2 리뷰 스키마:**
```python
class ReviewItem(BaseModel):
    reviewer: str
    rating: int                 # 1~5
    date: str
    body: str
    images: list[str]           # 이미지 URL 목록

class ShoppingPhase2Reviews(BaseModel):
    uid: int
    product_url: str
    reviews: list[ReviewItem]
    crawled_at: str
```

---

### 네이버 블로그 데이터 흐름

**Phase 1 출력 스키마:**
```python
class BlogPhase1Item(BaseModel):
    uid: int                    # 순번 (1부터 시작)
    author: str                 # 글쓴이
    is_ad: bool                 # 광고 여부 (SVG 태그 감지)
    title: str                  # 글제목
    url: str                    # 블로그 포스트 URL
    crawled_at: str             # ISO 8601 타임스탬프
```

**Phase 1 저장 경로:**
```
output/naver_blog/phase1_{키워드}_{YYYYMMDD}.json
```

**Phase 2 입력 → 출력 흐름:**
```
phase1_{키워드}_{날짜}.json
  → 각 item의 uid + url 사용
  → output/naver_blog/phase2/
       ├── 1.html  (또는 1.md)
       ├── 2.html
       ├── ...
       └── index.json          # 처리 결과 인덱스
```

**index.json 스키마:**
```python
class BlogPhase2Index(BaseModel):
    uid: int
    source_url: str
    saved_path: str             # 저장된 파일 경로
    format: str                 # "html" 또는 "md"
    crawled_at: str
```

---

## Edge Cases and Quality Issues

### 네이버 쇼핑 엣지 케이스

**1. 리뷰 없는 상품:**
- 리뷰수 셀렉터가 존재하지 않거나 "리뷰 없음" 텍스트 표시
- 처리: `review_count = 0`으로 기본값 설정, 셀렉터 미존재 시 예외 잡고 0 반환

**2. 가격 형식 다양성:**
- "12,900원", "12900", "12,900원~", "최저 12,900원"
- 숫자만 추출 후 정수 변환 → 범위 표시(`~`)는 최저가 기준

**3. 품절 상품:**
- 가격 영역이 없거나 "품절" 텍스트 표시
- 처리: `price = None` 허용 또는 `price = -1`로 마커

**4. 상세정보 펼쳐보기 버튼 없는 상품:**
- 짧은 상세정보는 버튼 없이 전체 표시됨
- 처리: 버튼 셀렉터 존재 확인 후 없으면 현재 상태로 저장

**5. 리뷰 더보기 없는 상품:**
- 리뷰 수가 적으면 "전체보기" 버튼 없이 모두 표시
- 처리: 버튼 없으면 현재 화면 리뷰 그대로 수집

**6. CSS 클래스명 해시 변경:**
- 네이버 배포 시 CSS Modules 해시 갱신 → 셀렉터 깨짐
- 처리: `[class^="prefix"]`, `[class*="keyword"]` 패턴 셀렉터 사용
- 또는 텍스트 기반 셀렉터 혼용: `button:has-text("상세정보 펼쳐보기")`

**7. 네이버 쇼핑 리디렉션:**
- 일부 상품 page_url이 파트너사 URL로 리디렉션됨
- 처리: `page.url()`로 최종 URL 확보, 네이버 도메인이 아닌 경우 기록

### 네이버 블로그 엣지 케이스

**1. 블로그 비공개 포스트:**
- 접근 시 로그인 요구 또는 "비공개" 안내 페이지
- 처리: 본문 셀렉터 없으면 `is_private = True`로 기록, MD 폴백 스킵

**2. 구형 블로그 iframe 중첩:**
- 일부 구형 블로그는 iframe 안에 또 다른 iframe 존재
- 처리: 재귀적 iframe 탐색 또는 모바일 URL(`m.blog.naver.com`)로 전환

**3. 글쓴이 추출 실패:**
- 기업/브랜드 블로그는 author 형식이 다를 수 있음
- 처리: 다중 셀렉터 순서 시도 후 실패 시 `"UNKNOWN"` 기록

**4. 광고 감지 오탐:**
- SVG가 장식 목적(아이콘)으로 user_info 영역에 존재할 수 있음
- 처리: SVG의 `aria-label` 또는 `title`로 광고 관련 텍스트 추가 확인

**5. 검색 결과 페이지 변동:**
- "블로그" 탭 클릭 후 URL 변경 + 로딩 대기 필요
- `waitForNavigation()` 또는 `waitForSelector()` 사용

**6. 블로그 이미지 CDN 만료:**
- 수집 후 시간이 지나면 이미지 URL 만료 가능
- HTML로 저장 시 이미지는 CDN 참조 상태 (오프라인 보존 불가)
- MD 폴백: 이미지 URL만 텍스트로 기록

### 공통 품질 이슈

**셀렉터 fragility (중요도 HIGH):**
- 네이버는 A/B 테스트 및 정기 배포로 DOM 구조 변경 빈번
- 대응: 1차 셀렉터 실패 시 2차 셀렉터 fallback 체인 구현
- 모니터링: 수집된 데이터에 None 비율이 10% 초과 시 셀렉터 점검 알림

**rate limiting / IP 차단:**
- 짧은 시간 내 과다 요청 시 CAPTCHA 또는 차단 발생
- 증상: 리다이렉트 → `naver.com/robots.txt` 또는 빈 결과 반환
- 대응: 상품 간 2~5초 랜덤 딜레이, 장시간 크롤링 시 20~30분 간격으로 브레이크

**인코딩 이슈:**
- 네이버 페이지: UTF-8 기본이나 일부 구형 블로그는 EUC-KR
- 처리: `chardet` 라이브러리로 인코딩 감지 후 변환

**JavaScript 의존성:**
- 네이버 쇼핑/블로그 모두 JavaScript 렌더링 필수
- Playwright MCP 사용이 필수인 이유: requests/BeautifulSoup으로 불가
- `waitForSelector()` 또는 `waitForLoadState("networkidle")` 이후 DOM 접근

---

## Table Stakes (없으면 크롤러가 동작하지 않음)

| 기능 | 이유 | 복잡도 |
|------|------|--------|
| CSS Modules prefix 셀렉터 | 해시 변동 대응 필수 | 낮음 |
| iframe 감지 및 전환 | 블로그 본문 접근 필수 | 중간 |
| 랜덤 딜레이 | anti-bot 우회 필수 | 낮음 |
| 리뷰수/가격 파싱 (숫자 추출) | 원시 텍스트 → 정수 변환 | 낮음 |
| SVG 기반 광고 감지 | PROJECT.md 명시 요구사항 | 낮음 |
| 무한스크롤 감지 + 대기 | 1차 수집의 핵심 | 중간 |

## Differentiators (구현 시 품질 차별화)

| 기능 | 가치 | 복잡도 |
|------|------|--------|
| 셀렉터 fallback 체인 | 네이버 배포 시에도 지속 동작 | 중간 |
| 품질 검증 (None 비율 모니터링) | 수집 실패 조기 감지 | 중간 |
| 모바일 URL 자동 전환 | iframe 문제 우회 | 낮음 |
| 수집 진행률 로깅 | 장시간 실행 모니터링 | 낮음 |

## Anti-Features (구현하지 말 것)

| 금지 기능 | 이유 | 대안 |
|-----------|------|------|
| requests + BeautifulSoup | JS 렌더링 불가 | Playwright MCP 필수 |
| 고정 딜레이 (time.sleep(1)) | 봇 감지 패턴 | random.uniform() |
| 브라우저 컨텍스트 매번 초기화 | 쿠키 리셋 → 차단 가능성 | 세션 재사용 |
| 셀렉터 하드코딩 (full class name) | 해시 변경 시 즉시 깨짐 | prefix/contains 패턴 |
| 병렬 요청 | 네이버 rate limit 즉시 트리거 | 순차 처리 |
