"""Eko Oyun — Ortak ajan arayüzü ve güvenli emir oluşturma yardımcıları."""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import Any

from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, RoundObservation, TradeOrder, TradeSide


class BaseAgent(ABC):
    """Tüm kural tabanlı, istatistiksel ve evrimleşen ajanların ortak taban sınıfı."""

    def __init__(
        self,
        agent_id: str,
        name: str,
        family: str,
        config: GameConfig | None = None,
        *,
        generation: int = 0,
        parents: tuple[str, ...] = (),
        is_anchor: bool = False,
    ) -> None:
        self.agent_id = agent_id
        self.name = name
        self.family = family
        self.config = config or GameConfig()
        self.generation = generation
        self.parents = parents
        self.is_anchor = is_anchor
        self._rng = random.Random(0)

    def reset(self, match_seed: int) -> None:
        """Yeni maç öncesinde ajanın izole RNG ve maç içi hafızasını sıfırlar."""
        self._rng = random.Random(match_seed)

    @abstractmethod
    def decide(self, obs: RoundObservation) -> AgentAction:
        """Eksik-bilgili gözleme göre tur aksiyonunu üretir."""

    def metadata(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "family": self.family,
            "generation": self.generation,
            "parents": list(self.parents),
            "is_anchor": self.is_anchor,
        }


def safe_trade_order(
    side: TradeSide,
    qty: int,
    limit_price: float,
    obs: RoundObservation,
    config: GameConfig,
) -> TradeOrder:
    """Emri fiyat sınırlarına, altın bakiyesine ve envantere göre yasal aralıkta kırpar."""
    if side == TradeSide.HOLD or qty <= 0:
        return TradeOrder(side=TradeSide.HOLD, quantity=0, limit_price=round(obs.market_price, 2))

    price = round(max(config.min_price, min(config.max_price, limit_price)), 2)
    clipped_qty = min(int(qty), config.max_trade_qty)

    if side == TradeSide.BUY:
        if obs.own_gold < price:
            return TradeOrder(
                side=TradeSide.HOLD, quantity=0, limit_price=round(obs.market_price, 2)
            )
        max_affordable = int(obs.own_gold // price)
        clipped_qty = min(clipped_qty, max_affordable)
    elif side == TradeSide.SELL:
        clipped_qty = min(clipped_qty, obs.own_resource_qty)

    if clipped_qty <= 0:
        return TradeOrder(side=TradeSide.HOLD, quantity=0, limit_price=round(obs.market_price, 2))

    return TradeOrder(side=side, quantity=clipped_qty, limit_price=price)
