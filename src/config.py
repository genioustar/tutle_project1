# 크롤러 공통 상수 — 매직 넘버 금지 원칙에 따라 모든 상수를 여기서 관리

SHOPPING_LIST_SCROLL_COUNT: int = 2      # naver_shopping_list._collect_items()
# 스크롤당 이동 픽셀 — page.mouse.wheel(0, SCROLL_PIXELS) (매직 넘버 금지, CLAUDE.md)
SCROLL_PIXELS: int = 800
REVIEW_TARGET_COUNT: int = 1000       # 상품당 리뷰 수집 상한 (naver_shopping_detail._collect_reviews)
REVIEW_CAPTURE_TIMEOUT_SEC: float = 10.0  # 리뷰 API 첫 응답 캡처 대기 타임아웃
REVIEW_DEDUP_KEY_MAX_LEN: int = 200   # dedup 키 최대 길이 (리뷰 중복 제거용)
SHOPPING_REVIEW_SCROLL_COUNT: int = 60  # 리뷰 무한스크롤 횟수 (20건/스크롤 × 60 ≈ 1200 > 목표 1000)
BLOG_LIST_SCROLL_COUNT: int = 10         # naver_blog_list._scroll_to_bottom()
BLOG_DETAIL_SCROLL_COUNT: int = 5        # naver_blog_detail._scroll_for_lazy_load()

# 딜레이 범위 (초 단위) — human.py 딜레이 함수가 이 범위를 고정값으로 사용
MIN_DELAY_SEC: float = 0.3  # 클릭 딜레이 하한 (300ms)
MAX_DELAY_SEC: float = 5.0  # 항목 이동 딜레이 상한 (5000ms)

# 네이버 크롤링 컨텍스트 설정 — BaseCrawler._create_context()에서 import
USER_AGENT: str = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/147.0.0.0 Safari/537.36"
)
NAVER_LOCALE: str = "ko-KR"
NAVER_TIMEZONE: str = "Asia/Seoul"
# 클릭 딜레이 상한 — MIN_DELAY_SEC(0.3s)~CLICK_DELAY_MAX(0.8s) 범위
CLICK_DELAY_MAX: float = 0.8
# 스크롤 딜레이 하/상한
SCROLL_DELAY_MIN: float = 1.0
SCROLL_DELAY_MAX: float = 2.0
# 항목 이동 딜레이 하한 — 상한은 MAX_DELAY_SEC(5.0s) 사용
MOVE_DELAY_MIN: float = 2.0

# 로그 포맷 — datefmt 미지정 시 asctime이 ',083' 밀리초까지 출력 (CLAUDE.md 로그 규칙)
LOG_FORMAT: str = "[%(asctime)s] %(levelname)-8s %(name)s (%(filename)s:%(lineno)d) - %(message)s"
LOG_LEVEL: str = "INFO"  # 기본 로그 레벨 (basicConfig가 레벨명 문자열 허용)