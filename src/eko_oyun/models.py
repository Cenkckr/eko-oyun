"""Eko Oyun — Çekirdek veri modelleri (eksik bilgi sınırı dahil)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class Stance(StrEnum):
    """Tur içi IPD tutumu."""

    COOPERATE = "COOPERATE"
    DEFECT = "DEFECT"


class TradeSide(StrEnum):
    """Bilateral kaynak emri yönü."""

    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class Resource(StrEnum):
    """Ticaret edilen kaynak türleri."""

    ENERGY = "energy"
    DATA = "data"


class MarketEvent(StrEnum):
    """Tur başında tüm oyunculara duyurulan makro piyasa şoku."""

    NONE = "none"
    ENERGY_CRISIS = "energy_crisis"
    DATA_BOOM = "data_boom"
    TARIFF_SURGE = "tariff_surge"


class Signal(StrEnum):
    """Tur içi opsiyonel Cheap Talk / blöf niyet sinyali."""

    NONE = "none"
    PEACE = "peace"
    AGGRESSIVE = "aggressive"
    SEEK_ENERGY = "seek_energy"
    SEEK_DATA = "seek_data"


@dataclass(frozen=True)
class TradeOrder:
    """Bir ajanın tur için verdiği kaynak alım/satım emri."""

    side: TradeSide
    quantity: int = 0
    limit_price: float = 10.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "side": self.side.value,
            "quantity": self.quantity,
            "limit_price": round(self.limit_price, 4),
        }


@dataclass(frozen=True)
class AgentAction:
    """Bir ajanın tek turdaki tam aksiyonu."""

    stance: Stance
    trade: TradeOrder
    signal: Signal = Signal.NONE

    def to_dict(self) -> dict[str, Any]:
        return {
            "stance": self.stance.value,
            "trade": self.trade.to_dict(),
            "signal": self.signal.value,
        }


@dataclass
class PlayerState:
    """Motor içi tam oyuncu durumu (rakibe asla doğrudan açılmaz)."""

    agent_id: str
    gold: float
    energy: int
    data: int
    v_energy: float
    v_data: float
    violations: int = 0

    def resource_qty(self, resource: Resource) -> int:
        return self.energy if resource == Resource.ENERGY else self.data

    def add_resource(self, resource: Resource, delta: int) -> None:
        if resource == Resource.ENERGY:
            self.energy += delta
        else:
            self.data += delta

    def private_value(self, resource: Resource) -> float:
        return self.v_energy if resource == Resource.ENERGY else self.v_data

    def net_worth(self) -> float:
        return self.gold + self.energy * self.v_energy + self.data * self.v_data


@dataclass(frozen=True)
class PublicRoundSummary:
    """Ajanın geçmiş turlarda gözlemleyebildiği sınırlı bilgiler."""

    round_num: int
    round_resource: Resource
    market_price: float
    own_stance: Stance
    opp_stance: Stance
    own_order: TradeOrder
    opp_order: TradeOrder
    trade_executed: bool
    trade_qty: int
    clearing_price: float | None
    own_round_gold_delta: float
    opp_round_gold_delta: float
    own_signal: Signal = Signal.NONE
    opp_signal: Signal = Signal.NONE


@dataclass(frozen=True)
class RoundObservation:
    """Ajanın karar verirken gördüğü eksik-bilgili gözlem.

    Rakibin gizli değerlemesi (v_energy, v_data), altın ve envanter miktarları
    kesinlikle bu nesneye dahil edilmez.
    """

    round_num: int
    total_rounds: int
    round_resource: Resource
    market_prices: dict[Resource, float]
    own_gold: float
    own_energy: int
    own_data: int
    own_valuation: dict[Resource, float]
    history: tuple[PublicRoundSummary, ...]
    own_reputation: float = 0.65
    opp_reputation: float = 0.65
    market_event: MarketEvent = MarketEvent.NONE

    @property
    def market_price(self) -> float:
        return self.market_prices[self.round_resource]

    @property
    def own_resource_qty(self) -> int:
        return self.own_energy if self.round_resource == Resource.ENERGY else self.own_data

    @property
    def own_resource_value(self) -> float:
        return self.own_valuation[self.round_resource]


@dataclass(frozen=True)
class RoundRecord:
    """Motor tarafından üretilen tam tur kaydı (replay için)."""

    round_num: int
    round_resource: Resource
    market_price: float
    action_a: AgentAction
    action_b: AgentAction
    trade_executed: bool
    trade_blocked_by_war: bool
    trade_qty: int
    clearing_price: float | None
    buyer_id: str | None
    exploit_surcharge_paid: float
    ipd_payoff_a: float
    ipd_payoff_b: float
    gold_delta_a: float
    gold_delta_b: float
    gold_a: float
    energy_a: int
    data_a: int
    net_worth_a: float
    gold_b: float
    energy_b: int
    data_b: int
    net_worth_b: float
    violations_a: tuple[str, ...]
    violations_b: tuple[str, ...]
    market_event: MarketEvent = MarketEvent.NONE
    production_bonus_a: float = 0.0
    production_bonus_b: float = 0.0
    reputation_tax_a: float = 0.0
    reputation_tax_b: float = 0.0
    shock_trade_bonus_paid: float = 0.0
    bluff_a: bool = False
    bluff_b: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "round_num": self.round_num,
            "round_resource": self.round_resource.value,
            "market_price": round(self.market_price, 4),
            "market_event": self.market_event.value,
            "action_a": self.action_a.to_dict(),
            "action_b": self.action_b.to_dict(),
            "trade_executed": self.trade_executed,
            "trade_blocked_by_war": self.trade_blocked_by_war,
            "trade_qty": self.trade_qty,
            "clearing_price": (
                round(self.clearing_price, 4) if self.clearing_price is not None else None
            ),
            "buyer_id": self.buyer_id,
            "exploit_surcharge_paid": round(self.exploit_surcharge_paid, 4),
            "shock_trade_bonus_paid": round(self.shock_trade_bonus_paid, 4),
            "production_bonus_a": round(self.production_bonus_a, 4),
            "production_bonus_b": round(self.production_bonus_b, 4),
            "reputation_tax_a": round(self.reputation_tax_a, 4),
            "reputation_tax_b": round(self.reputation_tax_b, 4),
            "bluff_a": self.bluff_a,
            "bluff_b": self.bluff_b,
            "ipd_payoff_a": round(self.ipd_payoff_a, 4),
            "ipd_payoff_b": round(self.ipd_payoff_b, 4),
            "gold_delta_a": round(self.gold_delta_a, 4),
            "gold_delta_b": round(self.gold_delta_b, 4),
            "gold_a": round(self.gold_a, 4),
            "energy_a": self.energy_a,
            "data_a": self.data_a,
            "net_worth_a": round(self.net_worth_a, 4),
            "gold_b": round(self.gold_b, 4),
            "energy_b": self.energy_b,
            "data_b": self.data_b,
            "net_worth_b": round(self.net_worth_b, 4),
            "violations_a": list(self.violations_a),
            "violations_b": list(self.violations_b),
        }


@dataclass(frozen=True)
class MatchReplay:
    """Tamamlanan bir maçın deterministik tekrar kaydı."""

    match_id: str
    season: int
    seed: int
    agent_a_id: str
    agent_b_id: str
    agent_a_name: str
    agent_b_name: str
    agent_a_family: str
    agent_b_family: str
    valuations_a: tuple[float, float]
    valuations_b: tuple[float, float]
    rounds: tuple[RoundRecord, ...]
    initial_net_worth_a: float
    initial_net_worth_b: float
    final_net_worth_a: float
    final_net_worth_b: float
    net_gain_a: float
    net_gain_b: float
    winner_id: str | None
    cooperation_rate: float
    total_trades_executed: int
    total_trade_volume: int
    total_production_bonus_a: float = 0.0
    total_production_bonus_b: float = 0.0
    macro_shocks_triggered: int = 0
    bluffs_a: int = 0
    bluffs_b: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "match_id": self.match_id,
            "season": self.season,
            "seed": self.seed,
            "agent_a_id": self.agent_a_id,
            "agent_b_id": self.agent_b_id,
            "agent_a_name": self.agent_a_name,
            "agent_b_name": self.agent_b_name,
            "agent_a_family": self.agent_a_family,
            "agent_b_family": self.agent_b_family,
            "valuations_a": {
                "energy": round(self.valuations_a[0], 4),
                "data": round(self.valuations_a[1], 4),
            },
            "valuations_b": {
                "energy": round(self.valuations_b[0], 4),
                "data": round(self.valuations_b[1], 4),
            },
            "initial_net_worth_a": round(self.initial_net_worth_a, 4),
            "initial_net_worth_b": round(self.initial_net_worth_b, 4),
            "final_net_worth_a": round(self.final_net_worth_a, 4),
            "final_net_worth_b": round(self.final_net_worth_b, 4),
            "net_gain_a": round(self.net_gain_a, 4),
            "net_gain_b": round(self.net_gain_b, 4),
            "winner_id": self.winner_id,
            "cooperation_rate": round(self.cooperation_rate, 4),
            "total_trades_executed": self.total_trades_executed,
            "total_trade_volume": self.total_trade_volume,
            "total_production_bonus_a": round(self.total_production_bonus_a, 4),
            "total_production_bonus_b": round(self.total_production_bonus_b, 4),
            "macro_shocks_triggered": self.macro_shocks_triggered,
            "bluffs_a": self.bluffs_a,
            "bluffs_b": self.bluffs_b,
            "rounds": [r.to_dict() for r in self.rounds],
        }
