# product-miner

Playwright Python async API를 사용해 **사람처럼 동작하는** 네이버 쇼핑·블로그 크롤러.

`headless=False` + `navigator.webdriver` 패치로 봇 탐지를 우회하고, 봇 인증 화면이 나타나면 사람이 직접 해제할 때까지 대기합니다.

---

## 기능

| 크롤러 | 설명 | 출력 |
|--------|------|------|
| **쇼핑 목록** | 키워드 검색 후 상품 목록 수집 | `output/naver_shopping/list_{키워드}_{날짜}.json` |
| **쇼핑 상세** | 목록 JSON 기반 상세 페이지 + 리뷰 수집 | `output/naver_shopping/detail/details/{uid}.html` 외 |
| **블로그 목록** | 키워드 검색 후 블로그 글 목록 수집 | `output/naver_blog/list_{키워드}_{날짜}.json` |
| **블로그 상세** | 목록 JSON 기반 본문 HTML 저장 | `output/naver_blog/detail/{uid}.html` 외 |

---

## 요구사항

- Python 3.11+
- Chromium (Playwright가 자동 설치)

---

## 설치

```bash
# 의존성 설치
pip install -e ".[dev]"

# Playwright Chromium 브라우저 설치
playwright install chromium
```

---

## 사용 방법

### 1. 쇼핑 1차 — 상품 목록 수집

```bash
python -m src.crawlers.naver_shopping_list
```

실행하면 키워드를 입력하라는 프롬프트가 나타납니다.

```
검색 키워드를 입력하세요: 에어팟
```

- 봇 탐지 화면이 뜨면 콘솔에 대기 메시지가 출력됩니다. 브라우저에서 직접 인증을 해제한 뒤 Enter를 누르세요.
- 완료 후 `output/naver_shopping/list_에어팟_20260521.json` 형식으로 저장됩니다.

**출력 필드:**

| 필드 | 설명 |
|------|------|
| `uid` | 순번 (1부터 시작) |
| `product_name` | 상품명 |
| `page_url` | 상품 상세 URL |
| `price` | 판매가 (정수, 원) |
| `original_price` | 정상가 (할인 없으면 `null`) |
| `discount_rate` | 할인율 % (할인 없으면 `null`) |
| `mall_name` | 업체명 |
| `review_count` | 리뷰 수 |
| `is_ad` | 광고 여부 |

---

### 2. 쇼핑 2차 — 상세 페이지 + 리뷰 수집

1차 크롤링으로 생성된 JSON 파일을 입력으로 받아 각 상품의 상세 페이지를 방문합니다.

```bash
python -m src.crawlers.naver_shopping_detail
```

```
목록 JSON 파일 경로를 입력하세요: output/naver_shopping/list_에어팟_20260521.json
```

**출력 구조:**

```
output/naver_shopping/detail/
├── details/
│   ├── {uid}.html          # 상세 페이지 HTML
│   └── {uid}.md            # HTML 깨짐 시 텍스트 폴백
├── reviews/
│   └── {uid}_reviews.json  # 리뷰 목록
└── index.json              # 처리 완료 uid 이어하기 기록
```

> **이어하기 지원**: 중단 후 재실행하면 `index.json`을 기준으로 이미 처리된 uid를 건너뜁니다.

---

### 3. 블로그 1차 — 글 목록 수집

```bash
python -m src.crawlers.naver_blog_list
```

```
검색 키워드를 입력하세요: 맛집 후기
```

**출력 필드:**

| 필드 | 설명 |
|------|------|
| `uid` | 순번 |
| `title` | 글 제목 |
| `url` | 블로그 포스트 URL |
| `author` | 작성자 ID |
| `is_ad` | 광고 여부 |

---

### 4. 블로그 2차 — 본문 HTML 저장

```bash
python -m src.crawlers.naver_blog_detail
```

```
목록 JSON 파일 경로를 입력하세요: output/naver_blog/list_맛집_후기_20260521.json
```

구형 블로그(iframe 방식)와 신형 블로그(SPA 방식)를 자동으로 감지해 본문을 저장합니다.

**출력 구조:**

```
output/naver_blog/detail/
├── {uid}.html          # 본문 HTML
├── {uid}.md            # HTML 깨짐 시 텍스트 폴백
└── index.json          # 처리 완료 uid 이어하기 기록 (5개 필드)
```

---

## 봇 탐지 대응

크롤러가 봇 탐지 화면(CAPTCHA, 로그인 요구 등)을 감지하면 자동으로 일시 정지합니다.

```
[봇 탐지 감지] 브라우저에서 인증을 완료한 뒤 Enter를 누르세요:
```

브라우저 창에서 직접 인증을 완료한 후 콘솔에서 Enter를 누르면 크롤링이 재개됩니다.

---

## 테스트

```bash
# 단위 테스트 실행 (네트워크 불필요)
pytest

# 네트워크 필요 테스트 포함 (실제 브라우저 실행)
pytest --run-network -m network

# 브라우저 smoke 테스트 제외 (CI 환경)
pytest --ignore=tests/crawlers
```

---

## 프로젝트 구조

```
product-miner/
├── src/
│   ├── config.py                      # 공통 상수 (스크롤 횟수, UA 등)
│   ├── crawlers/
│   │   ├── _base.py                   # BaseCrawler (봇 탐지 우회 공통 로직)
│   │   ├── naver_shopping_list.py   # 쇼핑 1차 크롤러
│   │   ├── naver_shopping_detail.py   # 쇼핑 2차 크롤러
│   │   ├── naver_blog_list.py       # 블로그 1차 크롤러
│   │   └── naver_blog_detail.py       # 블로그 2차 크롤러
│   ├── models/
│   │   ├── shopping.py                # ShoppingItem Pydantic 스키마
│   │   └── blog.py                    # BlogPost Pydantic 스키마
│   ├── storage/
│   │   └── file_writer.py             # JSON/HTML/MD 파일 저장
│   └── utils/
│       ├── human.py                   # 랜덤 딜레이 (사람처럼 동작)
│       └── content_validator.py       # HTML 깨짐 감지
├── tests/                             # 단위 테스트 (52종 PASS)
├── output/                            # 크롤링 결과 저장 (gitignore)
├── pyproject.toml
├── ARCHITECTURE.md                    # 모듈 상세 설계 문서
└── history.md                        # 변경 이력
```

---

## 의존성

| 패키지 | 버전 | 용도 |
|--------|------|------|
| `playwright` | >=1.49.0 | 브라우저 자동화 |
| `pydantic` | >=2.0.0 | 데이터 스키마 검증 |
| `pytest` | >=8.0.0 | 테스트 (dev) |
| `pytest-asyncio` | >=0.23.0 | 비동기 테스트 (dev) |
