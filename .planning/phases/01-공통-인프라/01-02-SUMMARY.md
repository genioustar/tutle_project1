---
phase: "01"
plan: "02"
subsystem: "공통 인프라"
tags: [config, utils, models, storage, pydantic, tdd]
dependency_graph:
  requires: []
  provides:
    - src/config.py
    - src/utils/human.py
    - src/utils/content_validator.py
    - src/models/shopping.py
    - src/models/blog.py
    - src/storage/file_writer.py
  affects:
    - "Phase 2~5 모든 크롤러 (config import, human delay, 모델 사용, 파일 저장)"
tech_stack:
  added:
    - "pydantic>=2.0.0 (Pydantic v2 BaseModel, field_validator)"
    - "playwright>=1.59.0 (Chromium 바이너리 포함)"
    - "pytest>=8.0.0, pytest-asyncio>=0.23.0"
  patterns:
    - "TDD: RED(ImportError) → GREEN(전체 통과)"
    - "field_validator(mode='before') @classmethod 한국어 숫자 파싱"
    - "pathlib.Path.mkdir(parents=True, exist_ok=True) 자동 디렉토리 생성"
key_files:
  created:
    - src/config.py
    - src/utils/human.py
    - src/utils/content_validator.py
    - src/utils/__init__.py
    - src/models/shopping.py
    - src/models/blog.py
    - src/models/__init__.py
    - src/storage/file_writer.py
    - src/storage/__init__.py
    - tests/test_config.py
    - tests/test_human.py
    - tests/test_content_validator.py
    - tests/test_models.py
    - tests/test_file_writer.py
  modified:
    - ARCHITECTURE.md
    - history.md
decisions:
  - "ShoppingItem.parse_korean_number: re.sub(r'[^\\d]','',value)로 숫자 추출, 빈 결과는 0 처리 (T-01-01 mitigate)"
  - "is_content_broken 3가지 기준: 길이<200 OR U+FFFD OR 완성형한글<10 (자모 단독 미포함)"
  - "uid 순번 부여는 모델 외부(Phase 2 크롤러 enumerate(start=1))에서 처리, 모델은 단순 int 저장"
metrics:
  duration: "약 4분"
  completed_date: "2026-05-18"
  tasks_completed: 3
  files_created: 14
  tests_passed: 28
---

# Phase 1 Plan 02: 공통 인프라 핵심 레이어 구현 Summary

**One-liner:** Pydantic v2 모델 + 딜레이 유틸 + 콘텐츠 검증기 + 파일 저장 어댑터를 TDD(28개 테스트 전체 통과)로 구현해 Phase 2~5 크롤러 공유 기반 레이어 확립

---

## 완료된 태스크

| Task | 이름 | 커밋 | 핵심 파일 |
|------|------|------|-----------|
| 0 | 의존성 설치 및 환경 검증 | 7797783 | pyproject.toml, .venv (gitignore) |
| 1 | config.py + utils 3개 파일 구현 | f781158 | src/config.py, src/utils/human.py, src/utils/content_validator.py |
| 2 | Pydantic v2 모델 + 파일 저장 어댑터 구현 | e19cf04 | src/models/shopping.py, src/models/blog.py, src/storage/file_writer.py |

---

## 구현 결과

### src/config.py
7개 공통 상수 정의:
- `SCROLL_COUNT = 10`, `REVIEW_SCROLL_COUNT = 100`
- `MIN_DELAY_SEC = 0.3`, `MAX_DELAY_SEC = 5.0`
- `USER_AGENT` (Chrome/Windows), `NAVER_LOCALE = "ko-KR"`, `NAVER_TIMEZONE = "Asia/Seoul"`

### src/utils/human.py
- `click_delay()` → 0.3~0.8초
- `scroll_delay()` → 0.8~2.0초
- `move_delay()` → 2.0~5.0초

### src/utils/content_validator.py
- `is_content_broken(html)` — 3가지 깨짐 기준: 길이<200 / U+FFFD 존재 / 완성형 한글<10자

### src/models/shopping.py
- `ShoppingItem(BaseModel)`: uid, product_name, page_url, review_count, price
- `parse_korean_number` validator: `"12,900원"` → 12900

### src/models/blog.py
- `BlogPost(BaseModel)`: uid, author, is_ad, title, url

### src/storage/file_writer.py
- `write_json`, `write_html`, `write_md`: encoding="utf-8", 자동 디렉토리 생성

---

## TDD 게이트 준수

| 게이트 | 커밋 | 설명 |
|--------|------|------|
| RED (Task 1) | f781158 이전 확인 | ImportError: No module named 'src.config' 등 3개 오류 |
| GREEN (Task 1) | f781158 | 15개 테스트 전체 통과 |
| RED (Task 2) | e19cf04 이전 확인 | ImportError: No module named 'src.models.blog' 등 2개 오류 |
| GREEN (Task 2) | e19cf04 | 28개 테스트 전체 통과 |

---

## Deviations from Plan

None — 플랜 그대로 실행됨.

---

## Known Stubs

없음. 모든 함수가 실제 구현을 포함하며 테스트로 검증됨.

---

## Threat Flags

없음. 신규 네트워크 엔드포인트, 인증 경로, 파일 접근 패턴이 추가되지 않음.
T-01-01(ShoppingItem 입력 파싱) 위협은 `re.sub(r"[^\d]", "", value)`로 완화됨.

---

## Self-Check: PASSED

파일 존재 확인:
- src/config.py: FOUND
- src/utils/human.py: FOUND
- src/utils/content_validator.py: FOUND
- src/models/shopping.py: FOUND
- src/models/blog.py: FOUND
- src/storage/file_writer.py: FOUND
- tests/test_config.py: FOUND
- tests/test_human.py: FOUND
- tests/test_content_validator.py: FOUND
- tests/test_models.py: FOUND
- tests/test_file_writer.py: FOUND

커밋 존재 확인:
- 7797783 (Task 0): FOUND
- f781158 (Task 1): FOUND
- e19cf04 (Task 2): FOUND

테스트 결과: 28 passed, 0 failed
