"""Eko Oyun — Komut satırı arayüzü (run / replay)."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from eko_oyun.agents import (
    create_advanced_agents,
    create_baseline_anchors,
    load_custom_agents,
)
from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.market_table import MarketTableEngine
from eko_oyun.report_html import generate_html_report
from eko_oyun.sweep import run_multi_seed_sweep, run_what_if_ablation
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
        "--advanced-agents",
        action="store_true",
        help="QLearning, UCBTrader ve TinyMLP gelişmiş ajan ailelerini dahil eder.",
    )
    run_p.add_argument(
        "--agent-dir",
        type=Path,
        default=None,
        help="Dışarıdan özel *.py botlarının yükleneceği klasör.",
    )
    run_p.add_argument(
        "--evo-mode",
        choices=("genome", "neuro", "mixed"),
        default="genome",
        help="Evrim modu: kural genomu, TinyMLP nöro-evrim veya karma (varsayılan: genome)",
    )
    run_p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports/arena_run"),
        help="JSON ve HTML çıktı dizini (varsayılan: reports/arena_run)",
    )

    sw_p = sub.add_parser("sweep", help="Çoklu-seed istatistiksel kıyaslama ve What-If analizi yapar.")
    sw_p.add_argument("--seeds", type=int, default=10, help="Çalıştırılacak seed sayısı (varsayılan: 10)")
    sw_p.add_argument("--base-seed", type=int, default=100, help="Başlangıç seed (varsayılan: 100)")
    sw_p.add_argument("--seasons", type=int, default=5, help="Her koşumdaki sezon sayısı (varsayılan: 5)")
    sw_p.add_argument("--format", choices=("round_robin", "swiss"), default="round_robin")
    sw_p.add_argument("--rounds", type=int, default=20)
    sw_p.add_argument("--evolvable", type=int, default=6)
    sw_p.add_argument("--eliminate", type=int, default=3)
    sw_p.add_argument("--evo-mode", choices=("genome", "neuro", "mixed"), default="genome")
    sw_p.add_argument("--advanced-agents", action="store_true")
    sw_p.add_argument("--agent-dir", type=Path, default=None)
    sw_p.add_argument("--what-if", action="store_true", help="4 ekonomi senaryosunu karşılaştırır.")
    sw_p.add_argument("--output-dir", type=Path, default=Path("reports/sweep_run"))

    mk_p = sub.add_parser("market", help="4 oyunculu ortak emir defterli Pazar Masası maçı koşar.")
    mk_p.add_argument("--seed", type=int, default=42)
    mk_p.add_argument("--rounds", type=int, default=20)
    mk_p.add_argument("--output-dir", type=Path, default=Path("reports/market_demo"))

    rep_p = sub.add_parser("replay", help="Kaydedilmiş bir maçın tur-tur tekrarını gösterir.")
    rep_p.add_argument("--file", type=Path, required=True, help="replays.json dosya yolu")
    rep_p.add_argument("--match-id", type=str, required=True, help="Görüntülenecek match_id")

    app_p = sub.add_parser("app", help="pywebview (WebView2) masaüstü uygulamasını başlatır.")
    app_p.add_argument(
        "--mode",
        choices=("game", "sim"),
        default="game",
        help="Açılış modu: game (Pixel-Art oyun) veya sim (metin/analiz paneli)",
    )
    return parser


def _cmd_run(args: argparse.Namespace) -> int:
    game_cfg = GameConfig(rounds_per_match=args.rounds)
    tour_cfg = TournamentConfig(format=args.format)
    evo_cfg = EvolutionConfig(
        seasons=args.seasons,
        evolvable_count=args.evolvable,
        eliminate_count=args.eliminate,
        seed=args.seed,
        include_advanced_agents=args.advanced_agents,
        evo_mode=args.evo_mode,
    )

    extra_agents = (
        load_custom_agents(args.agent_dir, game_cfg) if args.agent_dir is not None else None
    )
    runner = ArenaRunner(game_cfg, tour_cfg, evo_cfg, extra_agents=extra_agents)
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


def _cmd_sweep(args: argparse.Namespace) -> int:
    game_cfg = GameConfig(rounds_per_match=args.rounds)
    tour_cfg = TournamentConfig(format=args.format)
    evo_cfg = EvolutionConfig(
        seasons=args.seasons,
        evolvable_count=args.evolvable,
        eliminate_count=args.eliminate,
        seed=args.base_seed,
        include_advanced_agents=args.advanced_agents,
        evo_mode=args.evo_mode,
    )
    seeds = [args.base_seed + i for i in range(args.seeds)]
    sweep_res = run_multi_seed_sweep(
        game_cfg,
        tour_cfg,
        evo_cfg,
        seeds=seeds,
        custom_agent_dir=args.agent_dir,
    )
    if args.what_if:
        sweep_res["what_if"] = run_what_if_ablation(
            game_cfg, tour_cfg, evo_cfg, seeds=seeds
        )

    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "sweep_summary.json"
    out_file.write_text(json.dumps(sweep_res, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"Eko Oyun Sweep — {len(seeds)} seed × {args.seasons} sezon "
        f"(Ort. İşbirliği: %{sweep_res['overall']['mean_final_cooperation_rate'] * 100:.1f}, "
        f"Ort. Final Hacim: {sweep_res['overall']['mean_final_trade_volume']:.1f})"
    )
    print(f"\n{'Aile':<18}{'Ort.Elo':>10}{'±%95 GA':>10}{'Şamp.%':>10}{'İşb.%':>9}")
    for row in sweep_res["family_stats"]:
        print(
            f"{row['family']:<18}{row['mean_elo']:>10.1f}{row['ci95_elo']:>10.1f}"
            f"{row['champion_rate'] * 100:>9.1f}%{row['mean_coop_rate'] * 100:>8.1f}%"
        )
    if "what_if" in sweep_res:
        print("\n=== What-If Duyarlılık Analizi ===")
        print(f"{'Senaryo':<30}{'İşb.%':>9}{'Hacim':>9}{'Lider Aile':>18}{'Elo':>9}")
        for w in sweep_res["what_if"]:
            print(
                f"{w['scenario']:<30}{w['mean_coop_rate'] * 100:>8.1f}%"
                f"{w['mean_final_volume']:>9.1f}{w['top_family']:>18}{w['top_family_elo']:>9.1f}"
            )
    print(f"\nÇıktı: {out_file}")
    return 0


def _cmd_market(args: argparse.Namespace) -> int:
    game_cfg = GameConfig(rounds_per_match=args.rounds)
    baselines = create_baseline_anchors(game_cfg)
    adv = create_advanced_agents(game_cfg, seed=args.seed)
    table_agents = [baselines[0], baselines[1], baselines[2], adv[1]]  # Fair, Shark, Bayes, UCB
    replay = MarketTableEngine(game_cfg).run_table(table_agents, seed=args.seed)

    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "market_replay.json"
    out_file.write_text(
        json.dumps(replay.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"Eko Oyun 4'lü Pazar Masası (seed={args.seed}, tur={args.rounds}, "
        f"hacim={replay.total_trade_volume}, işbirliği=%{replay.overall_cooperation_rate * 100:.1f})"
    )
    print(f"{'Sıra':<5}{'Ajan':<20}{'Aile':<14}{'Net Kaz':>10}{'İşb.%':>8}{'Eşleşme':>9}{'Blöf':>6}")
    for row in replay.standings:
        print(
            f"{row['rank']:<5}{row['name']:<20}{row['family']:<14}"
            f"{row['net_gain']:>+10.1f}{row['cooperation_rate'] * 100:>7.1f}%"
            f"{row['trades_filled']:>9}{row['bluffs']:>6}"
        )
    print(f"\nÇıktı: {out_file}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        return _cmd_run(args)
    if args.command == "sweep":
        return _cmd_sweep(args)
    if args.command == "market":
        return _cmd_market(args)
    if args.command == "replay":
        return _cmd_replay(args)
    if args.command == "app":
        from eko_oyun.desktop.launcher import launch_app

        return launch_app(start_mode=args.mode)
    return 2
