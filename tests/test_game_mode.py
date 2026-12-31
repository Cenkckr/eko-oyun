"""Eko Oyun v4 — Tam ekran Pixel-Art Oyun Modu (Şampiyona, Roguelike, 4'lü Pazar, Lonca) testleri."""

from __future__ import annotations

from pathlib import Path

from eko_oyun.desktop.api import DesktopApi


def test_profile_persistence_and_initial_mode(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    assert api.get_initial_mode() == "game"

    api_sim = DesktopApi(workspace_root=tmp_path, start_mode="sim")
    assert api_sim.get_initial_mode() == "sim"

    ov = api.game_get_overview()
    assert ov["ok"] is True
    assert ov["profile"]["guild_gold"] == 150
    assert len(ov["campaign"]) == 7
    assert ov["campaign"][0]["unlocked"] is True
    assert ov["campaign"][1]["unlocked"] is False

    upd = api.game_update_profile("Efsane", "matrix")
    assert upd["profile"]["nickname"] == "Efsane"
    assert upd["profile"]["hero_theme"] == "matrix"

    # Diskten yeniden yükleme doğrulaması
    api2 = DesktopApi(workspace_root=tmp_path)
    ov2 = api2.game_get_overview()
    assert ov2["profile"]["nickname"] == "Efsane"
    assert ov2["profile"]["hero_theme"] == "matrix"


def test_campaign_stage_hides_secrets_and_validates(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    locked = api.game_start_campaign("stage_2")
    assert locked["ok"] is False

    started = api.game_start_campaign("stage_1")
    assert started["ok"] is True
    st0 = started["state"]
    assert st0["mode"] == "campaign"
    assert st0["biome"] == "tavern"
    assert "result" not in st0
    assert len(st0["smart_prices"]) == 4

    # Geçersiz hamle turu ilerletmemeli
    bad = api.game_submit_duel_turn("COOPERATE", "BUY", 9, 10.0)
    assert bad["ok"] is False
    assert bad["state"]["round_num"] == 1

    # 10 tur tamamla
    last_res = None
    for _ in range(10):
        last_res = api.game_submit_duel_turn("COOPERATE", "HOLD", 0, 10.0)
        assert last_res["ok"] is True
    assert last_res is not None
    assert last_res["state"]["finished"] is True
    assert "result" in last_res["state"]
    assert "opp_valuations" in last_res["state"]["result"]
    assert "game_summary" in last_res


def test_roguelike_run_and_relic_draft(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    st = api.game_roguelike_start(seed=42)
    assert st["ok"] is True
    assert st["run"]["floor"] == 1
    assert st["run"]["hearts"] == 3

    battle = api.game_roguelike_battle()
    assert battle["ok"] is True
    rounds = battle["state"]["total_rounds"]
    last = None
    for _ in range(rounds):
        last = api.game_submit_duel_turn("COOPERATE", "HOLD", 0, 10.0)
        assert last["ok"] is True
    assert last is not None
    assert last["state"]["finished"] is True

    ov = api.game_get_overview()
    run = ov["profile"]["roguelike"]["active_run"]
    if run and run.get("awaiting_relic"):
        choices = run["pending_relic_choices"]
        assert len(choices) == 3
        pick = api.game_roguelike_pick_relic(choices[0]["id"])
        assert pick["ok"] is True
        assert pick["run"]["floor"] == 2
    else:
        # Kaybedildiyse can 2'ye düşmüş olmalı
        assert run is not None
        assert run["hearts"] == 2


def test_playable_4p_market_table_secrets_and_ranking(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    started = api.game_market_start(rounds=6, seed=77)
    assert started["ok"] is True
    st0 = started["state"]
    assert len(st0["players"]) == 4
    assert "result" not in st0
    for p in st0["players"]:
        if not p["is_human"]:
            assert "v_energy" not in p
            assert "net_worth" not in p

    bad = api.game_market_turn("COOPERATE", "BUY", 8, 10.0)
    assert bad["ok"] is False
    assert bad["state"]["round_num"] == 1

    last = None
    for _ in range(6):
        last = api.game_market_turn("COOPERATE", "BUY", 1, 14.0)
        assert last["ok"] is True
    assert last is not None
    assert last["state"]["finished"] is True
    assert 1 <= last["state"]["result"]["human_rank"] <= 4
    assert len(last["state"]["result"]["standings"]) == 4


def test_guild_recruit_upgrade_and_expedition(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    # Altın 150 -> shark_bot işe al (100)
    rec = api.game_guild_recruit("shark_bot")
    assert rec["ok"] is True
    assert rec["overview"]["profile"]["guild_gold"] == 50

    # Yetersiz altınla yükseltme reddi
    fail_up = api.game_guild_upgrade()
    assert fail_up["ok"] is False

    # Gerçek deterministik Lonca Seferi
    exp = api.game_guild_expedition(seed=55)
    assert exp["ok"] is True
    assert exp["expedition"]["earned_gold"] >= 25
    assert exp["overview"]["profile"]["guild"]["day"] == 2


def test_game_assets_are_offline_and_dual_mode_wired() -> None:
    desktop = Path("src/eko_oyun/desktop")
    for fname in ("game.css", "game_app.js", "pixel_arena.js"):
        txt = (desktop / fname).read_text(encoding="utf-8")
        assert "http://" not in txt
        assert "https://" not in txt

    ui = (desktop / "ui.html").read_text(encoding="utf-8")
    for token in (
        "gameModeRoot",
        "simModeRoot",
        "btnSwitchToGame",
        'href="game.css"',
        'src="game_app.js"',
        "get_initial_mode",
    ):
        assert token in ui
