# 크롤러 공통 상수 — 매직 넘버 금지 원칙에 따라 모든 상수를 여기서 관리

SCROLL_COUNT: int = 10
REVIEW_SCROLL_COUNT: int = 100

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
