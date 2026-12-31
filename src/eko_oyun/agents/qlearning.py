"""Eko Oyun — Kalıcı öğrenen Tabular Q-Learning v2 (RL) ajanı."""

from __future__ import annotations

from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, MarketEvent, RoundObservation, Signal, Stance, TradeSide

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
    """Sezonlar arası kalıcı Q-tablosu ve net-değer ödüllü RL ajanı."""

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
        persistent_learning: bool = True,
    ) -> None:
        super().__init__(agent_id, name, "rl", config, generation=0, is_anchor=is_anchor)
        self._alpha = alpha
        self._gamma = gamma
        self._base_epsilon = epsilon
        self._persistent_learning = persistent_learning
        self._q_table: dict[_StateKey, list[float]] = {}
        self._prev_state: _StateKey | None = None
        self._prev_action_idx: int | None = None
        self._last_seen_round = 0

    def reset_memory(self) -> None:
        """Sezonlar arası biriken Q-tablosunu sıfırlar."""
        self._q_table = {}

    def reset(self, match_seed: int) -> None:
        super().reset(match_seed)
        if not self._persistent_learning:
            self._q_table = {}
        self._prev_state = None
        self._prev_action_idx = None
        self._last_seen_round = 0

    def q_table_size(self) -> int:
        return len(self._q_table)

    def _encode_state(self, obs: RoundObservation) -> _StateKey:
        if not obs.history:
            opp_last = 2  # bilinmiyor
        else:
            last = obs.history[-1]
            if last.opp_signal == Signal.PEACE and last.opp_stance == Stance.DEFECT:
                opp_last = 3  # blöf yakalandı
            else:
                opp_last = 1 if last.opp_stance == Stance.COOPERATE else 0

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
            # Dengeli başlangıç (aşırı iyimser işbirliği önyargısı giderildi)
            self._q_table[state] = [0.5, 0.8, 0.0, 0.5, 0.6, 0.0]
        return self._q_table[state]

    def decide(self, obs: RoundObservation) -> AgentAction:
        curr_state = self._encode_state(obs)

        # Önceki turdaki gerçek net değer değişiminden Q-tablosu güncellemesi
        if (
            len(obs.history) > self._last_seen_round
            and self._prev_state is not None
            and self._prev_action_idx is not None
        ):
            last = obs.history[-1]
            self._last_seen_round = len(obs.history)
            reward = last.own_round_gold_delta
            if last.trade_executed and last.clearing_price is not None:
                res_val = obs.own_valuation[last.round_resource]
                if last.own_order.side == TradeSide.BUY:
                    reward += last.trade_qty * res_val
                elif last.own_order.side == TradeSide.SELL:
                    reward -= last.trade_qty * res_val
            old_q = self._get_q(self._prev_state)[self._prev_action_idx]
            max_next = max(self._get_q(curr_state))
            updated = old_q + self._alpha * (reward + self._gamma * max_next - old_q)
            self._get_q(self._prev_state)[self._prev_action_idx] = updated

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

        sig = Signal.PEACE if stance == Stance.COOPERATE else Signal.AGGRESSIVE
        return AgentAction(stance=stance, trade=order, signal=sig)
