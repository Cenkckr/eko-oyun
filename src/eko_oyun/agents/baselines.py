"""Eko Oyun — 4 farklı başlangıç kıyaslama (anchor) strateji arketipi."""

from __future__ import annotations

from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.config import GameConfig
from eko_oyun.models import (
    AgentAction,
    MarketEvent,
    Resource,
    RoundObservation,
    Signal,
    Stance,
    TradeSide,
)


class FairTrader(BaseAgent):
    """Affedici Tit-for-Tat + itibar duyarlı + uzmanlaşma odaklı orta nokta ticareti."""

    def __init__(
        self,
        agent_id: str = "fair_trader",
        name: str = "FairTrader",
        config: GameConfig | None = None,
        *,
        is_anchor: bool = True,
    ) -> None:
        super().__init__(agent_id, name, "rule_based", config, generation=0, is_anchor=is_anchor)

    def decide(self, obs: RoundObservation) -> AgentAction:
        # Tutum: İlk turda kamusal itibar kontrolü; sonrasında affedici Tit-for-Tat
        if not obs.history:
            stance = Stance.COOPERATE if obs.opp_reputation >= 0.42 else Stance.DEFECT
        elif obs.market_event == MarketEvent.TARIFF_SURGE and obs.opp_reputation >= 0.45:
            stance = Stance.COOPERATE
        else:
            last = obs.history[-1]
            if last.opp_stance == Stance.COOPERATE:
                stance = Stance.COOPERATE
            elif len(obs.history) >= 2:
                prev = obs.history[-2]
                if prev.own_stance == Stance.DEFECT and prev.opp_stance == Stance.DEFECT:
                    stance = Stance.COOPERATE
                else:
                    stance = Stance.DEFECT
            else:
                stance = Stance.DEFECT

        # Ticaret: Adil 1.5 marj, uzmanlaşma hedefi varsa (yüksek değerli kaynak < 14) 3 birime kadar
        other_res = Resource.DATA if obs.round_resource == Resource.ENERGY else Resource.ENERGY
        val = obs.own_resource_value
        other_val = obs.own_valuation[other_res]
        mkt = obs.market_price
        edge = val - mkt
        margin = 1.5

        if edge >= margin:
            wants_spec = val > other_val and obs.own_resource_qty < 14
            qty = 3 if wants_spec else (2 if edge >= 2.8 else 1)
            order = safe_trade_order(TradeSide.BUY, qty, val - margin, obs, self.config)
        elif edge <= -margin:
            qty = 2 if edge <= -2.8 else 1
            order = safe_trade_order(TradeSide.SELL, qty, val + margin, obs, self.config)
        else:
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)

        sig = Signal.PEACE if stance == Stance.COOPERATE else Signal.AGGRESSIVE
        return AgentAction(stance=stance, trade=order, signal=sig)


class SharkBot(BaseAgent):
    """Fırsatçı avcı: güveni sömürür, son 3 turda ihanet eder, sert pazarlık yapar."""

    def __init__(
        self,
        agent_id: str = "shark_bot",
        name: str = "SharkBot",
        config: GameConfig | None = None,
        *,
        is_anchor: bool = True,
    ) -> None:
        super().__init__(agent_id, name, "rule_based", config, generation=0, is_anchor=is_anchor)

    def decide(self, obs: RoundObservation) -> AgentAction:
        remaining = obs.total_rounds - obs.round_num + 1
        if remaining <= 3:
            stance = Stance.DEFECT
        elif not obs.history:
            stance = Stance.COOPERATE
        elif (
            len(obs.history) >= 2
            and obs.history[-1].opp_stance == Stance.COOPERATE
            and obs.history[-2].opp_stance == Stance.COOPERATE
        ):
            stance = Stance.DEFECT
        elif obs.history[-1].opp_stance == Stance.DEFECT:
            stance = Stance.DEFECT
        else:
            stance = Stance.COOPERATE

        val = obs.own_resource_value
        mkt = obs.market_price
        edge = val - mkt
        margin = 2.6

        if obs.market_event == MarketEvent.TARIFF_SURGE and abs(edge) < 2.2:
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)
        elif edge >= 1.5:
            qty = 3 if abs(edge) >= 3.0 else 2
            order = safe_trade_order(TradeSide.BUY, qty, val - margin, obs, self.config)
        elif edge <= -1.5:
            qty = 3 if abs(edge) >= 3.0 else 2
            order = safe_trade_order(TradeSide.SELL, qty, val + margin, obs, self.config)
        else:
            if obs.own_resource_qty > 6:
                order = safe_trade_order(TradeSide.SELL, 1, mkt + 1.8, obs, self.config)
            else:
                order = safe_trade_order(TradeSide.BUY, 1, mkt - 1.8, obs, self.config)

        # SharkBot son 3 tur dışında ihanet etse bile barış sinyaliyle blöf yapar
        sig = Signal.AGGRESSIVE if remaining <= 3 else Signal.PEACE
        return AgentAction(stance=stance, trade=order, signal=sig)


