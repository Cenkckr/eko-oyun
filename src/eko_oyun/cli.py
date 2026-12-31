"""Eko Oyun — Komut satırı arayüzü (run / replay)."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.report_html import generate_html_report
from eko_oyun.tournament import ArenaRunner


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eko-oyun",
        description="Çok ajanlı kaynak ticaretli strateji (IPD) ve evrimsel ekonomi arenası",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Çok sezonlu turnuvayı çalıştırır ve rapor üretir.")
    run_p.add_argument("--seasons", type=int, default=5, help="Sezon sayısı (varsayılan: 5)")
    run_p.add_argument("--seed", type=int, default=42, help="Deterministik RNG seed (varsayılan: 42)")
    run_p.add_argument(
        "--format",
        choices=("round_robin", "swiss"),
        default="round_robin",
        help="Turnuva formatı (varsayılan: round_robin)",
    )
    run_p.add_argument("--rounds", type=int, default=20, help="Maç başına tur sayısı (varsayılan: 20)")
    run_p.add_argument(
        "--evolvable", type=int, default=6, help="Evrimleşen ajan sayısı (varsayılan: 6)"
    )
    run_p.add_argument(
        "--eliminate",
        type=int,
        default=3,
        help="Her sezon sonunda elenecek evrimsel ajan sayısı (varsayılan: 3)",
    )
    run_p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports/arena_run"),
        help="JSON ve HTML çıktı dizini (varsayılan: reports/arena_run)",
    )

    rep_p = sub.add_parser("replay", help="Kaydedilmiş bir maçın tur-tur tekrarını gösterir.")
    rep_p.add_argument("--file", type=Path, required=True, help="replays.json dosya yolu")
    rep_p.add_argument("--match-id", type=str, required=True, help="Görüntülenecek match_id")

    sub.add_parser("app", help="pywebview (WebView2) masaüstü uygulamasını başlatır.")
    return parser


def _cmd_run(args: argparse.Namespace) -> int:
    game_cfg = GameConfig(rounds_per_match=args.rounds)
    tour_cfg = TournamentConfig(format=args.format)
    evo_cfg = EvolutionConfig(
        seasons=args.seasons,
        evolvable_count=args.evolvable,
        eliminate_count=args.eliminate,
        seed=args.seed,
    )

    runner = ArenaRunner(game_cfg, tour_cfg, evo_cfg)
    result = runner.run()

    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "tournament_summary.json"
    replays_path = out_dir / "replays.json"
    html_path = out_dir / "arena_report.html"

    summary_path.write_text(
        json.dumps(result.to_summary_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    replays_path.write_text(
        json.dumps([r.to_dict() for r in result.all_replays], ensure_ascii=False),
        encoding="utf-8",
    )
    generate_html_report(result, html_path)

    print(
        f"Eko Oyun — {len(result.seasons)} Sezon Tamamlandı "
        f"(format={args.format}, seed={args.seed}, maç={len(result.all_replays)})"
    )
    for season in result.seasons:
        print(
            f"\n=== Sezon {season.season} | İşbirliği: %{season.meta['cooperation_rate'] * 100:.1f} "
            f"| Hacim: {season.meta['total_trade_volume']} ==="
        )
        print(f"{'Sıra':<5}{'Ajan':<20}{'Aile':<14}{'Elo':>8}{'G/B/M':>10}{'Ort.Kaz':>10}{'İşb.%':>8}")
        for st in season.standings:
            wdl = f"{st.wins}/{st.draws}/{st.losses}"
            print(
                f"{st.rank:<5}{st.name:<20}{st.family:<14}{st.elo:>8.1f}"
                f"{wdl:>10}{st.avg_net_gain:>+10.1f}{st.cooperation_rate * 100:>7.1f}%"
            )
        if season.eliminated:
            elims = ", ".join(e.name for e in season.eliminated)
            spawns = ", ".join(sp.name for sp in season.spawned)
            print(f"  Elenen: {elims}  ->  Yeni Nesil: {spawns}")

    print(f"\nÇıktılar:\n  - {summary_path}\n  - {replays_path}\n  - {html_path}")
    return 0


def _cmd_replay(args: argparse.Namespace) -> int:
    raw: list[dict[str, Any]] = json.loads(args.file.read_text(encoding="utf-8"))
    match = next((m for m in raw if m.get("match_id") == args.match_id), None)
    if match is None:
        print(f"Hata: '{args.match_id}' maçı {args.file} içinde bulunamadı.")
        return 1

    print(
        f"Maç {match['match_id']} (Sezon {match['season']}, seed={match['seed']}): "
        f"{match['agent_a_name']} vs {match['agent_b_name']}"
    )
    print(
        f"Gizli Değerlemeler — A: E={match['valuations_a']['energy']}, D={match['valuations_a']['data']} | "
        f"B: E={match['valuations_b']['energy']}, D={match['valuations_b']['data']}"
    )
    print(
        f"{'Tur':<4}{'Kaynak':<7}{'Piy':>6}  {'Aksiyon A':<20}  {'Aksiyon B':<20}  "
        f"{'Takas':<14}{'A Net':>8}{'B Net':>8}"
    )
    for row in match["rounds"]:
        aa = row["action_a"]
        ab = row["action_b"]
        act_a = f"{aa['stance'][0]} {aa['trade']['side']} {aa['trade']['quantity']}@{aa['trade']['limit_price']:.1f}"
        act_b = f"{ab['stance'][0]} {ab['trade']['side']} {ab['trade']['quantity']}@{ab['trade']['limit_price']:.1f}"
        if row["trade_executed"]:
            trade = f"{row['trade_qty']}@{row['clearing_price']:.2f}"
        elif row["trade_blocked_by_war"]:
            trade = "BLOK (D/D)"
        else:
            trade = "-"
        print(
            f"{row['round_num']:<4}{row['round_resource']:<7}{row['market_price']:>6.2f}  "
            f"{act_a:<20}  {act_b:<20}  {trade:<14}"
            f"{row['net_worth_a']:>8.1f}{row['net_worth_b']:>8.1f}"
        )
    print(
        f"Sonuç — Kazanan: {match['winner_id'] or 'Berabere'} | "
        f"Net Kazanç A: {match['net_gain_a']:+.2f}, B: {match['net_gain_b']:+.2f}"
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        return _cmd_run(args)
    if args.command == "replay":
        return _cmd_replay(args)
    if args.command == "app":
        from eko_oyun.desktop.launcher import launch_app

        return launch_app()
    return 2
