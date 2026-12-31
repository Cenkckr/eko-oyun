"""Elo, Round-Robin / İsviçre turnuva ve hibrit evrim testleri."""

from __future__ import annotations

import pytest

from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.elo import update_elo
from eko_oyun.tournament import ArenaRunner


def test_elo_update_is_zero_sum() -> None:
    new_a, new_b = update_elo(1500.0, 1500.0, score_a=1.0, k_factor=32.0)
    assert (new_a - 1500.0) == pytest.approx(-(new_b - 1500.0))
    assert new_a > 1500.0 > new_b


def test_five_season_hybrid_arena_preserves_anchors_and_is_deterministic() -> None:
    game_cfg = GameConfig(rounds_per_match=12)
    tour_cfg = TournamentConfig(format="round_robin", double_round_robin=True)
    evo_cfg = EvolutionConfig(seasons=5, evolvable_count=6, eliminate_count=3, seed=42)

    res1 = ArenaRunner(game_cfg, tour_cfg, evo_cfg).run()
    res2 = ArenaRunner(game_cfg, tour_cfg, evo_cfg).run()

    assert len(res1.seasons) == 5
    anchor_ids = {"fair_trader", "shark_bot", "bayesian_merchant", "adaptive_grim"}
    for s in res1.seasons:
        active_ids = {st.agent_id for st in s.standings}
        assert anchor_ids.issubset(active_ids)
        assert len(s.standings) == 10
        if s.season < 5:
            assert len(s.eliminated) == 3
            assert len(s.spawned) == 3
            for sp in s.spawned:
                assert sp.generation == s.season + 1
                assert len(sp.parents) == 2

    assert res1.to_summary_dict() == res2.to_summary_dict()
    assert sum(r.total_trade_volume for r in res1.all_replays) > 0


def test_swiss_tournament_format_runs_cleanly() -> None:
    game_cfg = GameConfig(rounds_per_match=10)
    tour_cfg = TournamentConfig(format="swiss", swiss_rounds=4)
    evo_cfg = EvolutionConfig(seasons=2, evolvable_count=4, eliminate_count=2, seed=99)

    res = ArenaRunner(game_cfg, tour_cfg, evo_cfg).run()
    assert len(res.seasons) == 2
    # 8 ajan * 4 tur / 2 = sezon başına 16 maç
    assert len(res.seasons[0].replays) == 16
    assert len(res.seasons[1].replays) == 16
