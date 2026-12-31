"""Eko Oyun — 4+ oyunculu ortak emir defterli (Double-Auction) Pazar Masası motoru."""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from eko_oyun.agents.base import BaseAgent
from eko_oyun.config import GameConfig
from eko_oyun.engine import (
    _derive_seed,
    apply_market_event_price,
    compute_production_bonus,
    sample_market_event,
    step_market_price,
)
from eko_oyun.models import (
    AgentAction,
    MarketEvent,
    PlayerState,
    PublicRoundSummary,
    Resource,
    RoundObservation,
    Signal,
    Stance,
    TradeOrder,
    TradeSide,
)
from eko_oyun.validator import validate_action


@dataclass(frozen=True)
class MarketTradeFill:
    """Emir defterinde eşleşen tek bir takas işlemi."""

    buyer_id: str
    seller_id: str
    quantity: int
    clearing_price: float
    surcharge_paid: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "buyer_id": self.buyer_id,
            "seller_id": self.seller_id,
            "quantity": self.quantity,
            "clearing_price": round(self.clearing_price, 4),
            "surcharge_paid": round(self.surcharge_paid, 4),
        }


@dataclass(frozen=True)
class MarketTableRoundRecord:
    """Pazar masası tek tur kaydı."""

    round_num: int
    round_resource: Resource
    market_price: float
    market_event: MarketEvent
    actions: dict[str, dict[str, Any]]
    fills: tuple[MarketTradeFill, ...]
    net_worths: dict[str, float]
    golds: dict[str, float]
    energies: dict[str, int]
    datas: dict[str, int]
    bluffs: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "round_num": self.round_num,
            "round_resource": self.round_resource.value,
            "market_price": round(self.market_price, 4),
            "market_event": self.market_event.value,
            "actions": self.actions,
            "fills": [f.to_dict() for f in self.fills],
            "net_worths": {k: round(v, 2) for k, v in self.net_worths.items()},
            "golds": {k: round(v, 2) for k, v in self.golds.items()},
            "energies": dict(self.energies),
            "datas": dict(self.datas),
            "bluffs": list(self.bluffs),
        }


@dataclass(frozen=True)
class MarketTableReplay:
    """Tamamlanan çok oyunculu pazar masası tekrar kaydı."""

    seed: int
    agent_ids: tuple[str, ...]
    agent_names: dict[str, str]
    agent_families: dict[str, str]
    valuations: dict[str, dict[str, float]]
    rounds: tuple[MarketTableRoundRecord, ...]
    standings: tuple[dict[str, Any], ...]
    total_trade_volume: int
    overall_cooperation_rate: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "agent_ids": list(self.agent_ids),
            "agent_names": dict(self.agent_names),
            "agent_families": dict(self.agent_families),
            "valuations": dict(self.valuations),
            "total_trade_volume": self.total_trade_volume,
            "overall_cooperation_rate": round(self.overall_cooperation_rate, 4),
            "standings": [dict(s) for s in self.standings],
            "rounds": [r.to_dict() for r in self.rounds],
        }


