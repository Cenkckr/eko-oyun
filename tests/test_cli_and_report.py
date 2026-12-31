"""CLI ve bağımsız HTML rapor testleri."""

from __future__ import annotations

import json
from pathlib import Path

from eko_oyun.cli import main


def test_cli_run_and_replay_generate_expected_artifacts(tmp_path: Path, capsys: object) -> None:
    out_dir = tmp_path / "run_out"
    code = main(
        [
            "run",
            "--seasons",
            "2",
            "--seed",
            "17",
            "--rounds",
            "8",
            "--evolvable",
            "4",
            "--eliminate",
            "2",
            "--output-dir",
            str(out_dir),
        ]
    )
    assert code == 0

    summary_path = out_dir / "tournament_summary.json"
    replays_path = out_dir / "replays.json"
    html_path = out_dir / "arena_report.html"
    assert summary_path.is_file()
    assert replays_path.is_file()
    assert html_path.is_file()

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert len(summary["seasons"]) == 2
    assert summary["total_matches"] > 0

    replays = json.loads(replays_path.read_text(encoding="utf-8"))
    assert len(replays) == summary["total_matches"]

    html_txt = html_path.read_text(encoding="utf-8")
    assert "<svg" in html_txt
    assert "REPLAYS =" in html_txt
    assert "Sezon 2 Final Sıralaması" in html_txt
    assert "btnRules" in html_txt
    assert "rulesModal" in html_txt

    first_id = replays[0]["match_id"]
    rep_code = main(["replay", "--file", str(replays_path), "--match-id", first_id])
    assert rep_code == 0

    missing_code = main(["replay", "--file", str(replays_path), "--match-id", "NO-SUCH-MATCH"])
    assert missing_code == 1
