"""Ajan arketipleri, Bayesian güncellemesi ve genetik operatör testleri."""

from __future__ import annotations

import random

from eko_oyun.agents import (
    GENE_BOUNDS,
    BayesianMerchant,
    StrategyGenome,
    create_baseline_anchors,
    create_initial_evolvable_pool,
)
from eko_oyun.config import GameConfig
from eko_oyun.engine import MatchEngine
from eko_oyun.models import AgentAction, RoundObservation, Stance, TradeOrder, TradeSide


class AlwaysDefectAgent:
    agent_id = "always_defect"
    name = "AlwaysDefect"
    family = "rule_based"

    def reset(self, match_seed: int) -> None:
        return None

    def decide(self, obs: RoundObservation) -> AgentAction:
        return AgentAction(Stance.DEFECT, TradeOrder(TradeSide.HOLD, 0, obs.market_price))


def test_all_baselines_and_genome_agents_are_strictly_legal() -> None:
    cfg = GameConfig(rounds_per_match=20)
    engine = MatchEngine(cfg)
    rng = random.Random(101)
    agents = [*create_baseline_anchors(cfg), *create_initial_evolvable_pool(4, rng, cfg)]

    for i in range(len(agents)):
        for j in range(i + 1, len(agents)):
            replay = engine.run_match(
                agents[i],
                agents[j],
                seed=1000 + i * 31 + j,
                strict_validation=True,
            )
            assert len(replay.rounds) == 20


def test_bayesian_merchant_lowers_trust_against_defector() -> None:
    cfg = GameConfig(rounds_per_match=10)
    engine = MatchEngine(cfg)
    bayes = BayesianMerchant(config=cfg)
    engine.run_match(bayes, AlwaysDefectAgent(), seed=42, strict_validation=True)
    assert bayes.coop_probability_estimate() < 0.25


def test_genome_crossover_and_mutation_stay_within_bounds() -> None:
    rng_a = random.Random(7)
    rng_b = random.Random(7)

    p1 = StrategyGenome.random_genome(rng_a)
    p2 = StrategyGenome.random_genome(rng_a)
    child_a = StrategyGenome.crossover(p1, p2, rng_a).mutate(rng_a, 1.0, 0.8)

    p1b = StrategyGenome.random_genome(rng_b)
    p2b = StrategyGenome.random_genome(rng_b)
    child_b = StrategyGenome.crossover(p1b, p2b, rng_b).mutate(rng_b, 1.0, 0.8)

    assert child_a == child_b
    for name, (lo, hi) in GENE_BOUNDS.items():
        val = float(getattr(child_a, name))
        assert lo <= val <= hi
