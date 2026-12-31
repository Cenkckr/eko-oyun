"""Eko Oyun — Konfigürasyon sabitleri ve doğrulama kuralları."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class GameConfig:
    """Kaynak ticaretli IPD ekonomi maçı parametreleri."""

    rounds_per_match: int = 20
    initial_gold: float = 100.0
    initial_energy: int = 10
    initial_data: int = 10
    valuation_sum: float = 20.0
    valuation_choices: tuple[float, ...] = (6.0, 7.5, 9.0, 10.0, 11.0, 12.5, 14.0)
    base_market_price: float = 10.0
    min_price: float = 4.0
    max_price: float = 20.0
    market_min_price: float = 7.0
    market_max_price: float = 13.0
    market_mean_reversion: float = 0.35
    market_shock_range: float = 1.2
    max_trade_qty: int = 3
    payoff_mutual_coop: float = 8.0
    payoff_temptation: float = 15.0
    payoff_sucker: float = -4.0
    payoff_mutual_defect: float = -3.0
    trade_exploit_surcharge: float = 2.0
    violation_penalty: float = 10.0
    tie_epsilon: float = 1e-6

    # Faz 1: Sezon içi İtibar (Reputation) sistemi
    reputation_enabled: bool = True
    initial_reputation: float = 0.65
    reputation_ema_alpha: float = 0.35
    reputation_tax_threshold: float = 0.45
    reputation_tax_max: float = 1.5

    # Faz 1: Periyodik Üretim / Uzmanlaşma bonusu
    production_enabled: bool = True
    production_interval: int = 5
    production_bonus: float = 16.0

    # Faz 1: Deterministik Makro Piyasa Şokları
    market_shocks_enabled: bool = True
    market_shock_prob: float = 0.20
    shock_price_delta: float = 2.5
    shock_trade_bonus: float = 1.5

    def __post_init__(self) -> None:
        r = self.payoff_mutual_coop
        t = self.payoff_temptation
        p = self.payoff_mutual_defect
        s = self.payoff_sucker
        if not (t > r > p > s):
            raise ValueError(
                f"IPD ödeme sıralaması geçersiz: T({t}) > R({r}) > P({p}) > S({s}) olmalı."
            )
        if not (2 * r > t + s):
            raise ValueError(
                f"IPD işbirliği verimliliği geçersiz: 2R({2 * r}) > T+S({t + s}) olmalı."
            )
        if self.rounds_per_match < 1:
            raise ValueError("rounds_per_match en az 1 olmalı.")
        if self.min_price >= self.max_price:
            raise ValueError("min_price, max_price değerinden küçük olmalı.")
        if self.max_trade_qty < 1:
            raise ValueError("max_trade_qty en az 1 olmalı.")
        if not (0.0 <= self.initial_reputation <= 1.0):
            raise ValueError("initial_reputation [0, 1] aralığında olmalı.")
        if not (0.0 <= self.reputation_ema_alpha <= 1.0):
            raise ValueError("reputation_ema_alpha [0, 1] aralığında olmalı.")
        if self.production_interval < 1:
            raise ValueError("production_interval en az 1 olmalı.")
        if not (0.0 <= self.market_shock_prob <= 1.0):
            raise ValueError("market_shock_prob [0, 1] aralığında olmalı.")


@dataclass(frozen=True)
class TournamentConfig:
    """Turnuva formatı ve Elo hesaplama parametreleri."""

    format: Literal["round_robin", "swiss"] = "round_robin"
    double_round_robin: bool = True
    swiss_rounds: int = 5
    elo_k_factor: float = 32.0
    initial_elo: float = 1500.0

    def __post_init__(self) -> None:
        if self.format not in ("round_robin", "swiss"):
            raise ValueError(f"Desteklenmeyen turnuva formatı: {self.format}")
        if self.swiss_rounds < 1:
            raise ValueError("swiss_rounds en az 1 olmalı.")
        if self.elo_k_factor <= 0:
            raise ValueError("elo_k_factor pozitif olmalı.")


@dataclass(frozen=True)
class EvolutionConfig:
    """Sezonluk hibrit eleme ve evrim parametreleri."""

    seasons: int = 5
    evolvable_count: int = 6
    eliminate_count: int = 3
    mutation_rate: float = 0.35
    mutation_sigma: float = 0.15
    seed: int = 42
    include_advanced_agents: bool = False
    evo_mode: Literal["genome", "neuro", "mixed"] = "genome"

    def __post_init__(self) -> None:
        if self.seasons < 1:
            raise ValueError("seasons en az 1 olmalı.")
        if self.evolvable_count < 2:
            raise ValueError("evolvable_count en az 2 olmalı.")
        if not (0 <= self.eliminate_count < self.evolvable_count):
            raise ValueError("eliminate_count 0 <= k < evolvable_count aralığında olmalı.")
        if not (0.0 <= self.mutation_rate <= 1.0):
            raise ValueError("mutation_rate [0, 1] aralığında olmalı.")
        if self.mutation_sigma < 0.0:
            raise ValueError("mutation_sigma negatif olamaz.")
        if self.evo_mode not in ("genome", "neuro", "mixed"):
            raise ValueError(f"Desteklenmeyen evo_mode: {self.evo_mode}")
