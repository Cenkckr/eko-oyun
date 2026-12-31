"""Örnek özel bot: MomentumBot (--agent-dir ile arenaya yüklenebilir)."""

from __future__ import annotations

from eko_oyun.agents.base import BaseAgent, safe_trade_order
from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, MarketEvent, RoundObservation, Stance, TradeSide


class MomentumBot(BaseAgent):
    """Son turlardaki piyasa eğilimini ve itibar skorunu takip eden örnek özel bot."""

    def __init__(self, config: GameConfig | None = None) -> None:
        super().__init__(
            agent_id="custom_momentum_bot",
            name="MomentumBot",
            family="custom",
            config=config,
            generation=0,
            is_anchor=True,
        )

    def decide(self, obs: RoundObservation) -> AgentAction:
        # Son 2 turda rakip işbirliği yaptıysa ve itibar yüksekse işbirliği
        if not obs.history:
            stance = Stance.COOPERATE if obs.opp_reputation >= 0.45 else Stance.DEFECT
        else:
            recent = obs.history[-2:]
            coop_count = sum(1 for r in recent if r.opp_stance == Stance.COOPERATE)
            if obs.market_event == MarketEvent.TARIFF_SURGE and obs.opp_reputation >= 0.5:
                stance = Stance.COOPERATE
            else:
                stance = Stance.COOPERATE if coop_count >= 1 else Stance.DEFECT

        val = obs.own_resource_value
        mkt = obs.market_price
        edge = val - mkt
        if edge >= 1.2:
            order = safe_trade_order(TradeSide.BUY, 2, val - 1.3, obs, self.config)
        elif edge <= -1.2:
            order = safe_trade_order(TradeSide.SELL, 2, val + 1.3, obs, self.config)
        else:
            order = safe_trade_order(TradeSide.HOLD, 0, mkt, obs, self.config)

        return AgentAction(stance=stance, trade=order)
