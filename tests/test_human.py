from __future__ import annotations

from src.utils.human import click_delay, move_delay, scroll_delay


def test_click_delay_range():
    samples = [click_delay() for _ in range(100)]
    assert all(isinstance(s, float) for s in samples)
    assert all(0.3 <= s <= 0.8 for s in samples)


def test_scroll_delay_range():
    samples = [scroll_delay() for _ in range(100)]
    assert all(isinstance(s, float) for s in samples)
    assert all(0.8 <= s <= 2.0 for s in samples)


def test_move_delay_range():
    samples = [move_delay() for _ in range(100)]
    assert all(isinstance(s, float) for s in samples)
    assert all(2.0 <= s <= 5.0 for s in samples)