class BayesianMerchant(BaseAgent):
    """İstatistiksel ajan: İtibar-tohumlu Beta güven sonsalı ve rakip değerleme tahmini."""

    def __init__(
        self,
        agent_id: str = "bayesian_merchant",
        name: str = "BayesianMerchant",
        config: GameConfig | None = None,
        *,
        is_anchor: bool = True,
    ) -> None:
        super().__init__(agent_id, name, "statistical", config, generation=0, is_anchor=is_anchor)
        self._alpha = 2.5
        self._beta = 1.5
        self._opp_val_est: dict[Resource, float] = {Resource.ENERGY: 10.0, Resource.DATA: 10.0}
        self._last_seen_round = 0
        self._prior_seeded = False

    def reset(self, match_seed: int) -> None:
        super().reset(match_seed)
        self._alpha = 2.5
        self._beta = 1.5
        self._opp_val_est = {Resource.ENERGY: 10.0, Resource.DATA: 10.0}
        self._last_seen_round = 0
        self._prior_seeded = False

    def _update_beliefs(self, obs: RoundObservation) -> None:
        if not self._prior_seeded and not obs.history:
            self._alpha = 1.0 + 4.0 * obs.opp_reputation
            self._beta = 1.0 + 4.0 * (1.0 - obs.opp_reputation)
            self._prior_seeded = True

        while self._last_seen_round < len(obs.history):
            rec = obs.history[self._last_seen_round]
            self._last_seen_round += 1

            self._alpha = self._alpha * 0.92 + (1.0 if rec.opp_stance == Stance.COOPERATE else 0.0)
            self._beta = self._beta * 0.92 + (1.0 if rec.opp_stance == Stance.DEFECT else 0.0)
            # Yakalanan blöf (barış sinyali + ihanet) güveni sert düşürür
            if rec.opp_signal == Signal.PEACE and rec.opp_stance == Stance.DEFECT:
                self._alpha = max(0.2, self._alpha - 0.8)
                self._beta += 0.8

            opp_order = rec.opp_order
            if opp_order.side == TradeSide.BUY:
                inferred = min(self.config.max_price, opp_order.limit_price + 1.5)
                other_res = Resource.DATA if rec.round_resource == Resource.ENERGY else Resource.ENERGY
                self._opp_val_est[rec.round_resource] = (
                    0.65 * self._opp_val_est[rec.round_resource] + 0.35 * inferred
                )
                self._opp_val_est[other_res] = self.config.valuation_sum - self._opp_val_est[
                    rec.round_resource
                ]
            elif opp_order.side == TradeSide.SELL:
                inferred = max(self.config.min_price, opp_order.limit_price - 1.5)
                other_res = Resource.DATA if rec.round_resource == Resource.ENERGY else Resource.ENERGY
                self._opp_val_est[rec.round_resource] = (
                    0.65 * self._opp_val_est[rec.round_resource] + 0.35 * inferred
                )
                self._opp_val_est[other_res] = self.config.valuation_sum - self._opp_val_est[
                    rec.round_resource
                ]

    def coop_probability_estimate(self) -> float:
        """Rakibin işbirliği olasılığı için güncel Beta sonsal ortalaması."""
        return self._alpha / (self._alpha + self._beta)

    def decide(self, obs: RoundObservation) -> AgentAction:
        self._update_beliefs(obs)
        p_coop = self.coop_probability_estimate()
        remaining = obs.total_rounds - obs.round_num + 1

        if remaining == 1:
            stance = Stance.DEFECT
        elif p_coop >= 0.48:
            stance = Stance.COOPERATE
        else:
            stance = Stance.DEFECT

        other_res = Resource.DATA if obs.round_resource == Resource.ENERGY else Resource.ENERGY
        val = obs.own_resource_value
        other_val = obs.own_valuation[other_res]
        opp_est = self._opp_val_est[obs.round_resource]
        midpoint = (val + opp_est) / 2.0
        surplus = val - opp_est
        wants_spec = val > other_val and obs.own_resource_qty < 14

        if val > obs.market_price + 0.8 or surplus >= 1.2 or wants_spec:
            target_price = min(val - 0.8, max(midpoint - 0.4, obs.market_price - 1.5))
            qty = 3 if (wants_spec or (val - target_price) >= 3.0) else (2 if (val - target_price) >= 1.8 else 1)
            order = safe_trade_order(TradeSide.BUY, qty, target_price, obs, self.config)
        elif val < obs.market_price - 0.8 or surplus <= -1.2:
            target_price = max(val + 0.8, min(midpoint + 0.4, obs.market_price + 1.5))
            qty = 3 if (target_price - val) >= 3.0 else (2 if (target_price - val) >= 1.8 else 1)
            order = safe_trade_order(TradeSide.SELL, qty, target_price, obs, self.config)
        else:
            order = safe_trade_order(TradeSide.HOLD, 0, obs.market_price, obs, self.config)

        if order.side == TradeSide.BUY:
            sig = Signal.SEEK_ENERGY if obs.round_resource == Resource.ENERGY else Signal.SEEK_DATA
        else:
            sig = Signal.PEACE if stance == Stance.COOPERATE else Signal.AGGRESSIVE
        return AgentAction(stance=stance, trade=order, signal=sig)


