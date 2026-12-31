"""Eko Oyun — Meta analizi, başa baş matris ve genom kayması hesaplayıcıları."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import fields
from typing import Any

from eko_oyun.agents.base import BaseAgent
from eko_oyun.agents.evolutionary import GenomeAgent, StrategyGenome
from eko_oyun.models import MatchReplay


def compute_head_to_head(
    replays: Sequence[MatchReplay],
    agent_ids: Sequence[str],
) -> dict[str, dict[str, dict[str, float | int]]]:
    """Ajan x ajan kazanma/beraberlik/kaybetme ve ortalama net kazanç matrisi."""
    matrix: dict[str, dict[str, dict[str, float | int]]] = {}
    for row_id in agent_ids:
        matrix[row_id] = {}
        for col_id in agent_ids:
            matrix[row_id][col_id] = {
                "wins": 0,
                "draws": 0,
                "losses": 0,
                "matches": 0,
                "win_rate": 0.0,
                "net_gain_sum": 0.0,
                "avg_net_gain": 0.0,
            }

    id_set = set(agent_ids)
    for r in replays:
        if r.agent_a_id not in id_set or r.agent_b_id not in id_set:
            continue
        cell_ab = matrix[r.agent_a_id][r.agent_b_id]
        cell_ba = matrix[r.agent_b_id][r.agent_a_id]

        cell_ab["matches"] = int(cell_ab["matches"]) + 1
        cell_ba["matches"] = int(cell_ba["matches"]) + 1
        cell_ab["net_gain_sum"] = float(cell_ab["net_gain_sum"]) + r.net_gain_a
        cell_ba["net_gain_sum"] = float(cell_ba["net_gain_sum"]) + r.net_gain_b

        if r.winner_id == r.agent_a_id:
            cell_ab["wins"] = int(cell_ab["wins"]) + 1
            cell_ba["losses"] = int(cell_ba["losses"]) + 1
        elif r.winner_id == r.agent_b_id:
            cell_ba["wins"] = int(cell_ba["wins"]) + 1
            cell_ab["losses"] = int(cell_ab["losses"]) + 1
        else:
            cell_ab["draws"] = int(cell_ab["draws"]) + 1
            cell_ba["draws"] = int(cell_ba["draws"]) + 1

    for row_id in agent_ids:
        for col_id in agent_ids:
            cell = matrix[row_id][col_id]
            m = int(cell["matches"])
            if m > 0:
                score = int(cell["wins"]) + 0.5 * int(cell["draws"])
                cell["win_rate"] = round(score / m, 4)
                cell["avg_net_gain"] = round(float(cell["net_gain_sum"]) / m, 2)
            del cell["net_gain_sum"]

    return matrix


def compute_family_matrix(
    replays: Sequence[MatchReplay],
) -> dict[str, dict[str, dict[str, float | int]]]:
    """Strateji ailesi (rule_based, statistical, evolutionary) bazlı galibiyet matrisi."""
    families = sorted(
        {r.agent_a_family for r in replays} | {r.agent_b_family for r in replays}
    )
    matrix: dict[str, dict[str, dict[str, float | int]]] = {
        fa: {
            fb: {
                "wins": 0,
                "draws": 0,
                "losses": 0,
                "matches": 0,
                "win_rate": 0.0,
            }
            for fb in families
        }
        for fa in families
    }

    for r in replays:
        fa, fb = r.agent_a_family, r.agent_b_family
        c_ab = matrix[fa][fb]
        c_ba = matrix[fb][fa]
        c_ab["matches"] = int(c_ab["matches"]) + 1
        c_ba["matches"] = int(c_ba["matches"]) + 1

        if r.winner_id == r.agent_a_id:
            c_ab["wins"] = int(c_ab["wins"]) + 1
            c_ba["losses"] = int(c_ba["losses"]) + 1
        elif r.winner_id == r.agent_b_id:
            c_ba["wins"] = int(c_ba["wins"]) + 1
            c_ab["losses"] = int(c_ab["losses"]) + 1
        else:
            c_ab["draws"] = int(c_ab["draws"]) + 1
            c_ba["draws"] = int(c_ba["draws"]) + 1

    for fa in families:
        for fb in families:
            c = matrix[fa][fb]
            m = int(c["matches"])
            if m > 0:
                score = int(c["wins"]) + 0.5 * int(c["draws"])
                c["win_rate"] = round(score / m, 4)
    return matrix


def compute_average_genome(agents: Sequence[BaseAgent]) -> dict[str, float]:
    """Aktif evrimleşen ajan havuzunun ortalama gen değerlerini hesaplar."""
    evo_agents = [a for a in agents if isinstance(a, GenomeAgent)]
    if not evo_agents:
        return {}
    sums: dict[str, float] = defaultdict(float)
    gene_names = [f.name for f in fields(StrategyGenome)]
    for agent in evo_agents:
        for name in gene_names:
            sums[name] += float(getattr(agent.genome, name))
    n = float(len(evo_agents))
    return {name: round(sums[name] / n, 4) for name in gene_names}


def compute_season_meta(
    season: int,
    replays: Sequence[MatchReplay],
    agents: Sequence[BaseAgent],
) -> dict[str, Any]:
    """Tek bir sezon için ekonomi, işbirliği, karşıt-eşleşme ve genom meta özeti."""
    if not replays:
        return {
            "season": season,
            "match_count": 0,
            "cooperation_rate": 0.0,
            "avg_trades_per_match": 0.0,
            "total_trade_volume": 0,
            "avg_net_gain": 0.0,
            "top_counters": [],
            "avg_genome": compute_average_genome(agents),
        }

    total_rounds = sum(len(r.rounds) for r in replays)
    total_trades = sum(r.total_trades_executed for r in replays)
    total_volume = sum(r.total_trade_volume for r in replays)
    total_prod = sum(r.total_production_bonus_a + r.total_production_bonus_b for r in replays)
    total_shocks = sum(r.macro_shocks_triggered for r in replays)
    avg_coop = sum(r.cooperation_rate for r in replays) / len(replays)
    avg_gain = sum((r.net_gain_a + r.net_gain_b) / 2.0 for r in replays) / len(replays)
    trade_rate = (total_trades / total_rounds) if total_rounds > 0 else 0.0

    # En keskin karşıt-eşleşmeler (en az 2 maç)
    name_by_id = {a.agent_id: a.name for a in agents}
    h2h = compute_head_to_head(replays, [a.agent_id for a in agents])
    counters: list[dict[str, Any]] = []
    for aid in name_by_id:
        for bid in name_by_id:
            if aid == bid:
                continue
            cell = h2h[aid][bid]
            m = int(cell["matches"])
            wr = float(cell["win_rate"])
            if m >= 2 and wr >= 0.75:
                counters.append(
                    {
                        "winner": name_by_id[aid],
                        "loser": name_by_id[bid],
                        "win_rate": wr,
                        "matches": m,
                    }
                )
    counters.sort(key=lambda x: (x["win_rate"], x["matches"]), reverse=True)

    return {
        "season": season,
        "match_count": len(replays),
        "cooperation_rate": round(avg_coop, 4),
        "bilateral_trade_rate": round(trade_rate, 4),
        "avg_trades_per_match": round(total_trades / len(replays), 2),
        "total_trade_volume": total_volume,
        "total_production_bonus": round(total_prod, 2),
        "macro_shocks_triggered": total_shocks,
        "avg_net_gain": round(avg_gain, 2),
        "top_counters": counters[:5],
        "avg_genome": compute_average_genome(agents),
    }
