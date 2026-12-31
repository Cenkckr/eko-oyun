"""Eko Oyun — Aksiyon kural doğrulayıcısı."""

from __future__ import annotations

import math

from eko_oyun.config import GameConfig
from eko_oyun.models import AgentAction, PlayerState, Resource, Stance, TradeOrder, TradeSide


class RuleViolationError(ValueError):
    """Katı doğrulama modunda geçersiz ajan aksiyonu için fırlatılır."""

    def __init__(self, agent_id: str, errors: list[str]) -> None:
        self.agent_id = agent_id
        self.errors = list(errors)
        super().__init__(f"{agent_id} kural ihlali: {'; '.join(self.errors)}")


def validate_action(
    action: AgentAction,
    player: PlayerState,
    round_resource: Resource,
    config: GameConfig,
) -> list[str]:
    """Verilen aksiyonun oyun kurallarına uygunluğunu kontrol eder.

    Hata yoksa boş liste, ihlal varsa okunabilir hata mesajları döner.
    """
    errors: list[str] = []

    if not isinstance(action, AgentAction):
        return ["Aksiyon AgentAction örneği olmalıdır."]

    if not isinstance(action.stance, Stance):
        errors.append(f"Geçersiz tutum: {action.stance!r}")

    trade = action.trade
    if not isinstance(trade, TradeOrder):
        errors.append("trade alanı TradeOrder örneği olmalıdır.")
        return errors

    if not isinstance(trade.side, TradeSide):
        errors.append(f"Geçersiz emir yönü: {trade.side!r}")
        return errors

    if isinstance(trade.quantity, bool) or not isinstance(trade.quantity, int):
        errors.append(f"quantity tam sayı olmalıdır: {trade.quantity!r}")
        return errors

    if not (0 <= trade.quantity <= config.max_trade_qty):
        errors.append(
            f"quantity [0, {config.max_trade_qty}] aralığında olmalıdır: {trade.quantity}"
        )

    if trade.side == TradeSide.HOLD:
        if trade.quantity != 0:
            errors.append(f"HOLD emrinde quantity 0 olmalıdır: {trade.quantity}")
        return errors

    # BUY veya SELL kuralları
    if trade.quantity < 1:
        errors.append(f"{trade.side.value} emrinde quantity en az 1 olmalıdır.")

    if isinstance(trade.limit_price, bool) or not isinstance(trade.limit_price, (int, float)):
        errors.append(f"limit_price sayısal olmalıdır: {trade.limit_price!r}")
        return errors

    if not math.isfinite(trade.limit_price):
        errors.append(f"limit_price sonlu olmalıdır: {trade.limit_price!r}")
        return errors

    if not (config.min_price - 1e-9 <= trade.limit_price <= config.max_price + 1e-9):
        errors.append(
            f"limit_price [{config.min_price}, {config.max_price}] aralığında olmalıdır: "
            f"{trade.limit_price}"
        )

    if trade.side == TradeSide.BUY:
        required_gold = trade.quantity * trade.limit_price
        if required_gold > player.gold + 1e-9:
            errors.append(
                f"Yetersiz altın: gerekli={required_gold:.2f}, mevcut={player.gold:.2f}"
            )
    elif trade.side == TradeSide.SELL:
        available_qty = player.resource_qty(round_resource)
        if trade.quantity > available_qty:
            errors.append(
                f"Yetersiz {round_resource.value}: satılmak istenen={trade.quantity}, "
                f"mevcut={available_qty}"
            )

    return errors


def assert_valid_action(
    action: AgentAction,
    player: PlayerState,
    round_resource: Resource,
    config: GameConfig,
) -> None:
    """Kural ihlali varsa RuleViolationError fırlatır."""
    errors = validate_action(action, player, round_resource, config)
    if errors:
        raise RuleViolationError(player.agent_id, errors)
