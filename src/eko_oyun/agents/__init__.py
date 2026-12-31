"""Eko Oyun — Ajan modülü dışa aktarımları."""

from eko_oyun.agents.bandit import UCBTrader
from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.agents.baselines import (
    AdaptiveGrim,
    BayesianMerchant,
    FairTrader,
    SharkBot,
    create_baseline_anchors,
)
from eko_oyun.agents.evolutionary import (
    GENE_BOUNDS,
    GenomeAgent,
    StrategyGenome,
    create_initial_evolvable_pool,
)
from eko_oyun.agents.loader import load_custom_agents
from eko_oyun.agents.neuro import TinyMLPAgent, TinyMLPGenome, create_initial_neuro_pool
from eko_oyun.agents.qlearning import QLearningAgent
from eko_oyun.config import GameConfig


def create_advanced_agents(
    config: GameConfig | None = None,
    seed: int = 42,
) -> list[BaseAgent]:
    """Faz 2 gelişmiş ajan ailelerini (RL, Bandit, Nöro-Evrim) oluşturur."""
    cfg = config or GameConfig()
    return [
        QLearningAgent(config=cfg, is_anchor=True),
        UCBTrader(config=cfg, is_anchor=True),
        TinyMLPAgent(config=cfg, is_anchor=True, seed=seed),
    ]


__all__ = [
    "AdaptiveGrim",
    "BaseAgent",
    "BayesianMerchant",
    "FairTrader",
    "GENE_BOUNDS",
    "GenomeAgent",
    "QLearningAgent",
    "SharkBot",
    "StrategyGenome",
    "TinyMLPAgent",
    "TinyMLPGenome",
    "UCBTrader",
    "create_advanced_agents",
    "create_baseline_anchors",
    "create_initial_evolvable_pool",
    "create_initial_neuro_pool",
    "load_custom_agents",
    "safe_trade_order",
]
