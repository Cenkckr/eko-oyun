"""Eko Oyun — Tabular Q-Learning (RL) ajanı."""

from __future__ import annotations

from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, MarketEvent, RoundObservation, Stance, TradeSide

# 6 ayrık makro-aksiyon: (tutum, marj_modu)
_ACTIONS: tuple[tuple[Stance, str], ...] = (
    (Stance.COOPERATE, "tight"),
    (Stance.COOPERATE, "fair"),
    (Stance.COOPERATE, "hold"),
    (Stance.DEFECT, "tight"),
    (Stance.DEFECT, "fair"),
    (Stance.DEFECT, "hold"),
)

_StateKey = tuple[int, int, int, int, int]


class QLearningAgent(BaseAgent):
    """Maç içi ayrık durumlarda tabular Q-learning kullanan RL ajanı."""

    def __init__(
        self,
        agent_id: str = "q_learner",
        name: str = "QLearner",
        config: GameConfig | None = None,
        *,
        is_anchor: bool = True,
        alpha: float = 0.25,
        gamma: float = 0.85,
        epsilon: float = 0.14,
    ) -> None:
        super().__init__(agent_id, name, "rl", config, generation=0, is_anchor=is_anchor)
        self._alpha = alpha
        self._gamma = gamma
        self._base_epsilon = epsilon
        self._q_table: dict[_StateKey, list[float]] = {}
        self._prev_state: _StateKey | None = None
        self._prev_action_idx: int | None = None
        self._last_seen_round = 0

    def reset(self, match_seed: int) -> None:
        super().reset(match_seed)
        self._q_table = {}
        self._prev_state = None
        self._prev_action_idx = None
        self._last_seen_round = 0

    def _encode_state(self, obs: RoundObservation) -> _StateKey:
        if not obs.history:
            opp_last = 2  # bilinmiyor
        else:
            opp_last = 1 if obs.history[-1].opp_stance == Stance.COOPERATE else 0

        if obs.opp_reputation < 0.42:
            rep_b = 0
        elif obs.opp_reputation < 0.65:
            rep_b = 1
        else:
            rep_b = 2

        edge = obs.own_resource_value - obs.market_price
        if edge <= -1.2:
            edge_b = 0
        elif edge < 1.2:
            edge_b = 1
        else:
            edge_b = 2

        shock_flag = 1 if obs.market_event != MarketEvent.NONE else 0
        endgame_flag = 1 if (obs.total_rounds - obs.round_num + 1) <= 3 else 0
        return (opp_last, rep_b, edge_b, shock_flag, endgame_flag)

    def _get_q(self, state: _StateKey) -> list[float]:
        if state not in self._q_table:
            # Hafif iyimser başlangıç (keşfi ve ticareti teşvik eder)
            self._q_table[state] = [2.0, 2.5, 1.0, 1.5, 1.5, 0.5]
        return self._q_table[state]

    def decide(self, obs: RoundObservation) -> AgentAction:
        curr_state = self._encode_state(obs)

        # Önceki turdaki ödülden Q-tablosu güncellemesi
        if (
            len(obs.history) > self._last_seen_round
            and self._prev_state is not None
            and self._prev_action_idx is not None
        ):
            last = obs.history[-1]
            self._last_seen_round = len(obs.history)
            reward = last.own_round_gold_delta
            old_q = self._get_q(self._prev_state)[self._prev_action_idx]
            max_next = max(self._get_q(curr_state))
            updated = old_q + self._alpha * (reward + self._gamma * max_next - old_q)
            self._get_q(self._prev_state)[self._prev_action_idx] = updated

        # Azalan epsilon-greedy seçim
        decay = max(0.03, self._base_epsilon * (1.0 - obs.round_num / max(1, obs.total_rounds + 2)))
        q_vals = self._get_q(curr_state)
        if self._rng.random() < decay:
            act_idx = self._rng.randrange(len(_ACTIONS))
        else:
            best_val = max(q_vals)
            best_indices = [i for i, v in enumerate(q_vals) if abs(v - best_val) < 1e-9]
            act_idx = self._rng.choice(best_indices)

        self._prev_state = curr_state
        self._prev_action_idx = act_idx
        stance, margin_mode = _ACTIONS[act_idx]

        val = obs.own_resource_value
        mkt = obs.market_price
        edge = val - mkt

        if margin_mode == "hold":
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)
        else:
            margin = 0.8 if margin_mode == "tight" else 1.8
            if edge >= 0.9:
                qty = 3 if abs(edge) >= 2.5 else 2
                order = safe_trade_order(TradeSide.BUY, qty, val - margin, obs, self.config)
            elif edge <= -0.9:
                qty = 3 if abs(edge) >= 2.5 else 2
                order = safe_trade_order(TradeSide.SELL, qty, val + margin, obs, self.config)
            else:
                order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)

        return AgentAction(stance=stance, trade=order)
