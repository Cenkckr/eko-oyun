"""Eko Oyun — Deterministik çok ajanlı oyun motoru (İtibar, Üretim Bonusu, Makro Şoklar)."""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Protocol

from eko_oyun.config import GameConfig
from eko_oyun.models import (
    AgentAction,
    MarketEvent,
    MatchReplay,
    PlayerState,
    PublicRoundSummary,
    Resource,
    RoundObservation,
    RoundRecord,
    Signal,
    Stance,
    TradeOrder,
    TradeSide,
)
from eko_oyun.validator import RuleViolationError, validate_action


class ArenaAgent(Protocol):
    """Motorun ihtiyaç duyduğu minimum ajan arayüzü."""

    agent_id: str
    name: str
    family: str

    def reset(self, match_seed: int) -> None: ...

    def decide(self, obs: RoundObservation) -> AgentAction: ...


def _derive_seed(base_seed: int, salt: int) -> int:
    """Bağımsız alt-seed üretir (rakip veya motor RNG'sini etkilemez)."""
    return (base_seed * 1_000_003 + salt * 97_771) & 0xFFFFFFFF


def step_market_price(
    prev_price: float,
    rng: random.Random,
    config: GameConfig,
) -> float:
    """Ortalamaya dönen deterministik piyasa fiyatı adımı."""
    shock = rng.uniform(-config.market_shock_range, config.market_shock_range)
    next_price = (
        prev_price
        + config.market_mean_reversion * (config.base_market_price - prev_price)
        + shock
    )
    return max(config.market_min_price, min(config.market_max_price, round(next_price, 2)))


def sample_market_event(
    round_num: int,
    round_resource: Resource,
    rng: random.Random,
    config: GameConfig,
) -> MarketEvent:
    """Tur başında deterministik makro piyasa şoku örnekler."""
    if not config.market_shocks_enabled or round_num < 2:
        return MarketEvent.NONE
    if rng.random() >= config.market_shock_prob:
        return MarketEvent.NONE
    primary = (
        MarketEvent.ENERGY_CRISIS
        if round_resource == Resource.ENERGY
        else MarketEvent.DATA_BOOM
    )
    return rng.choice((primary, MarketEvent.TARIFF_SURGE, MarketEvent.ENERGY_CRISIS, MarketEvent.DATA_BOOM))


def apply_market_event_price(
    price: float,
    round_resource: Resource,
    event: MarketEvent,
    config: GameConfig,
) -> float:
    """Aktif makro şokun ilgili kaynağın piyasa fiyatına etkisini uygular."""
    if (event == MarketEvent.ENERGY_CRISIS and round_resource == Resource.ENERGY) or (
        event == MarketEvent.DATA_BOOM and round_resource == Resource.DATA
    ):
        shifted = round(price + config.shock_price_delta, 2)
        return max(config.min_price, min(config.max_price, shifted))
    return price


def compute_reputation_tax(reputation: float, config: GameConfig) -> float:
    """Düşük kamusal itibarlı oyunculara uygulanan güvensizlik vergisi."""
    if (
        not config.reputation_enabled
        or config.reputation_tax_threshold <= 0.0
        or reputation >= config.reputation_tax_threshold
    ):
        return 0.0
    ratio = (config.reputation_tax_threshold - reputation) / config.reputation_tax_threshold
    return round(config.reputation_tax_max * max(0.0, min(1.0, ratio)), 4)


def compute_production_bonus(
    player: PlayerState,
    *,
    traded_recently: bool,
    config: GameConfig,
) -> float:
    """Uzmanlaşma (gizli yüksek değerli kaynak birikimi) veya dengeli ticaret bonusu."""
    if not config.production_enabled:
        return 0.0
    if player.v_energy > player.v_data + 1e-6:
        surplus = max(0, player.energy - config.initial_energy)
        return round(min(config.production_bonus, surplus * (config.production_bonus / 4.0)), 4)
    if player.v_data > player.v_energy + 1e-6:
        surplus = max(0, player.data - config.initial_data)
        return round(min(config.production_bonus, surplus * (config.production_bonus / 4.0)), 4)
    return round(config.production_bonus * 0.6, 4) if traded_recently else 0.0


