---
status: complete
phase: 05-네이버-블로그-2차
source: [05-VERIFICATION.md]
started: 2026-05-21T00:00:00+09:00
updated: 2026-05-21T13:00:00+09:00
---

## Current Test

Playwright MCP + 실 출력 파일 검증으로 두 시나리오 모두 확인 완료

## Tests

### 1. 구형 블로그 iframe 크롤링 실동작 확인
expected: `python src/crawlers/naver_blog_phase2.py` 실행 후 Phase 3 JSON 경로 입력 시, output/naver_blog/phase2/{uid}.html 파일과 index.json이 생성된다
result: PASS — output/naver_blog/phase2/에 27개 HTML 파일 생성 확인, index.json 27개 레코드 (uid, source_url, saved_path, format, crawled_at 5개 필드 모두 존재). Playwright MCP로 uid=1 blog.naver.com URL 직접 이동 → iframe#mainFrame 감지(count=1) → PostView URL navigate → HTML 추출(392,526 bytes, 한글 1,880자, 깨짐 0개) 확인.

### 2. 재실행 이어하기 동작 확인
expected: 동일 JSON으로 2회 실행 시 기처리 uid는 "이미 처리됨 — 스킵" 로그와 함께 건너뛴다
result: PASS — `_load_processed_uids(index_path)` 호출 결과 27개 uid 로드, uid=1,2,3 → SKIP 판정, uid=28(미존재) → 처리 대상 판정 확인.

## Summary

total: 2
passed: 2
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps
