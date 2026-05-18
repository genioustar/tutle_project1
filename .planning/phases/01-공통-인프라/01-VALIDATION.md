---
phase: 1
slug: 공통-인프라
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-05-17
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest + pytest-asyncio |
| **Config file** | `pyproject.toml` (`asyncio_mode = "auto"`, `testpaths = ["tests"]`) |
| **Quick run command** | `python -m pytest tests/ -v -x --ignore=tests/crawlers` |
| **Full suite command** | `python -m pytest tests/ -v` |
| **Estimated runtime** | ~10초 (unit) / ~60초+ (smoke 포함 전체) |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/ -v -x --ignore=tests/crawlers` (smoke 제외)
- **After every plan wave:** Run `python -m pytest tests/ -v` (smoke 포함 전체)
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds (unit), 60 seconds (smoke)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 1-P2-01 | 02 | 1 | CMN-01 | — | N/A | unit | `pytest tests/test_config.py -x` | ❌ W0 | ⬜ pending |
| 1-P2-02 | 02 | 1 | CMN-03 | — | N/A | unit | `pytest tests/test_human.py -x` | ❌ W0 | ⬜ pending |
| 1-P2-03 | 02 | 1 | CMN-01 | — | N/A | unit | `pytest tests/test_content_validator.py -x` | ❌ W0 | ⬜ pending |
| 1-P2-04 | 02 | 1 | CMN-06 | — | ValidationError on invalid data | unit | `pytest tests/test_models.py -x` | ❌ W0 | ⬜ pending |
| 1-P2-05 | 02 | 1 | CMN-05 | — | N/A | unit | `pytest tests/test_file_writer.py -x` | ❌ W0 | ⬜ pending |
| 1-P3-01 | 03 | 2 | CMN-02 | — | N/A | unit | `pytest tests/test_base_crawler.py -x` | ❌ W0 | ⬜ pending |
| 1-P4-01 | 04 | 3 | CMN-02 | — | N/A | smoke | `pytest tests/crawlers/test_phase1_smoke.py -x -s` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_config.py` — CMN-01 상수 값 검증 (SCROLL_COUNT=10, REVIEW_SCROLL_COUNT=100, MIN/MAX_DELAY_SEC 타입 및 범위)
- [ ] `tests/test_human.py` — CMN-03 딜레이 범위 검증 (100회 샘플링: click 300~800ms, scroll 800~2000ms, move 2000~5000ms)
- [ ] `tests/test_content_validator.py` — 깨짐 3가지 케이스 (콘텐츠 < 200자, U+FFFD 존재, 한글 < 10자)
- [ ] `tests/test_models.py` — CMN-06 Pydantic v2 ValidationError 케이스 (URL 없음, 음수 가격, 타입 불일치) + 정상 파싱 ("12,900원" → 12900)
- [ ] `tests/test_file_writer.py` — CMN-05 encoding="utf-8" 확인, mkdir(parents=True) 자동 생성
- [ ] `tests/test_base_crawler.py` — _create_context() 호출 시 locale/timezone/UA 설정 확인 (mock playwright)
- [ ] `tests/crawlers/test_phase1_smoke.py` — 실제 브라우저 + shopping.naver.com 접근, navigator.webdriver === undefined 확인
- [ ] `pip install -e ".[dev]" && playwright install chromium` — Wave 0에서 의존성 설치 필수

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| CAPTCHA/차단 없이 네이버 쇼핑 검색 결과 렌더링 | ROADMAP SC1 | 실제 네트워크 + 브라우저 시각 확인 필요 | `python src/crawlers/naver_shopping_phase1.py` → "에어팟" 입력 → 브라우저 화면에서 쇼핑 결과 확인 |
| 한국어 UA + ko-KR locale 적용 확인 | ROADMAP SC1 | 브라우저 DevTools 수동 확인 | Network 탭에서 Request Headers의 User-Agent, Accept-Language 확인 |

---

## Key Test Patterns

### Pydantic ValidationError 테스트
```python
import pytest
from pydantic import ValidationError
from src.models.shopping import ShoppingItem

def test_shopping_item_price_parsing():
    item = ShoppingItem(uid=1, product_name="테스트", page_url="https://example.com", review_count="1,234개", price="12,900원")
    assert item.price == 12900
    assert item.review_count == 1234

def test_shopping_item_missing_url():
    with pytest.raises(ValidationError):
        ShoppingItem(uid=1, product_name="테스트", page_url="", review_count=0, price=0)
```

### webdriver 패치 검증 (smoke test)
```python
async def test_webdriver_patch():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        crawler = NaverShoppingPhase1Crawler()
        context = await crawler._create_context(browser)
        page = await context.new_page()
        await page.goto("https://shopping.naver.com/")
        webdriver_value = await page.evaluate("() => navigator.webdriver")
        assert webdriver_value is None, f"webdriver 패치 실패: {webdriver_value}"
        await browser.close()
```

### human.py 딜레이 범위 검증
```python
import pytest
from src.utils.human import click_delay, scroll_delay, move_delay

def test_click_delay_range():
    samples = [click_delay() for _ in range(100)]
    assert all(0.3 <= s <= 0.8 for s in samples)

def test_scroll_delay_range():
    samples = [scroll_delay() for _ in range(100)]
    assert all(0.8 <= s <= 2.0 for s in samples)

def test_move_delay_range():
    samples = [move_delay() for _ in range(100)]
    assert all(2.0 <= s <= 5.0 for s in samples)
```

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s (unit) / < 60s (smoke)
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
