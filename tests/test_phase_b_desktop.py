"""Faz B (v3) testleri: Studio API, 4'lü Pazar API, karma evrim, sinyal/karne ve çevrimdışı UI."""

from __future__ import annotations

from pathlib import Path

from eko_oyun.desktop.api import DesktopApi


def test_desktop_api_studio_save_and_delete(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    info = api.get_studio_info()
    assert info["ok"] is True
    assert "bariscil_tuccar" in info["presets"]

    genes = info["presets"]["dengeli_stratejist"]["genes"]
    saved = api.save_studio_bot("Test Botu", genes)
    assert saved["ok"] is True
    assert any(o["name"] == "Test Botu" for o in saved["opponents"])

    deleted = api.delete_studio_bot(saved["filename"])
    assert deleted["ok"] is True
    assert not any(o["name"] == "Test Botu" for o in deleted["opponents"])


def test_desktop_api_market_table_and_mixed_evo() -> None:
    api = DesktopApi()
    mk = api.run_market_table({"seed": 42, "rounds": 10})
    assert mk["ok"] is True
    assert len(mk["replay"]["standings"]) == 4
    assert mk["replay"]["total_trade_volume"] > 0

    mixed = api.run_tournament(
        {
            "seasons": 2,
            "seed": 19,
            "rounds": 6,
            "evolvable": 4,
            "eliminate": 2,
            "evo_mode": "mixed",
        }
    )
    assert mixed["ok"] is True
    assert mixed["summary"]["total_matches"] > 0


def test_human_match_signal_reputation_and_report_card(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    started = api.start_human_match("shark_bot", seed=42, rounds=6)
    assert started["ok"] is True
    assert "reputation" in started["state"]["opponent"]

    for _ in range(6):
        turn = api.submit_human_turn("COOPERATE", "HOLD", 0, 10.0, "peace")
        assert turn["ok"] is True

    final = turn["state"]
    assert final["finished"] is True
    rc = final["result"]["report_card"]
    assert rc["best_round"] is not None
    assert rc["worst_round"] is not None
    assert rc["bluffs_by_opp"] >= 0


def test_desktop_ui_v3_elements_and_offline() -> None:
    content = Path("src/eko_oyun/desktop/ui.html").read_text(encoding="utf-8")
    for token in ("tab-market", "tab-studio", "playPreview", "oppRepBar", "pEvoMode", "btnRules"):
        assert token in content
    without_svg_ns = content.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in without_svg_ns
    assert "https://" not in without_svg_ns
