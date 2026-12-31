"""pywebview masaüstü API köprüsü, İnsan vs Bot oturumu ve arayüz hijyeni testleri."""

from __future__ import annotations

from pathlib import Path

from eko_oyun.desktop.api import DesktopApi


def test_desktop_api_tournament_replay_and_export(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    defaults = api.get_defaults()
    assert defaults["params"]["seasons"] == 5
    assert len(defaults["opponents"]) >= 7

    # Geçersiz parametre hatası
    bad = api.run_tournament({"seasons": 0})
    assert bad["ok"] is False

    # Küçük deterministik turnuva
    res = api.run_tournament(
        {"seasons": 2, "seed": 42, "rounds": 6, "evolvable": 4, "eliminate": 2}
    )
    assert res["ok"] is True
    assert len(res["summary"]["seasons"]) == 2
    assert any(m["season"] == 1 for m in res["match_index"])

    s1_id = next(m["match_id"] for m in res["match_index"] if m["season"] == 1)
    rep = api.get_match_replay(s1_id)
    assert rep["ok"] is True
    assert len(rep["replay"]["rounds"]) == 6

    missing = api.get_match_replay("DOES-NOT-EXIST")
    assert missing["ok"] is False

    # Path traversal reddi
    bad_export = api.export_report("../outside")
    assert bad_export["ok"] is False

    ok_export = api.export_report("test_desktop_out")
    assert ok_export["ok"] is True
    out_dir = tmp_path / "reports" / "test_desktop_out"
    assert (out_dir / "tournament_summary.json").is_file()
    assert (out_dir / "replays.json").is_file()
    assert (out_dir / "arena_report.html").is_file()


def test_human_match_session_hides_opponent_until_finish_and_validates(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    started = api.start_human_match("fair_trader", seed=77, rounds=4)
    assert started["ok"] is True
    st0 = started["state"]
    assert st0["finished"] is False
    assert "result" not in st0

    # Geçersiz hamle (fazla miktar) turu ilerletmemeli
    bad_turn = api.submit_human_turn("COOPERATE", "BUY", 9, 10.0)
    assert bad_turn["ok"] is False
    assert bad_turn["state"]["round_num"] == 1

    # 4 geçerli tur oynayıp maçı bitir
    for _ in range(4):
        turn = api.submit_human_turn("COOPERATE", "HOLD", 0, 10.0)
        assert turn["ok"] is True

    final_state = turn["state"]
    assert final_state["finished"] is True
    assert "result" in final_state
    assert "opp_valuations" in final_state["result"]
    assert len(final_state["records"]) == 4


def test_desktop_ui_html_is_offline_and_ready() -> None:
    ui_path = Path("src/eko_oyun/desktop/ui.html")
    assert ui_path.is_file()
    content = ui_path.read_text(encoding="utf-8")
    assert "pywebviewready" in content
    assert "btnRules" in content
    assert "rulesModal" in content
    assert "Kim Kimdir?" in content
    assert "FairTrader" in content
    assert "TinyMLP" in content
    # Yalnızca SVG XML namespace URI'si dışında harici URL olmamalı
    without_svg_ns = content.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in without_svg_ns
    assert "https://" not in without_svg_ns
