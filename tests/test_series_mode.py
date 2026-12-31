"""Eko Oyun v4.1 — 'Eko Dizi' Canlı Sezon İzleyici Modu testleri."""

from __future__ import annotations

from pathlib import Path

from eko_oyun.desktop.api import DesktopApi


def test_series_all_themes_generate_five_episodes(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    for theme in ("classic", "chaos", "crisis", "neuro"):
        res = api.game_series_start_season(season_num=1, theme=theme, seed=42)
        assert res["ok"] is True
        assert res["theme"] == theme
        assert len(res["episodes"]) == 5
        types = [ep["type"] for ep in res["episodes"]]
        assert types == ["duel", "market", "duel", "duel", "council"]
        # Spoiler koruması: özet bölüm kartlarında winner_id olmamalı
        for ep in res["episodes"]:
            assert "winner_id" not in ep


def test_series_episode_script_prediction_and_reward(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    season = api.game_series_start_season(season_num=1, theme="classic", seed=77)
    assert season["ok"] is True

    ep_res = api.game_series_get_episode(0)
    assert ep_res["ok"] is True
    ep = ep_res["episode"]
    assert len(ep["replay"]["rounds"]) >= 8
    assert len(ep["script"]) == len(ep["replay"]["rounds"])
    assert all(s["narrator"] for s in ep["script"])
    assert all(0 <= s["drama"] <= 100 for s in ep["script"])

    winner_id = ep["winner_id"]
    if winner_id is not None:
        pred = api.game_series_predict(0, winner_id)
        assert pred["ok"] is True
        done = api.game_series_complete_episode(0)
        assert done["ok"] is True
        assert done["prediction_result"] == "hit"
        assert done["reward_gold"] >= 50
        assert done["overview"]["profile"]["guild_gold"] >= 200
        assert done["overview"]["profile"]["series"]["episodes_watched"] == 1
        assert done["overview"]["profile"]["series"]["streak"] == 1


def test_series_market_and_council_and_next_season(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    api.game_series_start_season(season_num=1, theme="neuro", seed=19)

    mkt = api.game_series_get_episode(1)
    assert mkt["ok"] is True
    assert mkt["episode"]["type"] == "market"
    assert len(mkt["episode"]["script"]) >= 8

    council = api.game_series_get_episode(4)
    assert council["ok"] is True
    assert council["episode"]["type"] == "council"
    assert len(council["episode"]["standings"]) >= 4

    bad_pred = api.game_series_predict(4, "fair_trader")
    assert bad_pred["ok"] is False

    # Tüm bölümleri izle -> sonraki sezon otomatik ilerlemeli
    for idx in range(5):
        res = api.game_series_complete_episode(idx)
        assert res["ok"] is True
    ov = api.game_get_overview()
    assert ov["profile"]["series"]["current_season"] == 2
    assert ov["profile"]["series"]["episodes_watched"] == 5


def test_series_ui_assets_are_offline_and_featured() -> None:
    desktop = Path("src/eko_oyun/desktop")
    js = (desktop / "game_app.js").read_text(encoding="utf-8")
    css = (desktop / "game.css").read_text(encoding="utf-8")
    px = (desktop / "pixel_arena.js").read_text(encoding="utf-8")
    for text in (js, css, px):
        assert "http://" not in text
        assert "https://" not in text
    assert "EKO DİZİ" in js
    assert "gm-featured-series" in js
    assert "gm-featured-series" in css
    assert "spawnReaction" in px
    assert "introJingle" in px
