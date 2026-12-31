"""Faz A (v3) testleri: Kalıcı QLearner v2, nöro-evrim havuzu, Cheap Talk blöf, 4'lü Pazar ve Bot Studio."""

from __future__ import annotations

from pathlib import Path

from eko_oyun.agents import (
    BayesianMerchant,
    FairTrader,
    QLearningAgent,
    SharkBot,
    UCBTrader,
    load_custom_agents,
)
from eko_oyun.cli import main
from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.desktop.studio import (
    STUDIO_PRESETS,
    delete_custom_bot,
    list_custom_bots,
    save_custom_genome_bot,
)
from eko_oyun.engine import MatchEngine
from eko_oyun.market_table import MarketTableEngine
from eko_oyun.tournament import ArenaRunner


def test_qlearner_v2_persists_memory_across_matches() -> None:
    cfg = GameConfig(rounds_per_match=12)
    engine = MatchEngine(cfg)
    ql = QLearningAgent(config=cfg, persistent_learning=True)
    opp = SharkBot(config=cfg)

    engine.run_match(ql, opp, seed=10, strict_validation=True)
    size_after_1 = ql.q_table_size()
    assert size_after_1 > 0

    engine.run_match(ql, opp, seed=11, strict_validation=True)
    assert ql.q_table_size() >= size_after_1

    ql.reset_memory()
    assert ql.q_table_size() == 0


def test_cheap_talk_bluffs_recorded_and_bayesian_penalizes() -> None:
    cfg = GameConfig(rounds_per_match=12)
    engine = MatchEngine(cfg)
    shark = SharkBot(config=cfg)
    fair = FairTrader(config=cfg)
    replay = engine.run_match(shark, fair, seed=42, strict_validation=True)
    assert replay.bluffs_a > 0
    assert replay.bluffs_b == 0

    bayes = BayesianMerchant(config=cfg)
    engine.run_match(SharkBot(config=cfg), bayes, seed=42, strict_validation=True)
    assert bayes.coop_probability_estimate() < 0.45


def test_neuro_and_mixed_evolution_modes() -> None:
    game_cfg = GameConfig(rounds_per_match=10)
    tour_cfg = TournamentConfig(format="round_robin", double_round_robin=False)

    res_n1 = ArenaRunner(
        game_cfg,
        tour_cfg,
        EvolutionConfig(seasons=3, evolvable_count=4, eliminate_count=2, seed=7, evo_mode="neuro"),
    ).run()
    res_n2 = ArenaRunner(
        game_cfg,
        tour_cfg,
        EvolutionConfig(seasons=3, evolvable_count=4, eliminate_count=2, seed=7, evo_mode="neuro"),
    ).run()
    assert res_n1.to_summary_dict() == res_n2.to_summary_dict()
    assert any(st.name.startswith("Neuro-G") for st in res_n1.seasons[-1].standings)

    res_m = ArenaRunner(
        game_cfg,
        tour_cfg,
        EvolutionConfig(seasons=3, evolvable_count=4, eliminate_count=2, seed=9, evo_mode="mixed"),
    ).run()
    families = {st.family for st in res_m.seasons[0].standings}
    assert "evolutionary" in families
    assert "neuro_evolution" in families


def test_four_player_market_table_deterministic() -> None:
    cfg = GameConfig(rounds_per_match=12)
    engine = MarketTableEngine(cfg)
    agents_1 = [FairTrader(config=cfg), SharkBot(config=cfg), BayesianMerchant(config=cfg), UCBTrader(config=cfg)]
    agents_2 = [FairTrader(config=cfg), SharkBot(config=cfg), BayesianMerchant(config=cfg), UCBTrader(config=cfg)]

    r1 = engine.run_table(agents_1, seed=42)
    r2 = engine.run_table(agents_2, seed=42)
    assert r1.to_dict() == r2.to_dict()
    assert len(r1.standings) == 4
    assert r1.total_trade_volume > 0


def test_bot_studio_save_load_list_and_delete(tmp_path: Path) -> None:
    genes = STUDIO_PRESETS["bariscil_tuccar"]["genes"]
    saved = save_custom_genome_bot("Benim Stratejim", genes, tmp_path)
    assert saved["ok"] is True

    listed = list_custom_bots(tmp_path)
    assert len(listed) == 1
    assert listed[0]["deletable"] is True

    loaded = load_custom_agents(tmp_path, GameConfig(rounds_per_match=8))
    assert len(loaded) == 1
    assert loaded[0].name == "Benim Stratejim"
    replay = MatchEngine(GameConfig(rounds_per_match=8)).run_match(
        loaded[0], FairTrader(), seed=5, strict_validation=True
    )
    assert len(replay.rounds) == 8

    # Güvenlik: path traversal ve stüdyo dışı dosya reddi
    assert delete_custom_bot("../evil.py", tmp_path)["ok"] is False
    assert delete_custom_bot("sample_momentum_bot.py", tmp_path)["ok"] is False
    assert delete_custom_bot(saved["filename"], tmp_path)["ok"] is True
    assert list_custom_bots(tmp_path) == []


def test_cli_market_and_evo_mode_mixed(tmp_path: Path) -> None:
    mk_dir = tmp_path / "mk_out"
    assert main(["market", "--seed", "42", "--rounds", "8", "--output-dir", str(mk_dir)]) == 0
    assert (mk_dir / "market_replay.json").is_file()

    run_dir = tmp_path / "mix_out"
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
            "--evo-mode",
            "mixed",
            "--output-dir",
            str(run_dir),
        ]
    )
    assert code == 0
