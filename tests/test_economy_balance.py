"""Faz 1 testleri: İtibar sistemi, üretim bonusu ve makro piyasa şokları."""

from __future__ import annotations

import random

import pytest

from eko_oyun.agents import BayesianMerchant, FairTrader
from eko_oyun.config import GameConfig
from eko_oyun.desktop.api import DesktopApi
from eko_oyun.engine import (
    MatchEngine,
    apply_market_event_price,
    compute_production_bonus,
    compute_reputation_tax,
    resolve_round_step,
)
from eko_oyun.models import (
    AgentAction,
    MarketEvent,
    PlayerState,
    Resource,
    RoundObservation,
    Stance,
    TradeOrder,
    TradeSide,
)


def test_reputation_tax_applies_below_threshold_only() -> None:
    cfg = GameConfig(reputation_enabled=True, reputation_tax_threshold=0.45, reputation_tax_max=1.5)
    assert compute_reputation_tax(0.80, cfg) == 0.0
    assert compute_reputation_tax(0.45, cfg) == 0.0
    assert compute_reputation_tax(0.0, cfg) == pytest.approx(1.5)
    assert 0.0 < compute_reputation_tax(0.225, cfg) < 1.5


def test_production_bonus_rewards_specialist_accumulation() -> None:
    cfg = GameConfig(production_enabled=True, production_interval=5, production_bonus=16.0)
    # Enerji uzmanı, +4 stok fazlası -> tam bonus
    spec_high = PlayerState("a", gold=100.0, energy=14, data=6, v_energy=14.0, v_data=6.0)
    assert compute_production_bonus(spec_high, traded_recently=True, config=cfg) == pytest.approx(16.0)

    # Stok artırmamış -> 0
    spec_zero = PlayerState("b", gold=100.0, energy=10, data=10, v_energy=14.0, v_data=6.0)
    assert compute_production_bonus(spec_zero, traded_recently=False, config=cfg) == 0.0

    # Dengeli değerleme: ticaret yaptıysa kısmi bonus
    balanced = PlayerState("c", gold=100.0, energy=10, data=10, v_energy=10.0, v_data=10.0)
    assert compute_production_bonus(balanced, traded_recently=True, config=cfg) == pytest.approx(9.6)
    assert compute_production_bonus(balanced, traded_recently=False, config=cfg) == 0.0


def test_market_event_price_and_tariff_surge_mechanics() -> None:
    cfg = GameConfig(
        reputation_enabled=True,
        production_enabled=True,
        market_shocks_enabled=True,
        shock_price_delta=2.5,
        shock_trade_bonus=1.5,
    )
    assert apply_market_event_price(10.0, Resource.ENERGY, MarketEvent.ENERGY_CRISIS, cfg) == 12.5
    assert apply_market_event_price(10.0, Resource.DATA, MarketEvent.ENERGY_CRISIS, cfg) == 10.0

    a = PlayerState("a", gold=100.0, energy=10, data=10, v_energy=14.0, v_data=6.0)
    b = PlayerState("b", gold=100.0, energy=10, data=10, v_energy=6.0, v_data=14.0)
    rec = resolve_round_step(
        a,
        b,
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.BUY, 2, 12.0)),
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.SELL, 2, 10.0)),
        round_num=5,
        round_resource=Resource.ENERGY,
        market_price=12.5,
        viol_a=(),
        viol_b=(),
        config=cfg,
        rep_a=0.70,
        rep_b=0.70,
        market_event=MarketEvent.ENERGY_CRISIS,
        traded_recently_a=True,
        traded_recently_b=True,
    )
    assert rec.trade_executed is True
    assert rec.shock_trade_bonus_paid == pytest.approx(3.0)
    assert rec.production_bonus_a == pytest.approx(8.0)  # +2 enerji fazlası * 4.0
    assert rec.production_bonus_b == pytest.approx(0.0)


def test_agents_react_to_low_opponent_reputation_on_round_one() -> None:
    cfg = GameConfig()
    obs_low = RoundObservation(
        round_num=1,
        total_rounds=20,
        round_resource=Resource.ENERGY,
        market_prices={Resource.ENERGY: 10.0, Resource.DATA: 10.0},
        own_gold=100.0,
        own_energy=10,
        own_data=10,
        own_valuation={Resource.ENERGY: 12.5, Resource.DATA: 7.5},
        history=(),
        own_reputation=0.70,
        opp_reputation=0.20,
    )
    fair = FairTrader(config=cfg)
    assert fair.decide(obs_low).stance == Stance.DEFECT

    bayes = BayesianMerchant(config=cfg)
    bayes.reset(random.Random(1).randint(1, 9999))
    action = bayes.decide(obs_low)
    assert action.stance == Stance.DEFECT
    assert bayes.coop_probability_estimate() < 0.45


def test_desktop_api_supports_faz1_economy_toggles() -> None:
    api = DesktopApi()
    defaults = api.get_defaults()
    assert defaults["params"]["reputation_enabled"] is True
    assert defaults["params"]["production_enabled"] is True
    assert defaults["params"]["market_shocks_enabled"] is True

    res = api.run_tournament(
        {
            "seasons": 2,
            "seed": 42,
            "rounds": 10,
            "evolvable": 4,
            "eliminate": 2,
            "reputation_enabled": True,
            "production_enabled": True,
            "market_shocks_enabled": True,
        }
    )
    assert res["ok"] is True
    s1 = res["summary"]["seasons"][0]
    assert "total_production_bonus" in s1["meta"]
    assert "reputation" in s1["standings"][0]

    hm = api.start_human_match("fair_trader", seed=7, rounds=6)
    assert hm["ok"] is True
    assert "market_event" in hm["state"]


def test_match_engine_deterministic_with_faz1_rules() -> None:
    cfg = GameConfig(rounds_per_match=15, market_shock_prob=0.35)
    engine = MatchEngine(cfg)
    r1 = engine.run_match(FairTrader(config=cfg), BayesianMerchant(config=cfg), seed=123, rep_a=0.8, rep_b=0.6)
    r2 = engine.run_match(FairTrader(config=cfg), BayesianMerchant(config=cfg), seed=123, rep_a=0.8, rep_b=0.6)
    assert r1.to_dict() == r2.to_dict()
    assert r1.macro_shocks_triggered >= 1
