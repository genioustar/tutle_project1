"""로깅 공통 설정 — 엔트리포인트에서 setup_logging()을 1회 호출한다."""
import logging

from src.config import LOG_FORMAT, LOG_LEVEL


def setup_logging(level: str = LOG_LEVEL) -> None:
    logging.basicConfig(level=level, format=LOG_FORMAT)