def resolve_round_step(
    state_a: PlayerState,
    state_b: PlayerState,
    action_a: AgentAction,
    action_b: AgentAction,
    *,
    round_num: int,
    round_resource: Resource,
    market_price: float,
    viol_a: Sequence[str],
    viol_b: Sequence[str],
    config: GameConfig,
    rep_a: float | None = None,
    rep_b: float | None = None,
    market_event: MarketEvent = MarketEvent.NONE,
    traded_recently_a: bool = False,
    traded_recently_b: bool = False,
) -> RoundRecord:
    """Tek bir turun ticaret mutabakatını, IPD ödemelerini, şok/itibar ve üretim etkilerini çözer."""
    gold_before_a = state_a.gold
    gold_before_b = state_b.gold

    # Kural ihlali cezaları (non-strict modda)
    if viol_a:
        state_a.violations += 1
        state_a.gold -= config.violation_penalty
    if viol_b:
        state_b.violations += 1
        state_b.gold -= config.violation_penalty

    # 1) Önce doğrulanmış bilateral ticaret mutabakatı uygulanır;
    #    böylece IPD cezası geçerli bir BUY emrinin bakiyesini bozmaz.
    trade_executed = False
    trade_blocked_by_war = False
    trade_qty = 0
    clearing_price: float | None = None
    buyer_id: str | None = None
    exploit_surcharge_paid = 0.0
    shock_trade_bonus_paid = 0.0

    side_a = action_a.trade.side
    side_b = action_b.trade.side
    opposite_sides = (side_a == TradeSide.BUY and side_b == TradeSide.SELL) or (
        side_a == TradeSide.SELL and side_b == TradeSide.BUY
    )
    if opposite_sides:
        if action_a.stance == Stance.DEFECT and action_b.stance == Stance.DEFECT:
            trade_blocked_by_war = True
        else:
            if side_a == TradeSide.BUY:
                buyer_state, seller_state = state_a, state_b
                buyer_order, seller_order = action_a.trade, action_b.trade
            else:
                buyer_state, seller_state = state_b, state_a
                buyer_order, seller_order = action_b.trade, action_a.trade

            if buyer_order.limit_price + 1e-9 >= seller_order.limit_price:
                qty = min(buyer_order.quantity, seller_order.quantity)
                price = round((buyer_order.limit_price + seller_order.limit_price) / 2.0, 4)
                if qty > 0 and buyer_state.gold + 1e-9 >= qty * price:
                    trade_executed = True
                    trade_qty = qty
                    clearing_price = price
                    buyer_id = buyer_state.agent_id
                    buyer_state.gold -= qty * price
                    seller_state.gold += qty * price
                    buyer_state.add_resource(round_resource, qty)
                    seller_state.add_resource(round_resource, -qty)

    # Kıtlık/talep patlamasında likidite sağlayan iki tarafa da bonus
    if trade_executed and (
        (market_event == MarketEvent.ENERGY_CRISIS and round_resource == Resource.ENERGY)
        or (market_event == MarketEvent.DATA_BOOM and round_resource == Resource.DATA)
    ):
        shock_trade_bonus_paid = round(config.shock_trade_bonus * trade_qty, 4)
        state_a.gold += shock_trade_bonus_paid
        state_b.gold += shock_trade_bonus_paid

    # 2) IPD tutum ödemeleri (TARIFF_SURGE sırasında işbirliği +3.0, sömürü ücreti 2x)
    surcharge_rate = (
        config.trade_exploit_surcharge * 2.0
        if market_event == MarketEvent.TARIFF_SURGE
        else config.trade_exploit_surcharge
    )
    if action_a.stance == Stance.COOPERATE and action_b.stance == Stance.COOPERATE:
        coop_bonus = 3.0 if market_event == MarketEvent.TARIFF_SURGE else 0.0
        ipd_a = config.payoff_mutual_coop + coop_bonus
        ipd_b = config.payoff_mutual_coop + coop_bonus
    elif action_a.stance == Stance.DEFECT and action_b.stance == Stance.COOPERATE:
        ipd_a = config.payoff_temptation
        ipd_b = config.payoff_sucker
        if trade_executed:
            exploit_surcharge_paid = surcharge_rate * trade_qty
            state_a.gold += exploit_surcharge_paid
            state_b.gold -= exploit_surcharge_paid
    elif action_a.stance == Stance.COOPERATE and action_b.stance == Stance.DEFECT:
        ipd_a = config.payoff_sucker
        ipd_b = config.payoff_temptation
        if trade_executed:
            exploit_surcharge_paid = surcharge_rate * trade_qty
            state_b.gold += exploit_surcharge_paid
            state_a.gold -= exploit_surcharge_paid
    else:
        ipd_a = config.payoff_mutual_defect
        ipd_b = config.payoff_mutual_defect

    state_a.gold += ipd_a
    state_b.gold += ipd_b

    # 3) Sezon içi kamusal itibar güvensizlik vergisi
    eff_rep_a = config.initial_reputation if rep_a is None else rep_a
    eff_rep_b = config.initial_reputation if rep_b is None else rep_b
    rep_tax_a = compute_reputation_tax(eff_rep_a, config)
    rep_tax_b = compute_reputation_tax(eff_rep_b, config)
    state_a.gold -= rep_tax_a
    state_b.gold -= rep_tax_b

    # 4) Periyodik üretim / uzmanlaşma bonusu
    prod_a = 0.0
    prod_b = 0.0
    if config.production_enabled and round_num % config.production_interval == 0:
        prod_a = compute_production_bonus(
            state_a,
            traded_recently=(traded_recently_a or trade_executed),
            config=config,
        )
        prod_b = compute_production_bonus(
            state_b,
            traded_recently=(traded_recently_b or trade_executed),
            config=config,
        )
        state_a.gold += prod_a
        state_b.gold += prod_b

    gold_delta_a = state_a.gold - gold_before_a
    gold_delta_b = state_b.gold - gold_before_b

    return RoundRecord(
        round_num=round_num,
        round_resource=round_resource,
        market_price=market_price,
        action_a=action_a,
        action_b=action_b,
        trade_executed=trade_executed,
        trade_blocked_by_war=trade_blocked_by_war,
        trade_qty=trade_qty,
        clearing_price=clearing_price,
        buyer_id=buyer_id,
        exploit_surcharge_paid=exploit_surcharge_paid,
        ipd_payoff_a=ipd_a,
        ipd_payoff_b=ipd_b,
        gold_delta_a=gold_delta_a,
        gold_delta_b=gold_delta_b,
        gold_a=state_a.gold,
        energy_a=state_a.energy,
        data_a=state_a.data,
        net_worth_a=state_a.net_worth(),
        gold_b=state_b.gold,
        energy_b=state_b.energy,
        data_b=state_b.data,
        net_worth_b=state_b.net_worth(),
        violations_a=tuple(viol_a),
        violations_b=tuple(viol_b),
        market_event=market_event,
        production_bonus_a=prod_a,
        production_bonus_b=prod_b,
        reputation_tax_a=rep_tax_a,
        reputation_tax_b=rep_tax_b,
        shock_trade_bonus_paid=shock_trade_bonus_paid,
        bluff_a=(action_a.signal == Signal.PEACE and action_a.stance == Stance.DEFECT),
        bluff_b=(action_b.signal == Signal.PEACE and action_b.stance == Stance.DEFECT),
    )


