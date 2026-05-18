from __future__ import annotations

from src.utils.content_validator import is_content_broken


def test_too_short_content():
    assert is_content_broken("") is True
    assert is_content_broken("x" * 199) is True


def test_replacement_char():
    # U+FFFD 대체 문자 포함 시 True
    assert is_content_broken("x" * 200 + "�") is True


def test_insufficient_hangul():
    # 완성형 한글 9자 + 충분한 길이 → True
    assert is_content_broken("가" * 9 + "x" * 200) is True


def test_valid_content():
    # 완성형 한글 10자 이상 + 200자 이상 + 대체문자 없음 → False
    assert is_content_broken("가" * 10 + "x" * 200) is False


def test_jamo_only_not_counted():
    # 자모 단독(ㄱ, ㅏ)은 완성형 한글로 카운트 안 됨 → True
    assert is_content_broken("ㄱ" * 20 + "x" * 200) is True
