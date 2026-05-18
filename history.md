# 변경 이력

## 2026-05-18
- [Phase 1 Plan 02] 공통 인프라 핵심 레이어 구현 완료
  - [config.py] 7개 공통 상수 정의 (SCROLL_COUNT, REVIEW_SCROLL_COUNT, MIN/MAX_DELAY_SEC, USER_AGENT, NAVER_LOCALE, NAVER_TIMEZONE)
  - [utils/human.py] 랜덤 딜레이 함수 3개 구현 (click_delay, scroll_delay, move_delay)
  - [utils/content_validator.py] HTML 깨짐 감지 함수 구현 (is_content_broken) — 3가지 기준 (길이/대체문자/한글수)
  - [models/shopping.py] ShoppingItem Pydantic v2 모델 구현 — parse_korean_number validator 포함
  - [models/blog.py] BlogPost Pydantic v2 모델 구현
  - [storage/file_writer.py] write_json, write_html, write_md 저장 어댑터 구현 (encoding=utf-8, 디렉토리 자동 생성)
  - [tests] 단위 테스트 5개 파일, 28개 테스트 전체 통과 (TDD: RED → GREEN)
  - [ARCHITECTURE.md] 신규 모듈 구조 반영

## 2026-05-17
- [plan-phase 1] 리서치 중 브라우저 자동화 방식 모순 발견 및 결정 수정
  - [브라우저 라이브러리] 표준 `playwright` Python 라이브러리 사용 확정
    - SUPERSEDED: "Playwright MCP 사용" — MCP는 LLM 전용 프로토콜, Python 스크립트 직접 호출 불가. `pyproject.toml` 의존성(`playwright>=1.49.0`)과 일치하는 표준 API 사용
  - [webdriver 패치] `context.add_init_script()` 1회 등록으로 변경, 반환값 `undefined`
    - SUPERSEDED: D-04 "매 `browser_navigate` 전 `browser_evaluate`로 주입, `() => false` 반환" — 표준 Playwright는 `add_init_script`로 자동 적용, `false` 반환은 일부 봇 탐지기 역효과
  - [_patch_webdriver 메서드] `_create_context(browser)` 메서드로 통합 (context 생성 + UA + webdriver 패치)
    - SUPERSEDED: D-05 별도 `_patch_webdriver()` 메서드 — 단일 메서드로 통합
  - [headless] 기본값 `False` 확정 — Naver 봇 탐지 회피
    - SUPERSEDED: `BaseCrawler(headless: bool = True)` 기본값

- [discuss] Phase 1 컨텍스트 수집 — 공통 인프라 설계 결정사항 확정
  - [크롤러 구조] 모든 크롤러가 `BaseCrawler` 상속 사용, `async def crawl()` 유지
    - SUPERSEDED: 'Phase2 독립 클래스: BaseCrawler 상속 안 함' — 상속 재사용이 더 일관성 있음
  - [Pydantic 모델] Phase 2-5 전체 필드 Phase 1에서 선제 정의 (ShoppingItem, BlogPost 독립 모델)

## 2026-05-16
- [init] 프로젝트 셋업 — Playwright MCP 기반 Python 크롤러 초기 구조 구성
  - `.claude/agents/generator.md`, `evaluator.md` 생성 (CLAUDE.md Agent 생성 필수 규칙 준수)
  - `src/` 디렉토리 구조 및 `BaseCrawler` 추상 베이스 작성
  - `pyproject.toml` 의존성 정의 (playwright, pydantic)
  - `ARCHITECTURE.md` 초기 작성
