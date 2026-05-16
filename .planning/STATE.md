# STATE — product-miner

## Project Reference

**Core Value**: Playwright MCP로 사람처럼 동작해 anti-bot 차단 없이 네이버 쇼핑·블로그 데이터를 안정적으로 수집한다
**Current Focus**: Phase 1 — 공통 인프라 구축 + Playwright MCP 스모크 테스트

---

## Current Position

| Field | Value |
|-------|-------|
| Phase | 1 — 공통 인프라 |
| Plan | TBD (Phase 1 플래닝 전) |
| Status | Not started |
| Blocker | 없음 |

**Progress Bar (Phases):**
```
[1: 공통 인프라   ] [ ] Not started
[2: 쇼핑 1차      ] [ ] Not started
[3: 블로그 1차    ] [ ] Not started
[4: 쇼핑 2차      ] [ ] Not started
[5: 블로그 2차    ] [ ] Not started
```

---

## Performance Metrics

| Metric | Value |
|--------|-------|
| Phases total | 5 |
| Phases complete | 0 |
| Requirements total | 28 |
| Requirements done | 0 |
| Session count | 0 |

---

## Accumulated Context

### Key Decisions (Confirmed)
- uid 방안 A: 순번(1, 2, 3...) — 파일명 식별과 Phase1→Phase2 참조에 단순·명확
- 실행 방식: `input()` 프롬프트 — argparse/click 없이 단순 유지
- 파일 저장 방식: HTML 우선, 깨짐 감지 시 MD 폴백 (콘텐츠 < 200자 / U+FFFD 존재 / 한글 < 10자)
- Phase2 독립 클래스: `BaseCrawler` 상속 안 함 — 입출력 타입이 다름
- CSS 셀렉터 전략: `[class^="prefix"]` / `[class*="keyword"]` prefix/contains 패턴 (CSS Modules 해시 대응)

### Critical Open Questions (Phase 1에서 검증 필수)
- `navigator.webdriver` 패치: Playwright MCP에서 `add_init_script` 또는 `browser_run_code`로 navigate 이전 주입 가능한지 실제 확인 필요
- MCP iframe 자동 감지: `browser_get_content`가 `iframe#mainFrame` 내부를 포함하는지 — MEDIUM 불확실성 (Phase 5 시작 전 확인)

### Pitfalls to Watch
- Pitfall 1: `navigator.webdriver` 노출 → 검색 결과 0개 또는 CAPTCHA 리디렉션
- Pitfall 5: 블로그 iframe 내부 접근 실패 → Phase 5에서 `frame_locator("#mainFrame")` 검증
- Pitfall 6: "상세정보 펼쳐보기" 버튼 부재 → Optional 처리 필수
- Pitfall 16: Phase 2 중간 실패 → 즉시 index.json 기록으로 재실행 이어하기 (SHOP2-07, BLOG2-05)

### Implementation Conventions
- 모든 파일 저장: `encoding="utf-8"` 필수 (CMN-05)
- 모든 딜레이: `src/utils/human.py` 함수 경유 — 매직 넘버 금지 (CMN-03)
- 스크롤 횟수 등 상수: `src/config.py` 단일 관리 (CMN-01)
- 데이터 스키마: `src/models/` Pydantic v2 모델 검증 필수 (CMN-06)
- 구현 워크플로우: Generator/Evaluator 에이전트 분리 (CLAUDE.md 준수)
- ARCHITECTURE.md: 파일 추가·삭제·시그니처 변경 시 동일 커밋에서 갱신

### TODOs Before Phase 1
- [ ] Phase 1 플랜 수립 (`/gsd-plan-phase 1`)
- [ ] Generator/Evaluator 에이전트 확인 (`.claude/agents/` 이미 존재)

---

## Session Continuity

**Last session**: 2026-05-17 — 로드맵 초기 생성
**Next session start**: Phase 1 플래닝 → `src/config.py`, `src/models/`, `src/utils/human.py`, `src/storage/file_writer.py`, `src/utils/content_validator.py` 구현 순서로 진행

---

*Last updated: 2026-05-17*
