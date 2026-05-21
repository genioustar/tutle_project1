# product-miner

## What This Is

네이버 쇼핑과 네이버 블로그를 대상으로 하는 Python 기반 2단계 크롤러.
Playwright MCP를 활용해 사람처럼 브라우저를 조작하며 데이터를 수집한다.
사용자가 키워드/상품명을 입력하면 1차(목록)→2차(상세) 순서로 크롤링하고 결과를 JSON/HTML/MD로 저장한다.

## Core Value

Playwright MCP로 사람처럼 동작해 anti-bot 차단 없이 네이버 쇼핑·블로그 데이터를 안정적으로 수집한다.

## Requirements

### Validated

(None yet — ship to validate)

### Active

**[네이버 쇼핑 — 1차]**
- [ ] SHOP1-01: 사용자가 프롬프트에서 상품명을 입력하면 크롤링을 시작한다
- [ ] SHOP1-02: 검색 결과 페이지를 무한스크롤로 내리며 상품 목록을 수집한다 (기본 10회, config.py 설정 가능)
- [ ] SHOP1-03: 수집 필드: uid(순번), 상품명, page_url, 리뷰수, 가격
- [ ] SHOP1-04: 결과를 `output/naver_shopping/phase1_{키워드}_{날짜}.json`에 저장한다

**[네이버 쇼핑 — 2차]**
- [ ] SHOP2-01: 1차 JSON 파일 경로를 입력받아 각 상품의 page_url을 순회한다
- [ ] SHOP2-02: "상세정보 펼쳐보기" 버튼을 클릭해 전체 상세정보를 펼친다
- [ ] SHOP2-03: 상세정보(글+그림)를 `output/naver_shopping/phase2/details/{uid}.html`로 저장한다 (글자/그림 깨지면 `{uid}.md`로 폴백)
- [ ] SHOP2-04: "리뷰 전체보기" 클릭 후 스크롤 100회로 리뷰를 수집한다 (config.py 설정 가능)
- [ ] SHOP2-05: 리뷰를 `output/naver_shopping/phase2/reviews/{uid}_reviews.json`에 저장한다

**[네이버 블로그 — 1차]**
- [ ] BLOG1-01: 사용자가 프롬프트에서 키워드를 입력하면 크롤링을 시작한다
- [ ] BLOG1-02: naver.com에서 키워드 검색 후 "블로그" 탭을 클릭한다
- [ ] BLOG1-03: 수집 필드: uid(순번), 글쓴이, 광고여부(같은 div에 svg 태그 존재), 글제목, url
- [ ] BLOG1-04: 결과를 `output/naver_blog/phase1_{키워드}_{날짜}.json`에 저장한다

**[네이버 블로그 — 2차]**
- [ ] BLOG2-01: 1차 JSON 파일 경로를 입력받아 각 블로그 url을 순회한다
- [ ] BLOG2-02: 블로그 본문 전체를 `output/naver_blog/phase2/{uid}.html`로 저장한다 (글자/그림 깨지면 `{uid}.md`로 폴백)
- [ ] BLOG2-03: 처리 결과(uid, 저장 경로)를 `output/naver_blog/phase2/index.json`에 기록한다

**[공통]**
- [ ] CMN-01: `config.py`에서 SCROLL_COUNT(기본 10), REVIEW_SCROLL_COUNT(기본 100) 설정 가능
- [ ] CMN-02: 각 크롤러는 스크립트 직접 실행 후 프롬프트에서 입력을 받는다
- [ ] CMN-03: Generator/Evaluator 에이전트 워크플로우로 구현 (CLAUDE.md 준수)
- [ ] CMN-04: Playwright MCP(`mcp__playwright__*`)를 사용해 사람처럼 동작한다

### Out of Scope

- 로그인 기반 크롤링 — 네이버 로그인 세션 관리는 복잡도 과다
- 스케줄러/자동 반복 실행 — 온디맨드 실행으로 충분
- DB 저장 — JSON 파일로 충분, ORM 도입 불필요
- 네이버 쇼핑/블로그 외 다른 사이트 — 현재 범위 외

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
| Playwright MCP 사용 | 사람처럼 동작하는 브라우저 자동화 필요 | — Pending |
| 2차 파일명에 uid 사용 (방안 A) | 파일 이름만으로 어떤 상품/블로그인지 식별 가능 | — Pending |
| 실행 방식: 프롬프트 입력 | 별도 CLI 파서 없이 단순하게 유지 | — Pending |
| uid: 순번(1,2,3...) | 단순하고 파일명으로 쓰기 적합 | — Pending |
| HTML 깨짐 시 MD 폴백 | 렌더링 이슈 있을 때 텍스트+이미지 URL로 안전하게 저장 | — Pending |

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
*Last updated: 2026-05-21 — Phase 5 (네이버 블로그 2차) 완료. 전체 5개 페이즈 모두 완료.*