class MarketTableEngine:
    """3+ (varsayılan 4) ajanın ortak emir defterinde yarıştığı pazar masası motoru."""

    def __init__(self, config: GameConfig | None = None) -> None:
        self.config = config or GameConfig()

    def run_table(self, agents: Sequence[BaseAgent], *, seed: int = 42) -> MarketTableReplay:
        if len(agents) < 3:
            raise ValueError("Pazar masası için en az 3 ajan gereklidir.")

        cfg = self.config
        rng = random.Random(seed)
        n_agents = len(agents)

        states: dict[str, PlayerState] = {}
        init_nw: dict[str, float] = {}
        histories: dict[str, list[PublicRoundSummary]] = {}
        coop_counts: dict[str, int] = {}
        fill_counts: dict[str, int] = {}
        bluff_counts: dict[str, int] = {}
        traded_in_cycle: dict[str, bool] = {}

        for idx, agent in enumerate(agents):
            agent.reset(_derive_seed(seed, idx + 1))
            v_e = rng.choice(cfg.valuation_choices)
            v_d = cfg.valuation_sum - v_e
            st = PlayerState(
                agent_id=agent.agent_id,
                gold=cfg.initial_gold,
                energy=cfg.initial_energy,
                data=cfg.initial_data,
                v_energy=v_e,
                v_data=v_d,
            )
            states[agent.agent_id] = st
            init_nw[agent.agent_id] = st.net_worth()
            histories[agent.agent_id] = []
            coop_counts[agent.agent_id] = 0
            fill_counts[agent.agent_id] = 0
            bluff_counts[agent.agent_id] = 0
            traded_in_cycle[agent.agent_id] = False

        market_prices: dict[Resource, float] = {
            Resource.ENERGY: cfg.base_market_price,
            Resource.DATA: cfg.base_market_price,
        }
        round_records: list[MarketTableRoundRecord] = []
        total_volume = 0
        total_coop_all = 0

        for round_num in range(1, cfg.rounds_per_match + 1):
            res = Resource.ENERGY if round_num % 2 == 1 else Resource.DATA
            base_p = step_market_price(market_prices[res], rng, cfg)
            event = sample_market_event(round_num, res, rng, cfg)
            mkt_price = apply_market_event_price(base_p, res, event, cfg)
            market_prices[res] = mkt_price

            gold_before = {aid: st.gold for aid, st in states.items()}
            actions: dict[str, AgentAction] = {}
            bluffs_this_round: list[str] = []

            for agent in agents:
                aid = agent.agent_id
                st = states[aid]
                own_rep = (
                    coop_counts[aid] / (round_num - 1)
                    if round_num > 1
                    else cfg.initial_reputation
                )
                other_reps = [
                    (
                        coop_counts[o.agent_id] / (round_num - 1)
                        if round_num > 1
                        else cfg.initial_reputation
                    )
                    for o in agents
                    if o.agent_id != aid
                ]
                opp_rep = sum(other_reps) / len(other_reps)

                obs = RoundObservation(
                    round_num=round_num,
                    total_rounds=cfg.rounds_per_match,
                    round_resource=res,
                    market_prices=dict(market_prices),
                    own_gold=st.gold,
                    own_energy=st.energy,
                    own_data=st.data,
                    own_valuation={Resource.ENERGY: st.v_energy, Resource.DATA: st.v_data},
                    history=tuple(histories[aid]),
                    own_reputation=own_rep,
                    opp_reputation=opp_rep,
                    market_event=event,
                )
                raw = agent.decide(obs)
                errs = validate_action(raw, st, res, cfg)
                if errs:
                    st.violations += 1
                    st.gold -= cfg.violation_penalty
                    act = AgentAction(
                        stance=Stance.COOPERATE,
                        trade=TradeOrder(TradeSide.HOLD, 0, mkt_price),
                    )
                else:
                    act = raw
                actions[aid] = act
                if act.stance == Stance.COOPERATE:
                    coop_counts[aid] += 1
                    total_coop_all += 1
                if act.signal == Signal.PEACE and act.stance == Stance.DEFECT:
                    bluff_counts[aid] += 1
                    bluffs_this_round.append(aid)

            # Double-auction limit order book eşleştirme
            buys: list[tuple[float, str, int]] = []
            sells: list[tuple[float, str, int]] = []
            for aid, act in actions.items():
                if act.trade.side == TradeSide.BUY and act.trade.quantity > 0:
                    buys.append((act.trade.limit_price, aid, act.trade.quantity))
                elif act.trade.side == TradeSide.SELL and act.trade.quantity > 0:
                    sells.append((act.trade.limit_price, aid, act.trade.quantity))

            buys.sort(key=lambda x: (-x[0], x[1]))
            sells.sort(key=lambda x: (x[0], x[1]))
            rem_buy = {aid: qty for _, aid, qty in buys}
            rem_sell = {aid: qty for _, aid, qty in sells}

            fills: list[MarketTradeFill] = []
            surcharge_rate = (
                cfg.trade_exploit_surcharge * 2.0
                if event == MarketEvent.TARIFF_SURGE
                else cfg.trade_exploit_surcharge
            )
            shock_match = (
                (event == MarketEvent.ENERGY_CRISIS and res == Resource.ENERGY)
                or (event == MarketEvent.DATA_BOOM and res == Resource.DATA)
            )

            for b_price, b_id, _ in buys:
                if rem_buy[b_id] <= 0:
                    continue
                for s_price, s_id, _ in sells:
                    if rem_buy[b_id] <= 0:
                        break
                    if s_id == b_id or rem_sell[s_id] <= 0:
                        continue
                    if b_price + 1e-9 < s_price:
                        break
                    # Karşılıklı ihanet eden çiftler takas yapamaz
                    if (
                        actions[b_id].stance == Stance.DEFECT
                        and actions[s_id].stance == Stance.DEFECT
                    ):
                        continue

                    clearing = round((b_price + s_price) / 2.0, 4)
                    b_st = states[b_id]
                    s_st = states[s_id]
                    max_afford = int(max(0.0, b_st.gold) // clearing) if clearing > 0 else 0
                    qty = min(rem_buy[b_id], rem_sell[s_id], max_afford, s_st.resource_qty(res))
                    if qty <= 0:
                        continue

                    rem_buy[b_id] -= qty
                    rem_sell[s_id] -= qty
                    b_st.gold -= qty * clearing
                    s_st.gold += qty * clearing
                    b_st.add_resource(res, qty)
                    s_st.add_resource(res, -qty)
                    fill_counts[b_id] += 1
                    fill_counts[s_id] += 1
                    traded_in_cycle[b_id] = True
                    traded_in_cycle[s_id] = True
                    total_volume += qty

                    if shock_match:
                        bonus = round(cfg.shock_trade_bonus * qty, 4)
                        b_st.gold += bonus
                        s_st.gold += bonus

                    surcharge = 0.0
                    b_def = actions[b_id].stance == Stance.DEFECT
                    s_def = actions[s_id].stance == Stance.DEFECT
                    if b_def and not s_def:
                        surcharge = surcharge_rate * qty
                        b_st.gold += surcharge
                        s_st.gold -= surcharge
                    elif s_def and not b_def:
                        surcharge = surcharge_rate * qty
                        s_st.gold += surcharge
                        b_st.gold -= surcharge

                    fills.append(
                        MarketTradeFill(
                            buyer_id=b_id,
                            seller_id=s_id,
                            quantity=qty,
                            clearing_price=clearing,
                            surcharge_paid=surcharge,
                        )
                    )

            # Ortalama çift-çift IPD ödemeleri
            for agent in agents:
                aid = agent.agent_id
                my_stance = actions[aid].stance
                pay_sum = 0.0
                for other in agents:
                    if other.agent_id == aid:
                        continue
                    o_stance = actions[other.agent_id].stance
                    if my_stance == Stance.COOPERATE and o_stance == Stance.COOPERATE:
                        pay_sum += cfg.payoff_mutual_coop + (
                            3.0 if event == MarketEvent.TARIFF_SURGE else 0.0
                        )
                    elif my_stance == Stance.DEFECT and o_stance == Stance.COOPERATE:
                        pay_sum += cfg.payoff_temptation
                    elif my_stance == Stance.COOPERATE and o_stance == Stance.DEFECT:
                        pay_sum += cfg.payoff_sucker
                    else:
                        pay_sum += cfg.payoff_mutual_defect
                states[aid].gold += pay_sum / max(1, n_agents - 1)

            # Periyodik üretim bonusu
            if cfg.production_enabled and round_num % cfg.production_interval == 0:
                for agent in agents:
                    aid = agent.agent_id
                    bonus = compute_production_bonus(
                        states[aid],
                        traded_recently=traded_in_cycle[aid],
                        config=cfg,
                    )
                    states[aid].gold += bonus
                    traded_in_cycle[aid] = False

            # Gözlem geçmişi özeti
            for agent in agents:
                aid = agent.agent_id
                others_coop = sum(
                    1
                    for o in agents
                    if o.agent_id != aid and actions[o.agent_id].stance == Stance.COOPERATE
                )
                majority_stance = (
                    Stance.COOPERATE if others_coop >= (n_agents - 1) / 2.0 else Stance.DEFECT
                )
                my_fills = [f for f in fills if f.buyer_id == aid or f.seller_id == aid]
                histories[aid].append(
                    PublicRoundSummary(
                        round_num=round_num,
                        round_resource=res,
                        market_price=mkt_price,
                        own_stance=actions[aid].stance,
                        opp_stance=majority_stance,
                        own_order=actions[aid].trade,
                        opp_order=TradeOrder(TradeSide.HOLD, 0, mkt_price),
                        trade_executed=bool(my_fills),
                        trade_qty=sum(f.quantity for f in my_fills),
                        clearing_price=my_fills[0].clearing_price if my_fills else None,
                        own_round_gold_delta=states[aid].gold - gold_before[aid],
                        opp_round_gold_delta=0.0,
                        own_signal=actions[aid].signal,
                        opp_signal=Signal.NONE,
                    )
                )

            round_records.append(
                MarketTableRoundRecord(
                    round_num=round_num,
                    round_resource=res,
                    market_price=mkt_price,
                    market_event=event,
                    actions={aid: act.to_dict() for aid, act in actions.items()},
                    fills=tuple(fills),
                    net_worths={aid: st.net_worth() for aid, st in states.items()},
                    golds={aid: st.gold for aid, st in states.items()},
                    energies={aid: st.energy for aid, st in states.items()},
                    datas={aid: st.data for aid, st in states.items()},
                    bluffs=tuple(bluffs_this_round),
                )
            )

        standings_list: list[dict[str, Any]] = []
        for agent in agents:
            aid = agent.agent_id
            st = states[aid]
            nw = st.net_worth()
            standings_list.append(
                {
                    "rank": 0,
                    "agent_id": aid,
                    "name": agent.name,
                    "family": agent.family,
                    "initial_net_worth": round(init_nw[aid], 2),
                    "final_net_worth": round(nw, 2),
                    "net_gain": round(nw - init_nw[aid], 2),
                    "cooperation_rate": round(coop_counts[aid] / cfg.rounds_per_match, 4),
                    "trades_filled": fill_counts[aid],
                    "bluffs": bluff_counts[aid],
                }
            )
        standings_list.sort(key=lambda x: float(x["net_gain"]), reverse=True)
        for idx, row in enumerate(standings_list, start=1):
            row["rank"] = idx

        return MarketTableReplay(
            seed=seed,
            agent_ids=tuple(a.agent_id for a in agents),
            agent_names={a.agent_id: a.name for a in agents},
            agent_families={a.agent_id: a.family for a in agents},
            valuations={
                aid: {"energy": st.v_energy, "data": st.v_data} for aid, st in states.items()
            },
            rounds=tuple(round_records),
            standings=tuple(standings_list),
            total_trade_volume=total_volume,
            overall_cooperation_rate=total_coop_all / (n_agents * cfg.rounds_per_match),
        )
