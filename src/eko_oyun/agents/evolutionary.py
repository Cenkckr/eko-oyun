"""Eko Oyun — Evrimleşen genomlu ajanlar, çaprazlama ve mutasyon."""

from __future__ import annotations

import random
from dataclasses import dataclass, fields

from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, RoundObservation, Stance, TradeSide

# Her gen için (min, max) sınır değerleri
GENE_BOUNDS: dict[str, tuple[float, float]] = {
    "init_coop_prob": (0.0, 1.0),
    "retaliation_rate": (0.0, 1.0),
    "forgiveness_rate": (0.0, 1.0),
    "greed_defect_rate": (0.0, 1.0),
    "endgame_defect_rounds": (0.0, 6.0),
    "buy_margin": (0.2, 5.0),
    "sell_margin": (0.2, 5.0),
    "trade_aggression": (0.0, 1.0),
    "value_threshold": (0.2, 4.0),
    "risk_price_shift": (-2.0, 2.0),
    "reputation_threshold": (0.0, 0.9),
}


def _clamp_gene(name: str, value: float) -> float:
    lo, hi = GENE_BOUNDS[name]
    return max(lo, min(hi, float(value)))


@dataclass(frozen=True)
class StrategyGenome:
    """10 genli parametrik ekonomi/IPD strateji genomu."""

    init_coop_prob: float
    retaliation_rate: float
    forgiveness_rate: float
    greed_defect_rate: float
    endgame_defect_rounds: float
    buy_margin: float
    sell_margin: float
    trade_aggression: float
    value_threshold: float
    risk_price_shift: float
    reputation_threshold: float = 0.40

    def to_dict(self) -> dict[str, float]:
        return {f.name: round(float(getattr(self, f.name)), 4) for f in fields(self)}

    @classmethod
    def random_genome(cls, rng: random.Random) -> StrategyGenome:
        values = {
            name: rng.uniform(lo, hi) for name, (lo, hi) in GENE_BOUNDS.items()
        }
        return cls(**values)

    @classmethod
    def crossover(
        cls,
        parent_a: StrategyGenome,
        parent_b: StrategyGenome,
        rng: random.Random,
    ) -> StrategyGenome:
        """İki ebeveyn genomdan ağırlıklı ortalama / seçici çaprazlama üretir."""
        child_values: dict[str, float] = {}
        for f in fields(cls):
            va = float(getattr(parent_a, f.name))
            vb = float(getattr(parent_b, f.name))
            if rng.random() < 0.5:
                alpha = rng.uniform(0.25, 0.75)
                raw = alpha * va + (1.0 - alpha) * vb
            else:
                raw = va if rng.random() < 0.5 else vb
            child_values[f.name] = _clamp_gene(f.name, raw)
        return cls(**child_values)

    def mutate(
        self,
        rng: random.Random,
        mutation_rate: float = 0.35,
        mutation_sigma: float = 0.15,
    ) -> StrategyGenome:
        """Gen bazlı Gauss gürültüsü ile sınırları koruyan mutasyon uygular."""
        new_values: dict[str, float] = {}
        for f in fields(self):
            val = float(getattr(self, f.name))
            lo, hi = GENE_BOUNDS[f.name]
            if rng.random() < mutation_rate:
                span = hi - lo
                val += rng.gauss(0.0, mutation_sigma * span)
            new_values[f.name] = _clamp_gene(f.name, val)
        return StrategyGenome(**new_values)


class GenomeAgent(BaseAgent):
    """StrategyGenome ile yönlendirilen evrimsel ajan."""

    def __init__(
        self,
        agent_id: str,
        name: str,
        genome: StrategyGenome,
        config: GameConfig | None = None,
        *,
        generation: int = 1,
        parents: tuple[str, ...] = (),
    ) -> None:
        super().__init__(
            agent_id,
            name,
            "evolutionary",
            config,
            generation=generation,
            parents=parents,
            is_anchor=False,
        )
        self.genome = genome

    def decide(self, obs: RoundObservation) -> AgentAction:
        g = self.genome
        remaining = obs.total_rounds - obs.round_num + 1

        if remaining <= int(round(g.endgame_defect_rounds)):
            stance = Stance.DEFECT
        elif not obs.history:
            prob = g.init_coop_prob
            if obs.opp_reputation < g.reputation_threshold:
                prob = max(0.0, prob - 0.5)
            stance = Stance.COOPERATE if self._rng.random() < prob else Stance.DEFECT
        else:
            last = obs.history[-1]
            if last.opp_stance == Stance.DEFECT:
                if self._rng.random() < g.retaliation_rate:
                    stance = Stance.DEFECT
                else:
                    stance = Stance.COOPERATE
            else:
                if last.own_stance == Stance.DEFECT and self._rng.random() < g.forgiveness_rate:
                    stance = Stance.COOPERATE
                elif self._rng.random() < g.greed_defect_rate:
                    stance = Stance.DEFECT
                else:
                    stance = Stance.COOPERATE

        # Ticaret kararı
        val = obs.own_resource_value
        mkt = obs.market_price
        edge = val - mkt

        if edge >= g.value_threshold:
            price = val - g.buy_margin + g.risk_price_shift
            qty = 1 + int(g.trade_aggression * (self.config.max_trade_qty - 1) + 0.5)
            order = safe_trade_order(TradeSide.BUY, qty, price, obs, self.config)
        elif edge <= -g.value_threshold:
            price = val + g.sell_margin + g.risk_price_shift
            qty = 1 + int(g.trade_aggression * (self.config.max_trade_qty - 1) + 0.5)
            order = safe_trade_order(TradeSide.SELL, qty, price, obs, self.config)
        else:
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)

        return AgentAction(stance=stance, trade=order)

    def metadata(self) -> dict[str, object]:
        meta = super().metadata()
        meta["genome"] = self.genome.to_dict()
        return meta


def create_initial_evolvable_pool(
    count: int,
    rng: random.Random,
    config: GameConfig | None = None,
) -> list[GenomeAgent]:
    """İlk nesil (G1) rastgele ama deterministik evrimleşen ajan havuzunu kurar."""
    cfg = config or GameConfig()
    pool: list[GenomeAgent] = []
    for idx in range(1, count + 1):
        genome = StrategyGenome.random_genome(rng)
        pool.append(
            GenomeAgent(
                agent_id=f"evo_g1_{idx:02d}",
                name=f"Evo-G1-{idx:02d}",
                genome=genome,
                config=cfg,
                generation=1,
                parents=(),
            )
        )
    return pool