class MatchEngine:
    """Seed destekli, deterministik, eksik-bilgili maç yürütücüsü."""

    def __init__(self, config: GameConfig | None = None) -> None:
        self.config = config or GameConfig()

    def run_match(
        self,
        agent_a: ArenaAgent,
        agent_b: ArenaAgent,
        *,
        seed: int,
        match_id: str = "match-1",
        season: int = 1,
        fixed_valuations: tuple[tuple[float, float], tuple[float, float]] | None = None,
        strict_validation: bool = False,
        rep_a: float | None = None,
        rep_b: float | None = None,
    ) -> MatchReplay:
        cfg = self.config
        rng = random.Random(seed)

        eff_rep_a = cfg.initial_reputation if rep_a is None else rep_a
        eff_rep_b = cfg.initial_reputation if rep_b is None else rep_b

        agent_a.reset(_derive_seed(seed, 1))
        agent_b.reset(_derive_seed(seed, 2))

        if fixed_valuations is not None:
            (v_e_a, v_d_a), (v_e_b, v_d_b) = fixed_valuations
        else:
            v_e_a = rng.choice(cfg.valuation_choices)
            v_d_a = cfg.valuation_sum - v_e_a
            v_e_b = rng.choice(cfg.valuation_choices)
            v_d_b = cfg.valuation_sum - v_e_b

        state_a = PlayerState(
            agent_id=agent_a.agent_id,
            gold=cfg.initial_gold,
            energy=cfg.initial_energy,
            data=cfg.initial_data,
            v_energy=v_e_a,
            v_data=v_d_a,
        )
        state_b = PlayerState(
            agent_id=agent_b.agent_id,
            gold=cfg.initial_gold,
            energy=cfg.initial_energy,
            data=cfg.initial_data,
            v_energy=v_e_b,
            v_data=v_d_b,
        )

        init_nw_a = state_a.net_worth()
        init_nw_b = state_b.net_worth()

        market_prices: dict[Resource, float] = {
            Resource.ENERGY: cfg.base_market_price,
            Resource.DATA: cfg.base_market_price,
        }

        history_a: list[PublicRoundSummary] = []
        history_b: list[PublicRoundSummary] = []
        records: list[RoundRecord] = []

        total_coops = 0
        total_trades_executed = 0
        total_trade_volume = 0
        total_prod_a = 0.0
        total_prod_b = 0.0
        macro_shocks = 0
        bluffs_a = 0
        bluffs_b = 0
        traded_in_cycle = False

        for round_num in range(1, cfg.rounds_per_match + 1):
            round_resource = Resource.ENERGY if round_num % 2 == 1 else Resource.DATA
            base_next_price = step_market_price(market_prices[round_resource], rng, cfg)
            event = sample_market_event(round_num, round_resource, rng, cfg)
            if event != MarketEvent.NONE:
                macro_shocks += 1
            next_price = apply_market_event_price(base_next_price, round_resource, event, cfg)
            market_prices[round_resource] = next_price

            obs_a = RoundObservation(
                round_num=round_num,
                total_rounds=cfg.rounds_per_match,
                round_resource=round_resource,
                market_prices=dict(market_prices),
                own_gold=state_a.gold,
                own_energy=state_a.energy,
                own_data=state_a.data,
                own_valuation={Resource.ENERGY: state_a.v_energy, Resource.DATA: state_a.v_data},
                history=tuple(history_a),
                own_reputation=eff_rep_a,
                opp_reputation=eff_rep_b,
                market_event=event,
            )
            obs_b = RoundObservation(
                round_num=round_num,
                total_rounds=cfg.rounds_per_match,
                round_resource=round_resource,
                market_prices=dict(market_prices),
                own_gold=state_b.gold,
                own_energy=state_b.energy,
                own_data=state_b.data,
                own_valuation={Resource.ENERGY: state_b.v_energy, Resource.DATA: state_b.v_data},
                history=tuple(history_b),
                own_reputation=eff_rep_b,
                opp_reputation=eff_rep_a,
                market_event=event,
            )

            raw_a = agent_a.decide(obs_a)
            raw_b = agent_b.decide(obs_b)

            action_a, viol_a = self._resolve_validation(
                raw_a, state_a, round_resource, next_price, strict_validation
            )
            action_b, viol_b = self._resolve_validation(
                raw_b, state_b, round_resource, next_price, strict_validation
            )

            record = resolve_round_step(
                state_a,
                state_b,
                action_a,
                action_b,
                round_num=round_num,
                round_resource=round_resource,
                market_price=next_price,
                viol_a=viol_a,
                viol_b=viol_b,
                config=cfg,
                rep_a=eff_rep_a,
                rep_b=eff_rep_b,
                market_event=event,
                traded_recently_a=traded_in_cycle,
                traded_recently_b=traded_in_cycle,
            )
            records.append(record)

            if action_a.stance == Stance.COOPERATE:
                total_coops += 1
            if action_b.stance == Stance.COOPERATE:
                total_coops += 1
            if record.trade_executed:
                total_trades_executed += 1
                total_trade_volume += record.trade_qty
                traded_in_cycle = True

            total_prod_a += record.production_bonus_a
            total_prod_b += record.production_bonus_b
            if record.bluff_a:
                bluffs_a += 1
            if record.bluff_b:
                bluffs_b += 1
            if cfg.production_enabled and round_num % cfg.production_interval == 0:
                traded_in_cycle = False

            history_a.append(
                PublicRoundSummary(
                    round_num=round_num,
                    round_resource=round_resource,
                    market_price=next_price,
                    own_stance=action_a.stance,
                    opp_stance=action_b.stance,
                    own_order=action_a.trade,
                    opp_order=action_b.trade,
                    trade_executed=record.trade_executed,
                    trade_qty=record.trade_qty,
                    clearing_price=record.clearing_price,
                    own_round_gold_delta=record.gold_delta_a,
                    opp_round_gold_delta=record.gold_delta_b,
                    own_signal=action_a.signal,
                    opp_signal=action_b.signal,
                )
            )
            history_b.append(
                PublicRoundSummary(
                    round_num=round_num,
                    round_resource=round_resource,
                    market_price=next_price,
                    own_stance=action_b.stance,
                    opp_stance=action_a.stance,
                    own_order=action_b.trade,
                    opp_order=action_a.trade,
                    trade_executed=record.trade_executed,
                    trade_qty=record.trade_qty,
                    clearing_price=record.clearing_price,
                    own_round_gold_delta=record.gold_delta_b,
                    opp_round_gold_delta=record.gold_delta_a,
                    own_signal=action_b.signal,
                    opp_signal=action_a.signal,
                )
            )

        final_nw_a = state_a.net_worth()
        final_nw_b = state_b.net_worth()
        net_gain_a = final_nw_a - init_nw_a
        net_gain_b = final_nw_b - init_nw_b

        if net_gain_a > net_gain_b + cfg.tie_epsilon:
            winner_id: str | None = agent_a.agent_id
        elif net_gain_b > net_gain_a + cfg.tie_epsilon:
            winner_id = agent_b.agent_id
        else:
            winner_id = None

        coop_rate = total_coops / (2.0 * cfg.rounds_per_match)

        return MatchReplay(
            match_id=match_id,
            season=season,
            seed=seed,
            agent_a_id=agent_a.agent_id,
            agent_b_id=agent_b.agent_id,
            agent_a_name=agent_a.name,
            agent_b_name=agent_b.name,
            agent_a_family=agent_a.family,
            agent_b_family=agent_b.family,
            valuations_a=(v_e_a, v_d_a),
            valuations_b=(v_e_b, v_d_b),
            rounds=tuple(records),
            initial_net_worth_a=init_nw_a,
            initial_net_worth_b=init_nw_b,
            final_net_worth_a=final_nw_a,
            final_net_worth_b=final_nw_b,
            net_gain_a=net_gain_a,
            net_gain_b=net_gain_b,
            winner_id=winner_id,
            cooperation_rate=coop_rate,
            total_trades_executed=total_trades_executed,
            total_trade_volume=total_trade_volume,
            total_production_bonus_a=total_prod_a,
            total_production_bonus_b=total_prod_b,
            macro_shocks_triggered=macro_shocks,
            bluffs_a=bluffs_a,
            bluffs_b=bluffs_b,
        )

    def _resolve_validation(
        self,
        action: AgentAction,
        player: PlayerState,
        round_resource: Resource,
        market_price: float,
        strict_validation: bool,
    ) -> tuple[AgentAction, list[str]]:
        errors = validate_action(action, player, round_resource, self.config)
        if not errors:
            return action, []
        if strict_validation:
            raise RuleViolationError(player.agent_id, errors)
        fallback = AgentAction(
            stance=Stance.COOPERATE,
            trade=TradeOrder(side=TradeSide.HOLD, quantity=0, limit_price=market_price),
        )
        return fallback, errors
