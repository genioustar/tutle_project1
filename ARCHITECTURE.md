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
│   ├── crawlers/
│   │   ├── __init__.py
│   │   └── _base.py              # 공통 베이스 클래스 (BaseCrawler)
│   ├── models/
│   │   └── __init__.py           # Pydantic 데이터 스키마
│   ├── storage/
│   │   └── __init__.py           # 저장 어댑터 (JSON/CSV 등)
│   └── utils/
│       └── __init__.py           # human-like 동작 유틸리티
├── tests/
│   └── crawlers/                 # 사이트별 크롤러 테스트
├── output/                       # 크롤링 결과 (gitignore)
├── logs/                         # 실행 로그 (gitignore)
├── pyproject.toml                # 의존성 (playwright, pydantic)
├── .gitignore
├── ARCHITECTURE.md               # 이 파일
└── history.md                    # 변경 이력
```

## 핵심 모듈

### `src/crawlers/_base.py`
- `BaseCrawler` (ABC): 사이트별 크롤러가 상속하는 추상 베이스
  - `crawl() -> list[dict]`: 크롤링 수행 (추상)
  - `get_site_name() -> str`: 사이트 식별자 반환 (추상)
- 상수: `RETRY_LIMIT = 3`, `DEFAULT_TIMEOUT_MS = 30_000`

### `src/models/`
- 사이트별 추출 데이터를 Pydantic 모델로 정의 (타겟 사이트 확정 후 추가)

### `src/storage/`
- 크롤링 결과 저장 어댑터 (타겟 사이트 확정 후 추가)

### `src/utils/`
- human-like 동작 헬퍼: 랜덤 지연, 마우스 이동 패턴 (필요 시 추가)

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
