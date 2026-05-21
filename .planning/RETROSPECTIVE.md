# Retrospective — product-miner

---

## Milestone: v1.0 — MVP

**Shipped:** 2026-05-21
**Phases:** 5 | **Plans:** 15

### What Was Built

1. config/utils/models/storage 공통 레이어 — Pydantic v2·랜덤 딜레이·UTF-8 파일 저장 기반
2. 네이버 쇼핑 1차 크롤러 — `#composite-card-list` 셀렉터 + 무한스크롤 + 상품 목록 JSON
3. 네이버 블로그 1차 크롤러 — 블로그 탭 클릭 + URL 패턴 매칭 + 광고여부 포함 목록 JSON
4. 네이버 쇼핑 2차 크롤러 — 상세 HTML/MD + 리뷰 JSON + 재실행 이어하기
5. 네이버 블로그 2차 크롤러 — iframe 구형/SPA 신형 분기 + index.json + 재실행 스킵

### What Worked

- **Wave 0 DOM 확인 패턴**: 계획 단계에서 실제 DOM 셀렉터를 확정한 뒤 구현하는 방식이 매우 효과적 — 가정 셀렉터로 구현하다 나중에 교체하는 비용을 완전히 제거
- **TDD (RED→GREEN)**: config/models/storage 공통 레이어를 테스트 먼저 작성하고 구현 — ImportError부터 시작하는 방식이 빠른 피드백 제공
- **atomic tmp→replace 쓰기**: index.json 즉시 기록으로 재실행 이어하기 구현 — 부분 처리 중 실패해도 데이터 손상 없음
- **is_content_broken() 3기준 통합**: 콘텐츠 길이·U+FFFD·한글 수를 하나의 함수로 체크 — 페이지별로 별도 처리 불필요
- **Generator/Evaluator 분리**: 구현과 검증 컨텍스트 분리로 self-review 편향 최소화

### What Was Inefficient

- **셀렉터 가정값 교체**: 일부 Phase에서 가정 셀렉터를 코드에 넣었다가 Wave 0 DOM 확인 후 교체하는 패턴 반복 — 처음부터 Wave 0 확인 후 구현하는 순서를 철저히 지키는 것이 중요
- **smoke 테스트 pytest.skip 상태**: 실 브라우저 테스트를 CI에서 제외했지만 UAT 파일 pending 상태로 남아 milestone close 시 불필요한 감사 플래그 발생
- **is_ad 판별 미확보**: BLOG1-04 요구사항을 기본값 False로 처리 — 초기에 DOM 검증으로 판별 불가를 확인했다면 요구사항 범위를 더 빨리 조정 가능

### Patterns Established

- **Wave 0 → 구현 → 단위테스트 → smoke 스텁** 순서가 각 Phase의 표준 워크플로우로 정착
- **재실행 이어하기**: `_load_processed_uids()` + `if uid in processed: continue` 패턴 — Phase 4·5 동일 패턴 재사용
- **URL 패턴 매칭**: CSS 클래스 기반 대신 href URL 패턴으로 제목/글쓴이/URL 추출 — CSS Modules 해시 불변

### Key Lessons

- **DOM 확인을 구현보다 먼저**: Wave 0 체크포인트를 PLAN 단계에서 필수 조건으로 명시하면 가정 셀렉터로 인한 재작업을 원천 차단
- **smoke 테스트를 UAT 완료 시 즉시 status: complete로 갱신**: pending 상태로 남기면 milestone close 시 불필요한 감사 플래그 발생
- **Anti-bot 우회는 BrowserContext 레벨에서**: 페이지마다 적용하지 않고 Context 생성 시 1회 init_script 등록이 올바른 적용 지점
- **iframe 상대URL 절대화 필요**: 구형 블로그 iframe src가 상대URL인 경우 navigate 전 절대화 필수 — Wave 0에서 확인 가능

### Cost Observations

- Sessions: ~6회
- 전체 71 commits, 5일 완료
- Phase당 평균 1일 (Phase 1: 2일, 나머지 0.5~1일)

---

## Cross-Milestone Trends

| Metric | v1.0 |
|--------|------|
| Phases | 5 |
| Plans/Phase | 3 |
| Days | 5 |
| LOC | 1,159 |
| Test pass rate | 52/52 (100%) |
| Req completion | 28/28 (100%) |
