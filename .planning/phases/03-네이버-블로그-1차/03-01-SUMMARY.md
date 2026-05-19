---
phase: 03-네이버-블로그-1차
plan: "01"
status: complete
key-files:
  created:
    - tests/crawlers/test_phase3_smoke.py
decisions:
  - "Wave 0 DOM 확인으로 A1~A7 가정 7개 중 5개 불일치 확인 — 셀렉터 전면 교체"
  - "is_ad 판별은 SVG 방식 대신 is_ad=False 기본값 사용 (블로그 결과 내 광고 배지 없음)"
  - "A6 페이지네이션 확인 — scroll_to_bottom() 불필요"
---

## Summary

Phase 3 smoke 테스트 스텁 생성 완료, Wave 0 네이버 블로그탭 DOM 확인 완료.
네이버가 SDS(Smart Design System) 컴포넌트로 전환되어 기존 가정(li.bx, .api_txt_lines, .user_info)이 전면 무효화됨.

## Tasks Completed

| Task | Name | Commit | Result |
|------|------|--------|--------|
| 1 | Phase 3 smoke 테스트 스텁 생성 | baf1c9d | tests/crawlers/test_phase3_smoke.py 생성 |
| 2 | Wave 0 DOM 확인 체크포인트 | — | A1~A7 확정 완료 |

## Wave 0 DOM 확인 결과 (A1~A7)

| 가정 ID | 원래 가정 | 확정값 | 일치 여부 |
|---------|-----------|--------|-----------|
| A1 | `li.bx` | `._fe_view_power_content` | 불일치 |
| A2 | `.api_txt_lines` | URL 패턴 기반 추출 | 불일치 |
| A3 | `.user_info .name` | `a[href*="blog.naver.com/username$"]` 패턴 | 불일치 |
| A4 | `.user_info svg` count > 0 | `is_ad=False` 기본값 (블로그 결과 내 광고 배지 없음) | 불일치 |
| A5 | `input#query` | `input#query` ✓ | 일치 |
| A6 | 미확인 | 페이지네이션 (`.btn_next._next`) | 확인 |
| A7 | `a[href*="where=blog"]` | `a.tab[href*="ssc=tab.blog.all"]` / `role="tab" name="블로그"` | 불일치 |

## Wave 2 구현자용 확정 셀렉터 코드

```python
# 셀렉터 상수 — Wave 0 DOM 확인 확정값
SEARCH_INPUT_SELECTOR: str = "input#query"                  # A5 확인
BLOG_TAB_SELECTOR: str = 'a.tab[href*="ssc=tab.blog.all"]' # A7 (CSS 폴백)
# A7 Playwright 권장: page.get_by_role("tab", name="블로그").first
BLOG_CARD_SELECTOR: str = "._fe_view_power_content"         # A1 (내부 클래스)
# A2 제목: URL 패턴 기반 — re.compile(r"blog\.naver\.com/\w+/\d+") 매칭 링크 중 텍스트 있는 첫 번째
# A3 작성자: a[href] 중 re.compile(r"blog\.naver\.com/\w+$") 매칭 + 텍스트 있는 것
# A4 광고: is_ad = False (블로그 결과 내 인라인 광고 배지 없음)
# A6: 페이지네이션 — _scroll_to_bottom() 불필요
```

## 구현 지침 (Wave 2 -> 03-02)

1. **BLOG_CARD_SELECTOR**: `._fe_view_power_content` 사용. 단 이 클래스는 내부용이므로 네이버 업데이트 시 변경 가능성 있음.
2. **제목 추출**: `card.locator('a').filter(...)` 대신 JavaScript URL 패턴 매칭 사용
   ```python
   all_links = await card.locator('a').all()
   for link in all_links:
       href = await link.get_attribute('href') or ''
       text = (await link.inner_text()).strip()
       if re.match(r'https://blog\.naver\.com/\w+/\d+', href) and len(text) > 5:
           title = text
           url = href
           break
   ```
3. **작성자 추출**: href가 `/blog\.naver\.com\/\w+$/` 패턴 + 텍스트 있는 링크
4. **광고 판별**: `is_ad = False` (현재 DOM에서 판별 불가)
5. **스크롤 불필요**: 페이지네이션 방식이므로 `_scroll_to_bottom()` 메서드 포함하지 말 것

## Self-Check

- [x] tests/crawlers/test_phase3_smoke.py 생성 완료
- [x] A1~A7 모두 확인됨
- [x] Wave 2 구현자용 확정 셀렉터 기록됨
- [x] SUPERSEDED 결정 없음 (기존 RESEARCH.md 가정값은 모두 이 SUMMARY로 대체)
