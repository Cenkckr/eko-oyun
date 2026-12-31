"""Oyun motoru, determinizm, eksik bilgi ve kural doğrulayıcı testleri."""

from __future__ import annotations

import pytest

from eko_oyun.config import GameConfig
from eko_oyun.engine import MatchEngine
from eko_oyun.models import (
    AgentAction,
    PlayerState,
    Resource,
    RoundObservation,
    Stance,
    TradeOrder,
    TradeSide,
)
from eko_oyun.validator import RuleViolationError, validate_action


class ScriptedAgent:
    def __init__(self, agent_id: str, actions: list[AgentAction]) -> None:
        self.agent_id = agent_id
        self.name = agent_id
        self.family = "rule_based"
        self._actions = actions
        self._idx = 0
        self.seen_observations: list[RoundObservation] = []

    def reset(self, match_seed: int) -> None:
        self._idx = 0
        self.seen_observations = []

    def decide(self, obs: RoundObservation) -> AgentAction:
        self.seen_observations.append(obs)
        act = self._actions[self._idx % len(self._actions)]
        self._idx += 1
        return act


def test_config_rejects_invalid_ipd_ordering() -> None:
    with pytest.raises(ValueError, match="IPD ödeme sıralaması"):
        GameConfig(payoff_temptation=5.0, payoff_mutual_coop=8.0)


def test_seed_determinism_produces_identical_replay() -> None:
    cfg = GameConfig(rounds_per_match=4)
    engine = MatchEngine(cfg)
    seq_a = [AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.BUY, 1, 12.0))]
    seq_b = [AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.SELL, 1, 10.0))]

    r1 = engine.run_match(ScriptedAgent("a", seq_a), ScriptedAgent("b", seq_b), seed=12345)
    r2 = engine.run_match(ScriptedAgent("a", seq_a), ScriptedAgent("b", seq_b), seed=12345)
    assert r1.to_dict() == r2.to_dict()


def test_ipd_payoffs_and_bilateral_trade_mechanics() -> None:
    cfg = GameConfig(rounds_per_match=4)
    engine = MatchEngine(cfg)
    acts_a = [
        # Tur 1: C/C + BUY 2@12 vs SELL 2@8 -> takas 2@10.0
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.BUY, 2, 12.0)),
        # Tur 2: D/C + BUY 2@12 vs SELL 2@8 -> takas 2@10.0 + exploit surcharge 4.0
        AgentAction(Stance.DEFECT, TradeOrder(TradeSide.BUY, 2, 12.0)),
        # Tur 3: D/D + BUY vs SELL -> ticaret savaşında blok
        AgentAction(Stance.DEFECT, TradeOrder(TradeSide.BUY, 2, 12.0)),
        # Tur 4: C/D + HOLD
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.HOLD, 0, 10.0)),
    ]
    acts_b = [
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.SELL, 2, 8.0)),
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.SELL, 2, 8.0)),
        AgentAction(Stance.DEFECT, TradeOrder(TradeSide.SELL, 2, 8.0)),
        AgentAction(Stance.DEFECT, TradeOrder(TradeSide.HOLD, 0, 10.0)),
    ]
    replay = engine.run_match(
        ScriptedAgent("a", acts_a),
        ScriptedAgent("b", acts_b),
        seed=7,
        fixed_valuations=((12.0, 8.0), (8.0, 12.0)),
        strict_validation=True,
    )

    r1, r2, r3, r4 = replay.rounds
    assert r1.trade_executed is True
    assert r1.trade_qty == 2
    assert r1.clearing_price == 10.0
    assert r1.ipd_payoff_a == cfg.payoff_mutual_coop
    assert r1.ipd_payoff_b == cfg.payoff_mutual_coop

    assert r2.trade_executed is True
    assert r2.exploit_surcharge_paid == cfg.trade_exploit_surcharge * 2
    assert r2.ipd_payoff_a == cfg.payoff_temptation
    assert r2.ipd_payoff_b == cfg.payoff_sucker

    assert r3.trade_executed is False
    assert r3.trade_blocked_by_war is True
    assert r3.ipd_payoff_a == cfg.payoff_mutual_defect

    assert r4.trade_executed is False
    assert r4.ipd_payoff_a == cfg.payoff_sucker
    assert r4.ipd_payoff_b == cfg.payoff_temptation


def test_observation_hides_opponent_private_state() -> None:
    cfg = GameConfig(rounds_per_match=2)
    engine = MatchEngine(cfg)
    a = ScriptedAgent("a", [AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.HOLD, 0, 10.0))])
    b = ScriptedAgent("b", [AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.HOLD, 0, 10.0))])

    engine.run_match(a, b, seed=99, fixed_valuations=((14.0, 6.0), (6.0, 14.0)))
    obs_a = a.seen_observations[-1]
    assert obs_a.own_valuation[Resource.ENERGY] == 14.0
    assert not hasattr(obs_a, "opp_valuation")
    assert not hasattr(obs_a, "opp_gold")
    assert not hasattr(obs_a, "opp_energy")
    assert not hasattr(obs_a, "opp_data")


def test_validator_catches_illegal_actions() -> None:
    cfg = GameConfig(min_price=4.0, max_price=20.0, max_trade_qty=3)
    player = PlayerState("p1", gold=15.0, energy=1, data=10, v_energy=10.0, v_data=10.0)

    # Yetersiz altın
    err_gold = validate_action(
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.BUY, 2, 10.0)),
        player,
        Resource.ENERGY,
        cfg,
    )
    assert any("Yetersiz altın" in e for e in err_gold)

    # Yetersiz envanter
    err_inv = validate_action(
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.SELL, 2, 10.0)),
        player,
        Resource.ENERGY,
        cfg,
    )
    assert any("Yetersiz energy" in e for e in err_inv)

    # HOLD ile sıfır olmayan miktar
    err_hold = validate_action(
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.HOLD, 1, 10.0)),
        player,
        Resource.ENERGY,
        cfg,
    )
    assert any("HOLD" in e for e in err_hold)

    # Fiyat sınırı dışı
    err_price = validate_action(
        AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.BUY, 1, 50.0)),
        player,
        Resource.ENERGY,
        cfg,
    )
    assert any("limit_price" in e for e in err_price)


def test_engine_strict_and_penalty_modes() -> None:
    cfg = GameConfig(rounds_per_match=1, violation_penalty=10.0)
    engine = MatchEngine(cfg)
    bad = ScriptedAgent("bad", [AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.BUY, 3, 20.0))])
    good = ScriptedAgent("good", [AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.HOLD, 0, 10.0))])

    # İlk turda 100 altın var ama 3*20=60 sığar; 4 adet yasa dışı olacak
    illegal = ScriptedAgent("bad", [AgentAction(Stance.COOPERATE, TradeOrder(TradeSide.BUY, 4, 10.0))])
    with pytest.raises(RuleViolationError):
        engine.run_match(illegal, good, seed=1, strict_validation=True)

    replay = engine.run_match(illegal, good, seed=1, strict_validation=False)
    rec = replay.rounds[0]
    assert rec.violations_a
    # Fallback: COOPERATE + HOLD -> IPD +8, ceza -10 => -2.0
    assert rec.gold_delta_a == pytest.approx(cfg.payoff_mutual_coop - cfg.violation_penalty)
    assert bad is not None
