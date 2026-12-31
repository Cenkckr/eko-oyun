"""Eko Oyun — Saf Python TinyMLP (6->6->4) nöro-evrimsel ajan."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, MarketEvent, RoundObservation, Stance, TradeSide

_IN_DIM = 6
_HIDDEN_DIM = 6
_OUT_DIM = 4


def _clamp_w(v: float) -> float:
    return max(-3.0, min(3.0, v))


@dataclass(frozen=True)
class TinyMLPGenome:
    """Saf Python 6 -> 6 (tanh) -> 4 sinir ağı ağırlık genomu."""

    w1: tuple[tuple[float, ...], ...]
    b1: tuple[float, ...]
    w2: tuple[tuple[float, ...], ...]
    b2: tuple[float, ...]

    def forward(self, inputs: tuple[float, ...]) -> list[float]:
        hidden = [
            math.tanh(
                sum(self.w1[h][i] * inputs[i] for i in range(_IN_DIM)) + self.b1[h]
            )
            for h in range(_HIDDEN_DIM)
        ]
        return [
            math.tanh(
                sum(self.w2[o][h] * hidden[h] for h in range(_HIDDEN_DIM)) + self.b2[o]
            )
            for o in range(_OUT_DIM)
        ]

    def to_dict(self) -> dict[str, object]:
        return {
            "w1": [[round(x, 4) for x in row] for row in self.w1],
            "b1": [round(x, 4) for x in self.b1],
            "w2": [[round(x, 4) for x in row] for row in self.w2],
            "b2": [round(x, 4) for x in self.b2],
        }

    @classmethod
    def random_genome(cls, rng: random.Random) -> TinyMLPGenome:
        return cls(
            w1=tuple(
                tuple(rng.uniform(-1.2, 1.2) for _ in range(_IN_DIM))
                for _ in range(_HIDDEN_DIM)
            ),
            b1=tuple(rng.uniform(-0.5, 0.5) for _ in range(_HIDDEN_DIM)),
            w2=tuple(
                tuple(rng.uniform(-1.2, 1.2) for _ in range(_HIDDEN_DIM))
                for _ in range(_OUT_DIM)
            ),
            b2=tuple(rng.uniform(-0.5, 0.5) for _ in range(_OUT_DIM)),
        )

    @classmethod
    def crossover(
        cls,
        parent_a: TinyMLPGenome,
        parent_b: TinyMLPGenome,
        rng: random.Random,
    ) -> TinyMLPGenome:
        def mix_val(a: float, b: float) -> float:
            if rng.random() < 0.5:
                alpha = rng.uniform(0.25, 0.75)
                return _clamp_w(alpha * a + (1.0 - alpha) * b)
            return _clamp_w(a if rng.random() < 0.5 else b)

        return cls(
            w1=tuple(
                tuple(mix_val(parent_a.w1[r][c], parent_b.w1[r][c]) for c in range(_IN_DIM))
                for r in range(_HIDDEN_DIM)
            ),
            b1=tuple(mix_val(parent_a.b1[i], parent_b.b1[i]) for i in range(_HIDDEN_DIM)),
            w2=tuple(
                tuple(mix_val(parent_a.w2[r][c], parent_b.w2[r][c]) for c in range(_HIDDEN_DIM))
                for r in range(_OUT_DIM)
            ),
            b2=tuple(mix_val(parent_a.b2[i], parent_b.b2[i]) for i in range(_OUT_DIM)),
        )

    def mutate(
        self,
        rng: random.Random,
        mutation_rate: float = 0.25,
        mutation_sigma: float = 0.25,
    ) -> TinyMLPGenome:
        def mut_val(v: float) -> float:
            if rng.random() < mutation_rate:
                return _clamp_w(v + rng.gauss(0.0, mutation_sigma))
            return v

        return TinyMLPGenome(
            w1=tuple(tuple(mut_val(x) for x in row) for row in self.w1),
            b1=tuple(mut_val(x) for x in self.b1),
            w2=tuple(tuple(mut_val(x) for x in row) for row in self.w2),
            b2=tuple(mut_val(x) for x in self.b2),
        )


class TinyMLPAgent(BaseAgent):
    """6->6->4 küçük sinir ağıyla karar veren nöro-evrimsel ajan."""

    def __init__(
        self,
        agent_id: str = "tiny_mlp",
        name: str = "TinyMLP",
        genome: TinyMLPGenome | None = None,
        config: GameConfig | None = None,
        *,
        is_anchor: bool = True,
        generation: int = 0,
        parents: tuple[str, ...] = (),
        seed: int = 42,
    ) -> None:
        super().__init__(
            agent_id,
            name,
            "neuro_evolution",
            config,
            generation=generation,
            parents=parents,
            is_anchor=is_anchor,
        )
        self.genome = genome or TinyMLPGenome.random_genome(random.Random(seed))

    def metadata(self) -> dict[str, object]:
        meta = super().metadata()
        meta["genome_type"] = "tiny_mlp"
        meta["mlp_params"] = 64
        return meta

    def decide(self, obs: RoundObservation) -> AgentAction:
        edge = (obs.own_resource_value - obs.market_price) / 6.0
        inv = (obs.own_resource_qty - 10) / 6.0
        opp_last = (
            (1.0 if obs.history[-1].opp_stance == Stance.COOPERATE else -1.0)
            if obs.history
            else 0.0
        )
        rep = (obs.opp_reputation - 0.5) * 2.0
        rem = (obs.total_rounds - obs.round_num + 1) / max(1, obs.total_rounds)
        shock = 1.0 if obs.market_event != MarketEvent.NONE else 0.0

        out = self.genome.forward((edge, inv, opp_last, rep, rem, shock))
        stance = Stance.COOPERATE if out[0] >= 0.0 else Stance.DEFECT

        val = obs.own_resource_value
        mkt = obs.market_price
        shade = 1.5 + out[3] * 1.4  # [0.1, 2.9]
        qty = max(1, min(self.config.max_trade_qty, 1 + int((abs(out[3]) + 0.25) * 2.0)))

        if out[1] > 0.2 and out[1] >= out[2]:
            price = min(val - 0.5, mkt + 0.5 - shade * 0.4)
            order = safe_trade_order(TradeSide.BUY, qty, price, obs, self.config)
        elif out[2] > 0.2 and out[2] > out[1]:
            price = max(val + 0.5, mkt - 0.5 + shade * 0.4)
            order = safe_trade_order(TradeSide.SELL, qty, price, obs, self.config)
        else:
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)

        return AgentAction(stance=stance, trade=order)


def create_initial_neuro_pool(
    count: int,
    rng: random.Random,
    config: GameConfig | None = None,
) -> list[TinyMLPAgent]:
    """İlk nesil (G1) evrimleşen TinyMLP sinir ağı havuzunu oluşturur."""
    cfg = config or GameConfig()
    pool: list[TinyMLPAgent] = []
    for idx in range(1, count + 1):
        genome = TinyMLPGenome.random_genome(rng)
        pool.append(
            TinyMLPAgent(
                agent_id=f"neuro_g1_{idx:02d}",
                name=f"Neuro-G1-{idx:02d}",
                genome=genome,
                config=cfg,
                is_anchor=False,
                generation=1,
                parents=(),
            )
        )
    return pool
