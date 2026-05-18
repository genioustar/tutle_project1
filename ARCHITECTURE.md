# product-miner 아키텍처

## 개요
Playwright MCP를 활용해 사람처럼 동작하는 Python 기반 크롤러 프레임워크.
특정 타겟 사이트별 독립 모듈로 구성하며, Generator/Evaluator 에이전트 워크플로우로 품질을 보장한다.

## 디렉토리 구조

```
product-miner/
├── .claude/
│   ├── CLAUDE.md                  # 프로젝트 개발 규칙
│   └── agents/
│       ├── generator.md           # 구현 담당 agent (sonnet)
│       └── evaluator.md           # 검증 담당 agent (opus)
├── src/
│   ├── __init__.py
│   ├── config.py                  # 공통 상수 (스크롤 횟수, 딜레이 범위, UA 등)
│   ├── crawlers/
│   │   ├── __init__.py
│   │   └── _base.py               # 공통 베이스 클래스 (BaseCrawler)
│   ├── models/
│   │   ├── __init__.py            # ShoppingItem, BlogPost 공개 API
│   │   ├── shopping.py            # 네이버 쇼핑 상품 스키마 (Pydantic v2)
│   │   └── blog.py                # 네이버 블로그 포스트 스키마 (Pydantic v2)
│   ├── storage/
│   │   ├── __init__.py            # write_json, write_html, write_md 공개 API
│   │   └── file_writer.py         # 파일 저장 어댑터 (JSON/HTML/MD)
│   └── utils/
│       ├── __init__.py            # click_delay, scroll_delay, move_delay, is_content_broken 공개 API
│       ├── human.py               # 랜덤 딜레이 생성 함수
│       └── content_validator.py   # HTML 콘텐츠 깨짐 감지
├── tests/
│   ├── __init__.py
│   ├── test_config.py             # config.py 상수 단위 테스트
│   ├── test_human.py              # human.py 딜레이 범위 단위 테스트
│   ├── test_content_validator.py  # content_validator.py 단위 테스트
│   ├── test_models.py             # ShoppingItem, BlogPost 단위 테스트
│   ├── test_file_writer.py        # file_writer.py 단위 테스트
│   └── crawlers/                  # 사이트별 크롤러 테스트
├── output/                        # 크롤링 결과 (gitignore)
├── logs/                          # 실행 로그 (gitignore)
├── pyproject.toml                 # 의존성 (playwright, pydantic)
├── .gitignore
├── ARCHITECTURE.md                # 이 파일
└── history.md                     # 변경 이력
```

## 핵심 모듈

### `src/config.py`
공통 상수 모음. 모든 크롤러에서 import해 매직 넘버를 제거한다.
- `SCROLL_COUNT: int = 10` — 일반 스크롤 횟수
- `REVIEW_SCROLL_COUNT: int = 100` — 리뷰 스크롤 횟수
- `MIN_DELAY_SEC: float = 0.3` — 클릭 딜레이 하한 (300ms)
- `MAX_DELAY_SEC: float = 5.0` — 항목 이동 딜레이 상한 (5000ms)
- `USER_AGENT: str` — Chrome/Windows 한국어 UA
- `NAVER_LOCALE: str = "ko-KR"`
- `NAVER_TIMEZONE: str = "Asia/Seoul"`

### `src/crawlers/_base.py`
- `BaseCrawler` (ABC): 사이트별 크롤러가 상속하는 추상 베이스
  - `crawl() -> list[dict]`: 크롤링 수행 (추상)
  - `get_site_name() -> str`: 사이트 식별자 반환 (추상)
- 상수: `RETRY_LIMIT = 3`, `DEFAULT_TIMEOUT_MS = 30_000`

### `src/models/shopping.py`
- `ShoppingItem(BaseModel)`: 네이버 쇼핑 크롤링 결과 단일 상품
  - 필드: `uid: int`, `product_name: str`, `page_url: str`, `review_count: int`, `price: int`
  - `parse_korean_number()`: `"12,900원"` → `12900`, `"1,234개"` → `1234` 변환 validator

### `src/models/blog.py`
- `BlogPost(BaseModel)`: 네이버 블로그 크롤링 결과 단일 포스트
  - 필드: `uid: int`, `author: str`, `is_ad: bool`, `title: str`, `url: str`

### `src/storage/file_writer.py`
- `write_json(data: list[dict], path: Path) -> None`: JSON 저장 (ensure_ascii=False, indent=2)
- `write_html(html: str, path: Path) -> None`: HTML 저장
- `write_md(content: str, path: Path) -> None`: Markdown 저장
- 공통: `encoding="utf-8"`, `path.parent.mkdir(parents=True, exist_ok=True)` 자동 처리

### `src/utils/human.py`
- `click_delay() -> float`: 클릭 딜레이 반환 (0.3~0.8초)
- `scroll_delay() -> float`: 스크롤 딜레이 반환 (0.8~2.0초)
- `move_delay() -> float`: 항목 이동 딜레이 반환 (2.0~5.0초)

### `src/utils/content_validator.py`
- `is_content_broken(html: str) -> bool`: HTML 깨짐 감지
  - `True` 조건: 길이 < 200자 OR U+FFFD(`�`) 존재 OR 완성형 한글([가-힣]) < 10자

## 에이전트 워크플로우
```
Team Lead (opus)
    ├── generator (sonnet) → 구현 + 테스트 실행
    └── evaluator (opus)  → 검증 판정 (PASS/FAIL/FLAG)
```

## 의존성
- `playwright>=1.49.0` — 브라우저 자동화 (Playwright MCP 연동)
- `pydantic>=2.0.0` — 데이터 스키마 및 유효성 검증
- `pytest>=8.0.0`, `pytest-asyncio>=0.23.0` — 테스트 (dev)
