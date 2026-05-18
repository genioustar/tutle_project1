# Phase 1: 공통 인프라 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-17
**Phase:** 01-공통-인프라
**Areas discussed:** smoke test 크롤러 구조, webdriver 패치 전략, Pydantic 모델 선제 설계

---

## smoke test 크롤러 구조

| Option | Description | Selected |
|--------|-------------|----------|
| Phase 2 크롤러 쉘 | Phase 2에서 그대로 확장할 독립 스크립트. BaseCrawler 상속, async crawl() 유지 | ✓ |
| minimal 스모크 테스트만 | MCP 연결 + CAPTCHA 없음만 확인하는 최소 코드. Phase 2에서 처음부터 작성 | |

**User's choice:** Phase 2 크롤러 쉘  
**Notes:** 기존 STATE.md의 "Phase2 독립 클래스: BaseCrawler 상속 안 함" 결정을 뒤집음. 상속 사용으로 변경. async crawl() 유지.

---

## webdriver 패치 전략

| Option | Description | Selected |
|--------|-------------|----------|
| browser_evaluate로 매 navigate 전 주입 | navigate 전마다 Object.defineProperty 실행 | ✓ |
| BaseCrawler 시작 시 한 번만 | crawl() 시작 시 1회만 패치 주입 | |
| Phase 1에서 실제 검증 후 결정 | smoke test에서 두 방법 모두 시도 후 동작하는 것으로 컨텍스트에 반영 | |

**User's choice:** browser_evaluate로 매 navigate 전 주입  
**Notes:** 패치 위치는 BaseCrawler._patch_webdriver() 메서드로 캡슐화.

### 패치 위치 선택

| Option | Description | Selected |
|--------|-------------|----------|
| BaseCrawler._patch_webdriver() 메서드 | _base.py에 추가, 모든 크롤러 재사용 | ✓ |
| src/utils/stealth.py 독립 모듈 | 파일 하나로 분리해 테스트하기 쉬움 | |

---

## Pydantic 모델 선제 설계

| Option | Description | Selected |
|--------|-------------|----------|
| Phase 2-5 전체 필드 선제 정의 | 전체 필드를 Phase 1에서 정의, 후속 Phase 수정 불필요 | ✓ |
| Phase 1 필수 필드만 | smoke test 최소 필드, Phase 2-3에서 확장 | |

**User's choice:** Phase 2-5 전체 필드 선제 정의

### 모델 상속 구조

| Option | Description | Selected |
|--------|-------------|----------|
| 독립 모델 | ShoppingItem(BaseModel), BlogPost(BaseModel) 각각 독립 | ✓ |
| CrawledItem 공통 베이스 | uid 공통 필드는 베이스 상속 | |

**User's choice:** 독립 모델

---

## Claude's Discretion

- `_base.py`의 `RETRY_LIMIT`, `DEFAULT_TIMEOUT_MS` 상수 유지 여부
- `BaseCrawler.__init__` `headless: bool` 파라미터 적합성
- Korean User-Agent 설정 위치
- `naver_shopping_phase1.py`의 `__main__` 블록 구조

## Deferred Ideas

없음 — 논의가 Phase 1 범위 내에서 진행됨
