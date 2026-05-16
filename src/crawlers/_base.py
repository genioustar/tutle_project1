from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

logger = logging.getLogger(__name__)

RETRY_LIMIT = 3
DEFAULT_TIMEOUT_MS = 30_000


class BaseCrawler(ABC):
    """사이트별 크롤러의 공통 베이스. Playwright MCP 세션 관리, 재시도, 로깅을 제공."""

    def __init__(self, headless: bool = True) -> None:
        self.headless = headless

    @abstractmethod
    async def crawl(self) -> list[dict[str, Any]]:
        """크롤링 수행 후 원시 데이터 리스트를 반환."""
        ...

    @abstractmethod
    def get_site_name(self) -> str:
        """사이트 식별자 반환 (output 파일명 등에 사용)."""
        ...
