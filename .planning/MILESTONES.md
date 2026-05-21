# Milestones — product-miner

## v1.0 MVP — ✅ SHIPPED 2026-05-21

**Phases:** 1-5 | **Plans:** 15 | **Requirements:** 28/28

**Delivered:** Playwright MCP 기반 네이버 쇼핑·블로그 4종 크롤러 (1차 목록 + 2차 상세) 완전 구현

### Key Accomplishments

1. config/utils/models/storage 공통 레이어 — Pydantic v2·랜덤 딜레이·UTF-8 파일 저장 기반 구축
2. 네이버 쇼핑 1차 — `#composite-card-list` 셀렉터 + 무한스크롤로 상품 목록 JSON 저장
3. 네이버 블로그 1차 — 블로그 탭 클릭 + URL 패턴 매칭으로 글 목록(광고여부 포함) JSON 저장
4. 네이버 쇼핑 2차 — 상세 HTML/MD 저장·리뷰 수집·재실행 이어하기(index.json 즉시 기록) 구현
5. 네이버 블로그 2차 — iframe 구형/SPA 신형 분기 + 5개 필드 index.json append·재실행 스킵 구현

### Stats

- Python 코드: 34개 파일, 1,159 LOC
- 단위 테스트: 52개 PASS
- git commits: 71개
- Timeline: 2026-05-16 → 2026-05-21 (5일)

### Archive

- Roadmap: `.planning/milestones/v1.0-ROADMAP.md`
- Requirements: `.planning/milestones/v1.0-REQUIREMENTS.md`
