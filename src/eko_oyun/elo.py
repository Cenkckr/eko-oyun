"""Eko Oyun — Elo puanlama yardımcıları."""

from __future__ import annotations


def expected_score(rating_a: float, rating_b: float) -> float:
    """A oyuncusunun B karşısındaki beklenen Elo skorunu döner."""
    return float(1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0)))


def update_elo(
    rating_a: float,
    rating_b: float,
    score_a: float,
    k_factor: float = 32.0,
) -> tuple[float, float]:
    """İki oyuncu için sıfır-toplamlı Elo güncellemesi yapar.

    score_a: 1.0 (A galibiyet), 0.5 (beraberlik), 0.0 (B galibiyet).
    """
    exp_a = expected_score(rating_a, rating_b)
    exp_b = 1.0 - exp_a
    score_b = 1.0 - score_a
    new_a = rating_a + k_factor * (score_a - exp_a)
    new_b = rating_b + k_factor * (score_b - exp_b)
    return new_a, new_b
