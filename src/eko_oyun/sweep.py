"""Eko Oyun — Çoklu-seed istatistiksel kıyaslama (sweep) ve What-If duyarlılık analizi."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from eko_oyun.agents import load_custom_agents
from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.tournament import ArenaRunner


def _mean_std_ci95(values: Sequence[float]) -> tuple[float, float, float]:
    n = len(values)
    if n == 0:
        return 0.0, 0.0, 0.0
    mean = sum(values) / n
    if n == 1:
        return mean, 0.0, 0.0
    var = sum((x - mean) ** 2 for x in values) / (n - 1)
    std = math.sqrt(var)
    ci95 = 1.96 * std / math.sqrt(n)
    return mean, std, ci95


def run_multi_seed_sweep(
    game_config: GameConfig,
    tournament_config: TournamentConfig,
    evolution_config: EvolutionConfig,
    *,
    seeds: Sequence[int],
    custom_agent_dir: Path | None = None,
) -> dict[str, Any]:
    """Aynı konfigürasyonu birden çok seed üzerinde koşturup güven aralıklı özet üretir."""
    agent_elos: dict[str, list[float]] = defaultdict(list)
    agent_gains: dict[str, list[float]] = defaultdict(list)
    agent_coops: dict[str, list[float]] = defaultdict(list)
    agent_wins: dict[str, int] = defaultdict(int)
    agent_meta: dict[str, dict[str, Any]] = {}

    family_elos: dict[str, list[float]] = defaultdict(list)
    family_coops: dict[str, list[float]] = defaultdict(list)
    family_champs: dict[str, int] = defaultdict(int)

    seed_runs: list[dict[str, Any]] = []
    final_coops: list[float] = []
    final_vols: list[float] = []

    for seed in seeds:
        extra = (
            load_custom_agents(custom_agent_dir, game_config)
            if custom_agent_dir is not None
            else None
        )
        evo_cfg = replace(evolution_config, seed=int(seed))
        result = ArenaRunner(
            game_config, tournament_config, evo_cfg, extra_agents=extra
        ).run()
        final_s = result.seasons[-1]
        champ = final_s.standings[0]

        coop = float(final_s.meta.get("cooperation_rate", 0.0))
        vol = int(final_s.meta.get("total_trade_volume", 0))
        final_coops.append(coop)
        final_vols.append(float(vol))

        family_champs[champ.family] += 1
        agent_wins[champ.agent_id] += 1

        # Aile bazlı toparlama (seed başına her ailenin en yüksek Elo ortalaması)
        fam_elo_bucket: dict[str, list[float]] = defaultdict(list)
        fam_coop_bucket: dict[str, list[float]] = defaultdict(list)
        for st in final_s.standings:
            fam_elo_bucket[st.family].append(st.elo)
            fam_coop_bucket[st.family].append(st.cooperation_rate)
            if st.is_anchor:
                agent_elos[st.agent_id].append(st.elo)
                agent_gains[st.agent_id].append(st.avg_net_gain)
                agent_coops[st.agent_id].append(st.cooperation_rate)
                agent_meta[st.agent_id] = {
                    "name": st.name,
                    "family": st.family,
                }

        for fam, vals in fam_elo_bucket.items():
            family_elos[fam].append(sum(vals) / len(vals))
            family_coops[fam].append(sum(fam_coop_bucket[fam]) / len(fam_coop_bucket[fam]))

        seed_runs.append(
            {
                "seed": int(seed),
                "champion": champ.name,
                "champion_family": champ.family,
                "champion_elo": round(champ.elo, 2),
                "final_cooperation_rate": round(coop, 4),
                "final_trade_volume": vol,
            }
        )

    n_seeds = max(1, len(seeds))

    agent_stats: list[dict[str, Any]] = []
    for aid, elos in agent_elos.items():
        m_elo, s_elo, ci = _mean_std_ci95(elos)
        m_gain, _, _ = _mean_std_ci95(agent_gains[aid])
        m_coop, _, _ = _mean_std_ci95(agent_coops[aid])
        meta = agent_meta[aid]
        agent_stats.append(
            {
                "agent_id": aid,
                "name": meta["name"],
                "family": meta["family"],
                "mean_elo": round(m_elo, 2),
                "std_elo": round(s_elo, 2),
                "ci95_elo": round(ci, 2),
                "mean_avg_gain": round(m_gain, 2),
                "mean_coop_rate": round(m_coop, 4),
                "champion_rate": round(agent_wins[aid] / n_seeds, 4),
                "runs": len(elos),
            }
        )
    agent_stats.sort(key=lambda x: x["mean_elo"], reverse=True)

    family_stats: list[dict[str, Any]] = []
    for fam, elos in family_elos.items():
        m_elo, s_elo, ci = _mean_std_ci95(elos)
        m_coop, _, _ = _mean_std_ci95(family_coops[fam])
        family_stats.append(
            {
                "family": fam,
                "mean_elo": round(m_elo, 2),
                "std_elo": round(s_elo, 2),
                "ci95_elo": round(ci, 2),
                "mean_coop_rate": round(m_coop, 4),
                "champion_rate": round(family_champs[fam] / n_seeds, 4),
            }
        )
    family_stats.sort(key=lambda x: x["mean_elo"], reverse=True)

    m_coop_all, _, _ = _mean_std_ci95(final_coops)
    m_vol_all, _, _ = _mean_std_ci95(final_vols)

    return {
        "seeds": [int(s) for s in seeds],
        "seed_count": len(seeds),
        "overall": {
            "mean_final_cooperation_rate": round(m_coop_all, 4),
            "mean_final_trade_volume": round(m_vol_all, 2),
        },
        "family_stats": family_stats,
        "agent_stats": agent_stats,
        "seed_runs": seed_runs,
    }


def run_what_if_ablation(
    base_game_config: GameConfig,
    tournament_config: TournamentConfig,
    evolution_config: EvolutionConfig,
    *,
    seeds: Sequence[int],
) -> list[dict[str, Any]]:
    """4 farklı ekonomi kuralı senaryosunu aynı seed'lerde karşılaştırır."""
    scenarios: list[tuple[str, GameConfig]] = [
        ("Varsayılan (Tam Ekonomi)", base_game_config),
        ("İtibar Kapalı", replace(base_game_config, reputation_enabled=False)),
        ("Üretim Bonusu Kapalı", replace(base_game_config, production_enabled=False)),
        ("Yüksek Sömürü Ücreti (5.0)", replace(base_game_config, trade_exploit_surcharge=5.0)),
    ]

    results: list[dict[str, Any]] = []
    for label, cfg in scenarios:
        sw = run_multi_seed_sweep(cfg, tournament_config, evolution_config, seeds=seeds)
        top_fam = sw["family_stats"][0] if sw["family_stats"] else {}
        results.append(
            {
                "scenario": label,
                "mean_coop_rate": sw["overall"]["mean_final_cooperation_rate"],
                "mean_final_volume": sw["overall"]["mean_final_trade_volume"],
                "top_family": top_fam.get("family", "—"),
                "top_family_elo": top_fam.get("mean_elo", 0.0),
                "top_family_champ_rate": top_fam.get("champion_rate", 0.0),
            }
        )
    return results
