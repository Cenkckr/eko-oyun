"""Faz 2 testleri: RL, UCB Bandit, TinyMLP, özel bot yükleyici, sweep ve What-If."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from eko_oyun.agents import (
    QLearningAgent,
    TinyMLPAgent,
    TinyMLPGenome,
    UCBTrader,
    create_advanced_agents,
    load_custom_agents,
)
from eko_oyun.cli import main
from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.desktop.api import DesktopApi
from eko_oyun.engine import MatchEngine
from eko_oyun.sweep import run_multi_seed_sweep, run_what_if_ablation
from eko_oyun.tournament import ArenaRunner


def test_advanced_agents_are_strictly_legal() -> None:
    cfg = GameConfig(rounds_per_match=20)
    engine = MatchEngine(cfg)
    adv = create_advanced_agents(cfg, seed=42)
    assert len(adv) == 3
    for i in range(len(adv)):
        for j in range(i + 1, len(adv)):
            replay = engine.run_match(adv[i], adv[j], seed=500 + i * 17 + j, strict_validation=True)
            assert len(replay.rounds) == 20
    assert isinstance(adv[0], QLearningAgent)
    assert isinstance(adv[1], UCBTrader)
    assert isinstance(adv[2], TinyMLPAgent)


def test_tiny_mlp_genome_crossover_and_mutation_deterministic() -> None:
    ra = random.Random(19)
    rb = random.Random(19)
    g1a = TinyMLPGenome.random_genome(ra)
    g2a = TinyMLPGenome.random_genome(ra)
    ca = TinyMLPGenome.crossover(g1a, g2a, ra).mutate(ra, 0.5, 0.2)

    g1b = TinyMLPGenome.random_genome(rb)
    g2b = TinyMLPGenome.random_genome(rb)
    cb = TinyMLPGenome.crossover(g1b, g2b, rb).mutate(rb, 0.5, 0.2)
    assert ca == cb


def test_custom_agent_loader_loads_sample_momentum_bot() -> None:
    cfg = GameConfig(rounds_per_match=8)
    custom = load_custom_agents(Path("examples/custom_agents"), cfg)
    assert len(custom) == 1
    assert custom[0].name == "MomentumBot"
    assert custom[0].is_anchor is True

    res = ArenaRunner(
        cfg,
        TournamentConfig(format="round_robin", double_round_robin=False),
        EvolutionConfig(seasons=2, evolvable_count=4, eliminate_count=2, seed=11),
        extra_agents=custom,
    ).run()
    assert any(st.name == "MomentumBot" for st in res.seasons[-1].standings)


def test_custom_agent_loader_raises_on_missing_dir(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_custom_agents(tmp_path / "does_not_exist")


def test_multi_seed_sweep_and_what_if_ablation() -> None:
    game_cfg = GameConfig(rounds_per_match=8)
    tour_cfg = TournamentConfig(format="round_robin", double_round_robin=False)
    evo_cfg = EvolutionConfig(seasons=2, evolvable_count=4, eliminate_count=2, include_advanced_agents=True)

    sw = run_multi_seed_sweep(game_cfg, tour_cfg, evo_cfg, seeds=[10, 11, 12])
    assert sw["seed_count"] == 3
    assert len(sw["family_stats"]) >= 4
    champ_sum = sum(f["champion_rate"] for f in sw["family_stats"])
    assert champ_sum == pytest.approx(1.0, abs=1e-2)
    for f in sw["family_stats"]:
        assert f["ci95_elo"] >= 0.0

    what_if = run_what_if_ablation(game_cfg, tour_cfg, evo_cfg, seeds=[10, 11])
    assert len(what_if) == 4


def test_cli_run_advanced_and_sweep_commands(tmp_path: Path) -> None:
    run_dir = tmp_path / "run_adv"
    code = main(
        [
            "run",
            "--seasons",
            "2",
            "--seed",
            "42",
            "--rounds",
            "8",
            "--evolvable",
            "4",
            "--eliminate",
            "2",
            "--advanced-agents",
            "--agent-dir",
            "examples/custom_agents",
            "--output-dir",
            str(run_dir),
        ]
    )
    assert code == 0
    html_txt = (run_dir / "arena_report.html").read_text(encoding="utf-8")
    assert "Evrimsel Soyağacı" in html_txt
    assert "MomentumBot" in html_txt

    sw_dir = tmp_path / "sweep_out"
    sw_code = main(
        [
            "sweep",
            "--seeds",
            "2",
            "--seasons",
            "2",
            "--rounds",
            "6",
            "--evolvable",
            "4",
            "--eliminate",
            "2",
            "--advanced-agents",
            "--what-if",
            "--output-dir",
            str(sw_dir),
        ]
    )
    assert sw_code == 0
    sw_data = json.loads((sw_dir / "sweep_summary.json").read_text(encoding="utf-8"))
    assert len(sw_data["what_if"]) == 4


def test_desktop_api_sweep_and_what_if() -> None:
    api = DesktopApi()
    sw = api.run_sweep({"seed_count": 2, "base_seed": 21, "seasons": 2, "rounds": 6})
    assert sw["ok"] is True
    assert sw["sweep"]["seed_count"] == 2

    wi = api.run_what_if({"seed_count": 2, "base_seed": 21, "seasons": 2, "rounds": 6})
    assert wi["ok"] is True
    assert len(wi["scenarios"]) == 4
