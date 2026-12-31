"""Eko Oyun — UCB1 çoklu-kol bandit (exploration/exploitation) ajanı."""

from __future__ import annotations

import math

from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, RoundObservation, Stance, TradeSide

_ARMS: tuple[tuple[Stance, float], ...] = (
    (Stance.COOPERATE, 0.9),
    (Stance.COOPERATE, 1.7),
    (Stance.COOPERATE, 2.8),
    (Stance.DEFECT, 0.9),
    (Stance.DEFECT, 1.7),
    (Stance.DEFECT, 2.8),
)


class UCBTrader(BaseAgent):
    """UCB1 algoritmasıyla tutum ve pazarlık marjı seçen bandit ajanı."""

    def __init__(
        self,
        agent_id: str = "ucb_trader",
        name: str = "UCBTrader",
        config: GameConfig | None = None,
        *,
        is_anchor: bool = True,
        exploration_c: float = 6.0,
    ) -> None:
        super().__init__(agent_id, name, "bandit", config, generation=0, is_anchor=is_anchor)
        self._c = exploration_c
        self._counts = [0] * len(_ARMS)
        self._sums = [0.0] * len(_ARMS)
        self._last_arm: int | None = None
        self._last_seen_round = 0

    def reset(self, match_seed: int) -> None:
        super().reset(match_seed)
        self._counts = [0] * len(_ARMS)
        self._sums = [0.0] * len(_ARMS)
        self._last_arm = None
        self._last_seen_round = 0

    def decide(self, obs: RoundObservation) -> AgentAction:
        if len(obs.history) > self._last_seen_round and self._last_arm is not None:
            reward = obs.history[-1].own_round_gold_delta
            self._counts[self._last_arm] += 1
            self._sums[self._last_arm] += reward
            self._last_seen_round = len(obs.history)

        unpulled = [i for i, n in enumerate(self._counts) if n == 0]
        if unpulled:
            # İtibar yüksekse önce işbirlikçi kolları dene
            if obs.opp_reputation >= 0.45:
                coop_unpulled = [i for i in unpulled if _ARMS[i][0] == Stance.COOPERATE]
                arm_idx = coop_unpulled[0] if coop_unpulled else unpulled[0]
            else:
                def_unpulled = [i for i in unpulled if _ARMS[i][0] == Stance.DEFECT]
                arm_idx = def_unpulled[0] if def_unpulled else unpulled[0]
        else:
            total = max(1, sum(self._counts))
            best_score = -1e18
            arm_idx = 0
            for i in range(len(_ARMS)):
                mean = self._sums[i] / self._counts[i]
                bonus = self._c * math.sqrt(math.log(total + 1) / self._counts[i])
                score = mean + bonus
                if score > best_score:
                    best_score = score
                    arm_idx = i

        self._last_arm = arm_idx
        stance, margin = _ARMS[arm_idx]

        val = obs.own_resource_value
        mkt = obs.market_price
        edge = val - mkt

        if edge >= 1.0:
            qty = 3 if edge >= 2.5 else (2 if edge >= 1.6 else 1)
            order = safe_trade_order(TradeSide.BUY, qty, val - margin, obs, self.config)
        elif edge <= -1.0:
            qty = 3 if edge <= -2.5 else (2 if edge <= -1.6 else 1)
            order = safe_trade_order(TradeSide.SELL, qty, val + margin, obs, self.config)
        else:
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)

        return AgentAction(stance=stance, trade=order)
