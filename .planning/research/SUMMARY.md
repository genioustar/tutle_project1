# Research Summary — product-miner

**Synthesized from:** STACK.md, FEATURES.md, ARCHITECTURE.md, PITFALLS.md
**Date:** 2026-05-17

---

## Recommended Stack

| Component | Library | Version | Confidence |
|-----------|---------|---------|------------|
| 브라우저 자동화 | Playwright MCP (`mcp__playwright__*`) | 로컬 등록됨 | HIGH |
| 데이터 스키마 | pydantic | ≥2.0.0 (기존) | HIGH |
| HTML 파싱 | beautifulsoup4 + lxml | ≥4.12.0 / ≥5.0.0 | HIGH |
| 파일 I/O | Python stdlib (pathlib, json) | 3.11+ | HIGH |

**pyproject.toml에 추가 필요:** `beautifulsoup4>=4.12.0`, `lxml>=5.0.0`

---

## Key Architecture Decisions

1. **Phase1/Phase2 독립 파일 분리** — 같은 클래스에 묶으면 반패턴. `naver_shopping_phase1.py`, `naver_shopping_phase2.py`, `naver_blog_phase1.py`, `naver_blog_phase2.py` 4개 독립 모듈
2. **BaseCrawler는 Phase1 전용** — Phase2는 입출력 타입이 달라 독립 클래스로 구현
3. **Playwright MCP 단일 세션** — MCP 서버 수명 동안 하나의 브라우저 유지. Phase2 루프는 `browser_navigate`로 순차 이동 (새 탭 불필요)
4. **블로그 iframe: navigate 방식** — MCP에 iframe context 전환 도구 없음. `iframe.src` 추출 → `browser_navigate`로 직접 이동
5. **HTML 이미지: URL 참조 방식** — base64 금지 (파일 크기 10-50배 증가). 네이버 CDN은 공개 접근 가능

---

## Table Stakes (구현 시 필수)

- **CSS Modules prefix 매칭**: `[class^="basicList_item"]` — 하드코딩 클래스명은 배포마다 깨짐
- **랜덤 딜레이**: 균일 딜레이 = 즉시 봇 감지. `config.py`에 `MIN_DELAY_SEC`, `MAX_DELAY_SEC` 상수 정의
- **HTML 깨짐 감지 3기준**: 콘텐츠 < 200자 / U+FFFD 존재 / 한글 < 10자 → .md 폴백
- **UTF-8 명시**: 모든 `open()` 호출에 `encoding="utf-8"` 필수
- **Phase2 중간 실패 복구**: 처리 완료 uid 즉시 기록 → 재실행 시 중복 방지

---

## Critical Pitfalls (심각도 순)

| 순위 | 피트폴 | 대응 |
|------|--------|------|
| 1 | `navigator.webdriver` 노출 → 봇 감지 | Phase1 스모크 테스트에서 반드시 검증. MCP에서 패치 불가 시 아키텍처 재검토 |
| 2 | 블로그 iframe 내부 접근 불가 | `browser_evaluate`의 iframe 지원 여부 첫 실행 시 검증. 불가 시 `iframe.src` navigate 방식 사용 |
| 3 | CSS Modules 해시 변경 | prefix 매칭 패턴 사용. 배포 후 셀렉터 깨짐 모니터링 |
| 4 | Rate Limiting (Phase2 URL 순회) | 항목 간 2000~5000ms 랜덤 딜레이 필수 |
| 5 | Phase2 중간 실패 | uid 즉시 append 기록으로 재실행 안전성 확보 |

---

## Open Questions (구현 시 검증 필요)

1. `navigator.webdriver` 패치를 Playwright MCP에서 할 수 있는가? (CRITICAL — 모든 크롤링의 전제)
2. `browser_evaluate`가 iframe 내부 컨텍스트를 지원하는가? (블로그 Phase2 구현 방식 결정)
3. 네이버 쇼핑 "리뷰 전체보기" 클릭 후 모달인지 탭 이동인지?
4. `browser_evaluate`로 반환 가능한 문자열 크기 한계 (대형 상세 페이지 HTML)

---

## Build Order

```
1. src/config.py          — 상수 정의 (의존성 없음)
2. src/models/            — Pydantic 스키마 (config 참조)
3. src/utils/human.py     — 랜덤 딜레이 (config 참조)
4. src/storage/           — 파일 저장 유틸 (models 참조)
5. naver_shopping_phase1  — 셀렉터 첫 검증
6. naver_blog_phase1      — SVG 광고 감지 검증
7. naver_shopping_phase2  — iframe 없음, 상대적으로 단순
8. naver_blog_phase2      — iframe 처리 방식 최종 결정
```