class AdaptiveGrim(BaseAgent):
    """Pavlov (Win-Stay, Lose-Shift) + uzmanlaşma hedefli dinamik fiyatlama."""

    def __init__(
        self,
        agent_id: str = "adaptive_grim",
        name: str = "AdaptiveGrim",
        config: GameConfig | None = None,
        *,
        is_anchor: bool = True,
    ) -> None:
        super().__init__(agent_id, name, "rule_based", config, generation=0, is_anchor=is_anchor)

    def decide(self, obs: RoundObservation) -> AgentAction:
        if not obs.history:
            stance = Stance.COOPERATE if obs.opp_reputation >= 0.42 else Stance.DEFECT
        elif obs.market_event == MarketEvent.TARIFF_SURGE and obs.opp_reputation >= 0.45:
            stance = Stance.COOPERATE
        else:
            last = obs.history[-1]
            if last.own_round_gold_delta >= 6.0:
                stance = last.own_stance
            else:
                stance = Stance.DEFECT if last.own_stance == Stance.COOPERATE else Stance.COOPERATE

        other_res = Resource.DATA if obs.round_resource == Resource.ENERGY else Resource.ENERGY
        val = obs.own_resource_value
        other_val = obs.own_valuation[other_res]
        mkt = obs.market_price
        # Uzmanlaşma hedefi: yüksek değerli kaynakta 14, düşük değerlide 6 stok
        target_qty = 14 if val > other_val else (6 if val < other_val else 10)
        inv_pressure = (obs.own_resource_qty - target_qty) * 0.25
        effective_val = val - inv_pressure
        spread = effective_val - mkt

        if spread >= 1.0:
            price = effective_val - 1.2
            qty = 3 if (val > other_val and obs.own_resource_qty < 14) else (2 if spread >= 2.2 else 1)
            order = safe_trade_order(TradeSide.BUY, qty, price, obs, self.config)
        elif spread <= -1.0:
            price = effective_val + 1.2
            qty = 2 if spread <= -2.2 else 1
            order = safe_trade_order(TradeSide.SELL, qty, price, obs, self.config)
        else:
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)

        return AgentAction(stance=stance, trade=order)


def create_baseline_anchors(config: GameConfig | None = None) -> list[BaseAgent]:
    """Hibrit arenada elenmeyen 4 sabit kıyaslama ajanını oluşturur."""
    cfg = config or GameConfig()
    return [
        FairTrader(config=cfg, is_anchor=True),
        SharkBot(config=cfg, is_anchor=True),
        BayesianMerchant(config=cfg, is_anchor=True),
        AdaptiveGrim(config=cfg, is_anchor=True),
    ]
