"""_parse_price_text 버그 픽스 검증 테스트 (Phase 4 Task 1 — TDD RED).

배송비가 price로 잘못 파싱되는 버그를 재현하는 테스트.
'배송' 키워드가 포함된 라인을 제외하는 로직이 추가된 후 통과해야 한다.
"""
from __future__ import annotations

import pytest

from src.crawlers.naver_shopping_phase1 import _parse_price_text


def test_parse_price_no_shipping() -> None:
    """배송비 없는 단순 가격 — 변경 전후 동일하게 동작해야 함."""
    assert _parse_price_text("21,900") == (21900, None, None)


def test_parse_price_with_discount() -> None:
    """할인가 포함 텍스트 — 변경 전후 동일하게 동작해야 함."""
    assert _parse_price_text(
        "할인 전 판매가\n27,900원\n21%\n할인\n21,900"
    ) == (21900, 27900, 21)


def test_parse_price_with_shipping_label() -> None:
    """배송비 레이블 포함 텍스트 — '배송' 키워드 라인을 제외해야 함.

    버그: 현재 구현은 2500을 price로 반환함.
    픽스 후: 79900을 price로 반환해야 함.
    """
    assert _parse_price_text("79,900원\n2,500원 배송") == (79900, None, None)


def test_parse_price_with_shipping_won_suffix() -> None:
    """'배송비 X원' 형태의 배송비 포함 텍스트 — 배송 키워드 라인 제외."""
    assert _parse_price_text("79,900원\n배송비 2,500") == (79900, None, None)


def test_parse_price_discount_with_shipping() -> None:
    """할인가 + 배송비 동시 포함 텍스트 — 배송 라인 제외 후 정상 파싱."""
    assert _parse_price_text(
        "27,900원\n21%\n할인\n21,900\n2,500원 배송"
    ) == (21900, 27900, 21)
