# product-miner

## What This Is

네이버 쇼핑과 네이버 블로그를 대상으로 하는 Python 기반 2단계 크롤러.
Playwright MCP를 활용해 사람처럼 브라우저를 조작하며 데이터를 수집한다.
사용자가 키워드/상품명을 입력하면 1차(목록)→2차(상세) 순서로 크롤링하고 결과를 JSON/HTML/MD로 저장한다.

## Core Value

Playwright MCP로 사람처럼 동작해 anti-bot 차단 없이 네이버 쇼핑·블로그 데이터를 안정적으로 수집한다.

## Current State

**v1.0 SHIPPED 2026-05-21**

- 5개 페이즈, 15개 플랜, 28/28 요구사항 100% 완료
- Python 34개 파일, 1,159 LOC
- 단위 테스트 52개 PASS
- 네이버 쇼핑 2차: 27개 HTML 저장 실 확인
- 네이버 블로그 2차: 27개 HTML + index.json(5개 필드) 실 확인

## Requirements

### Validated

- ✓ CMN-01~06: 공통 인프라 (config, utils, models, storage) — v1.0
- ✓ SHOP1-01~05: 네이버 쇼핑 1차 목록 크롤링 — v1.0
- ✓ SHOP2-01~07: 네이버 쇼핑 2차 상세·리뷰 크롤링 + 재실행 이어하기 — v1.0
- ✓ BLOG1-01~05: 네이버 블로그 1차 목록 크롤링 — v1.0
- ✓ BLOG2-01~05: 네이버 블로그 2차 본문 크롤링 + index.json — v1.0

### Active

(v1.0 완료 — 다음 마일스톤 기획 시 추가)

### Out of Scope

- 로그인 기반 크롤링 — 네이버 로그인 세션 관리는 복잡도 과다
- 스케줄러/자동 반복 실행 — 온디맨드 실행으로 충분
- DB 저장 — JSON 파일로 충분, ORM 도입 불필요
- 네이버 쇼핑/블로그 외 다른 사이트 — 현재 범위 외
- smoke 테스트 자동화 — 네트워크 + 브라우저 필요, CI에서 --ignore=tests/crawlers 제외
- is_ad 판별 정확도 개선 — 광고 배지 DOM 판별 불가 확정 (현재 기본값 False 유지)

## Context

- 기존 스캐폴딩: `src/crawlers/_base.py`(BaseCrawler 추상 베이스), `pyproject.toml`(playwright, pydantic)
- Generator/Evaluator 에이전트가 `.claude/agents/`에 이미 정의되어 있음
- Playwright MCP는 로컬 config에 등록 완료 (`/Users/ny/Documents/programs/product-miner/.claude.json`)
- 네이버 쇼핑 검색 결과는 무한스크롤 방식 (페이지 번호 없음)
- 네이버 블로그 본문은 iframe 내부에 렌더링될 수 있음 (셀렉터 주의 필요)

## Constraints

- **Tech**: Playwright MCP(`mcp__playwright__*`) 필수 — 직접 playwright Python API 대신 MCP 도구 호출
- **Tech**: Python ≥ 3.11, pydantic v2
- **Output**: 파일명에 uid 포함 (`{uid}.html`, `{uid}_reviews.json`) — 방안 A 합의
- **Config**: 스크롤 횟수는 반드시 `config.py`에서 상수로 관리 (매직 넘버 금지)
- **Quality**: CLAUDE.md 하네스 엔지니어링 원칙 — 잔재 코드 금지, ARCHITECTURE.md 1:1 동기화

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Playwright MCP 사용 | 사람처럼 동작하는 브라우저 자동화 필요 | ✓ Good — anti-bot 차단 없이 27개 블로그 수집 성공 |
| 2차 파일명에 uid 사용 (방안 A) | 파일 이름만으로 어떤 상품/블로그인지 식별 가능 | ✓ Good — Phase1→Phase2 참조 단순·명확 |
| 실행 방식: 프롬프트 입력 | 별도 CLI 파서 없이 단순하게 유지 | ✓ Good — 구현 단순, 봇 탐지 인증 수동 Enter와 자연스럽게 통합 |
| uid: 순번(1,2,3...) | 단순하고 파일명으로 쓰기 적합 | ✓ Good — 재실행 이어하기 index.json 참조에도 적합 |
| HTML 깨짐 시 MD 폴백 | 렌더링 이슈 있을 때 텍스트+이미지 URL로 안전하게 저장 | ✓ Good — 27개 블로그 0건 깨짐으로 폴백 불필요했으나 안전망 역할 |
| CSS 셀렉터: prefix/contains 패턴 | CSS Modules 해시 대응 | ✓ Good — Wave 0 DOM 확인 후 확정, 안정적 동작 |
| webdriver 패치: BrowserContext init_script | CAPTCHA 우회 | ✓ Good — 모든 신규 페이지에 자동 적용 |
| 재실행 이어하기: atomic tmp→replace 쓰기 | 부분 처리 시 index.json 손상 방지 | ✓ Good — 중간 실패 복구 안전 보장 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-21 after v1.0 milestone*
