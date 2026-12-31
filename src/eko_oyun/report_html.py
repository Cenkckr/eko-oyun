"""Eko Oyun — Bağımsız, çevrimdışı çalışan tek dosyalık HTML rapor üreticisi."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from eko_oyun.tournament import ArenaRunResult

FAMILY_COLORS: dict[str, str] = {
    "rule_based": "#2563eb",
    "statistical": "#059669",
    "evolutionary": "#d97706",
    "rl": "#06b6d4",
    "bandit": "#ec4899",
    "neuro_evolution": "#8b5cf6",
    "custom": "#14b8a6",
}

ANCHOR_LINE_COLORS: dict[str, str] = {
    "fair_trader": "#2563eb",
    "shark_bot": "#dc2626",
    "bayesian_merchant": "#059669",
    "adaptive_grim": "#7c3aed",
}


def _safe_json_for_script(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def _render_elo_svg(result: ArenaRunResult) -> str:
    width, height = 820, 340
    pad_l, pad_r, pad_t, pad_b = 58, 175, 24, 42
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    season_nums = [s.season for s in result.seasons]
    if not season_nums:
        return "<p>Veri yok.</p>"
    s_min, s_max = min(season_nums), max(season_nums)
    s_span = max(1, s_max - s_min)

    all_elos: list[float] = []
    for points in result.elo_history.values():
        for p in points:
            all_elos.append(float(p["elo"]))
    y_min = min(all_elos) - 25.0 if all_elos else 1400.0
    y_max = max(all_elos) + 25.0 if all_elos else 1600.0
    y_span = max(10.0, y_max - y_min)

    def x_pos(season: int) -> float:
        return pad_l + ((season - s_min) / s_span) * plot_w

    def y_pos(elo: float) -> float:
        return pad_t + plot_h - ((elo - y_min) / y_span) * plot_h

    parts: list[str] = [
        f'<svg viewBox="0 0 {width} {height}" class="chart-svg" role="img" aria-label="Elo eğrisi">',
        '<rect x="0" y="0" width="100%" height="100%" fill="#0f172a" rx="10"/>',
    ]

    # Yatay grid çizgileri
    for i in range(5):
        val = y_min + (y_span * i / 4.0)
        yp = y_pos(val)
        parts.append(
            f'<line x1="{pad_l}" y1="{yp:.1f}" x2="{pad_l + plot_w}" y2="{yp:.1f}" '
            'stroke="#1e293b" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{pad_l - 8}" y="{yp + 4:.1f}" text-anchor="end" '
            f'fill="#94a3b8" font-size="11">{val:.0f}</text>'
        )

    # X ekseni etiketleri
    for sn in season_nums:
        xp = x_pos(sn)
        parts.append(
            f'<line x1="{xp:.1f}" y1="{pad_t}" x2="{xp:.1f}" y2="{pad_t + plot_h}" '
            'stroke="#1e293b" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{xp:.1f}" y="{height - 16}" text-anchor="middle" '
            f'fill="#cbd5e1" font-size="12">Sezon {sn}</text>'
        )

    # En son sezondaki tüm ajanlar + diğer elenen ajanlar
    final_ids = {s.agent_id for s in result.seasons[-1].standings}
    legend_entries: list[tuple[str, str, float]] = []

    for aid, points in sorted(result.elo_history.items()):
        if not points:
            continue
        meta = result.agent_directory.get(aid, {})
        name = str(meta.get("name", aid))
        family = str(meta.get("family", "evolutionary"))
        is_anchor = bool(meta.get("is_anchor", False))

        color = ANCHOR_LINE_COLORS.get(aid, FAMILY_COLORS.get(family, "#f59e0b"))
        stroke_w = 2.8 if is_anchor else (2.0 if aid in final_ids else 1.2)
        opacity = 1.0 if (is_anchor or aid in final_ids) else 0.35
        dash = "" if is_anchor else (' stroke-dasharray="5,3"' if aid not in final_ids else "")

        coords = " ".join(f"{x_pos(int(p['season'])):.1f},{y_pos(float(p['elo'])):.1f}" for p in points)
        if len(points) >= 2:
            parts.append(
                f'<polyline fill="none" stroke="{color}" stroke-width="{stroke_w}" '
                f'stroke-opacity="{opacity}"{dash} points="{coords}"/>'
            )
        for p in points:
            parts.append(
                f'<circle cx="{x_pos(int(p["season"])):.1f}" cy="{y_pos(float(p["elo"])):.1f}" '
                f'r="{3.2 if is_anchor else 2.4}" fill="{color}" fill-opacity="{opacity}">'
                f'<title>{html.escape(name)} — S{p["season"]}: {p["elo"]:.1f} Elo</title></circle>'
            )
        if is_anchor or aid in final_ids:
            legend_entries.append((name, color, float(points[-1]["elo"])))

    legend_entries.sort(key=lambda x: x[2], reverse=True)
    ly = pad_t + 10
    for name, color, elo_val in legend_entries[:10]:
        parts.append(f'<rect x="{pad_l + plot_w + 16}" y="{ly - 9}" width="10" height="10" fill="{color}" rx="2"/>')
        parts.append(
            f'<text x="{pad_l + plot_w + 32}" y="{ly}" fill="#e2e8f0" font-size="11">'
            f'{html.escape(name)} ({elo_val:.0f})</text>'
        )
        ly += 20

    parts.append("</svg>")
    return "\n".join(parts)


def _render_economy_svg(result: ArenaRunResult) -> str:
    width, height = 820, 230
    pad_l, pad_r, pad_t, pad_b = 58, 58, 22, 38
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    seasons = result.seasons
    if not seasons:
        return "<p>Veri yok.</p>"
    n = len(seasons)
    max_vol = max([int(s.meta.get("total_trade_volume", 0)) for s in seasons] + [10])
    bar_w = min(56.0, (plot_w / max(1, n)) * 0.45)

    parts: list[str] = [
        f'<svg viewBox="0 0 {width} {height}" class="chart-svg" role="img" aria-label="Ekonomi metrikleri">',
        '<rect x="0" y="0" width="100%" height="100%" fill="#0f172a" rx="10"/>',
    ]

    for i in range(5):
        pct = i * 25
        yp = pad_t + plot_h - (pct / 100.0) * plot_h
        parts.append(
            f'<line x1="{pad_l}" y1="{yp:.1f}" x2="{pad_l + plot_w}" y2="{yp:.1f}" '
            'stroke="#1e293b" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{pad_l - 8}" y="{yp + 4:.1f}" text-anchor="end" fill="#60a5fa" font-size="11">%{pct}</text>'
        )
        vol_tick = (max_vol * i) / 4.0
        parts.append(
            f'<text x="{pad_l + plot_w + 8}" y="{yp + 4:.1f}" text-anchor="start" fill="#fbbf24" font-size="11">{vol_tick:.0f}</text>'
        )

    line_points: list[str] = []
    for idx, s in enumerate(seasons):
        cx = pad_l + (idx + 0.5) * (plot_w / n)
        vol = int(s.meta.get("total_trade_volume", 0))
        bh = (vol / max_vol) * plot_h
        by = pad_t + plot_h - bh
        parts.append(
            f'<rect x="{cx - bar_w / 2:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
            f'fill="#d97706" fill-opacity="0.55" rx="4">'
            f'<title>Sezon {s.season} Ticaret Hacmi: {vol}</title></rect>'
        )

        coop = float(s.meta.get("cooperation_rate", 0.0)) * 100.0
        cy = pad_t + plot_h - (coop / 100.0) * plot_h
        line_points.append(f"{cx:.1f},{cy:.1f}")
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.5" fill="#60a5fa">'
            f'<title>Sezon {s.season} İşbirliği: %{coop:.1f}</title></circle>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{cy - 9:.1f}" text-anchor="middle" fill="#93c5fd" font-size="11">%{coop:.0f}</text>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{height - 14}" text-anchor="middle" fill="#cbd5e1" font-size="12">Sezon {s.season}</text>'
        )

    if len(line_points) >= 2:
        parts.append(
            f'<polyline fill="none" stroke="#60a5fa" stroke-width="2.5" points="{" ".join(line_points)}"/>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def _heat_color(win_rate: float) -> str:
    if win_rate >= 0.5:
        alpha = 0.15 + (win_rate - 0.5) * 1.4
        return f"rgba(16, 185, 129, {min(0.85, alpha):.2f})"
    alpha = 0.15 + (0.5 - win_rate) * 1.4
    return f"rgba(239, 68, 68, {min(0.85, alpha):.2f})"


def _render_h2h_table(
    ids: list[str],
    labels: dict[str, str],
    matrix: dict[str, dict[str, dict[str, float | int]]],
) -> str:
    header_cells = "".join(f"<th>{html.escape(labels[aid])}</th>" for aid in ids)
    rows: list[str] = []
    for rid in ids:
        tds: list[str] = []
        for cid in ids:
            if rid == cid:
                tds.append('<td class="diag">—</td>')
                continue
            cell = matrix.get(rid, {}).get(cid, {})
            m = int(cell.get("matches", 0))
            if m == 0:
                tds.append('<td class="empty">0</td>')
            else:
                wr = float(cell.get("win_rate", 0.0))
                w = int(cell.get("wins", 0))
                d = int(cell.get("draws", 0))
                lo = int(cell.get("losses", 0))
                tds.append(
                    f'<td style="background:{_heat_color(wr)}" title="{w}G {d}B {lo}M ({m} maç)">'
                    f'<strong>%{wr * 100:.0f}</strong><br><span class="sub">{w}-{d}-{lo}</span></td>'
                )
        rows.append(f"<tr><th>{html.escape(labels[rid])}</th>{''.join(tds)}</tr>")
    return f'<table class="matrix"><thead><tr><th></th>{header_cells}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def _select_featured_replays(result: ArenaRunResult) -> list[dict[str, Any]]:
    """Her sezondan öne çıkan maçları HTML replay inceleyici için seçer."""
    featured: list[dict[str, Any]] = []
    for s in result.seasons:
        if not s.replays:
            continue
        sorted_by_vol = sorted(
            s.replays,
            key=lambda r: (r.total_trade_volume, abs(r.net_gain_a - r.net_gain_b)),
            reverse=True,
        )
        # Her sezondan en yüksek hacimli ve son/en çekişmeli 2 maçı dahil et
        picks = sorted_by_vol[:2]
        if len(s.replays) >= 3:
            closest = min(s.replays, key=lambda r: abs(r.net_gain_a - r.net_gain_b))
            if closest.match_id not in {p.match_id for p in picks}:
                picks.append(closest)
        for p in picks:
            featured.append(p.to_dict())
    return featured


def _render_lineage_svg(result: ArenaRunResult) -> str:
    """Evrimsel ajanların nesiller arası soy ağacını inline SVG olarak çizer."""
    evo_nodes = [
        meta
        for meta in result.agent_directory.values()
        if not meta.get("is_anchor", False)
    ]
    if not evo_nodes:
        return "<p class='sub'>Evrimsel ajan yok.</p>"

    gens = sorted({int(m.get("generation", 1)) for m in evo_nodes})
    by_gen: dict[int, list[dict[str, Any]]] = {g: [] for g in gens}
    for m in evo_nodes:
        by_gen[int(m.get("generation", 1))].append(m)
    for g in gens:
        by_gen[g].sort(key=lambda x: str(x.get("agent_id", "")))

    max_rows = max(len(v) for v in by_gen.values())
    width = max(560, 140 * len(gens) + 80)
    height = max(210, 48 * max_rows + 70)
    pad_x, pad_y = 70, 42
    col_step = (width - 2 * pad_x) / max(1, len(gens) - 1) if len(gens) > 1 else 0.0

    final_ids = {s.agent_id for s in result.seasons[-1].standings}
    champ_id = result.seasons[-1].standings[0].agent_id
    pos: dict[str, tuple[float, float]] = {}

    for ci, g in enumerate(gens):
        nodes = by_gen[g]
        cx = pad_x + ci * col_step
        row_step = (height - 2 * pad_y) / max(1, len(nodes) - 1) if len(nodes) > 1 else 0.0
        for ri, m in enumerate(nodes):
            cy = (height / 2.0) if len(nodes) == 1 else (pad_y + ri * row_step)
            pos[str(m["agent_id"])] = (cx, cy)

    parts: list[str] = [
        f'<svg viewBox="0 0 {width} {height}" class="chart-svg" role="img" aria-label="Evrim soyağacı">',
        '<rect x="0" y="0" width="100%" height="100%" fill="#0f172a" rx="10"/>',
    ]

    for ci, g in enumerate(gens):
        cx = pad_x + ci * col_step
        parts.append(
            f'<text x="{cx:.1f}" y="20" text-anchor="middle" fill="#94a3b8" font-size="11">Nesil G{g}</text>'
        )

    # Ebeveyn -> yavru bağlantıları
    for m in evo_nodes:
        cid = str(m["agent_id"])
        if cid not in pos:
            continue
        x2, y2 = pos[cid]
        for pid in m.get("parents", []):
            p_str = str(pid)
            if p_str in pos:
                x1, y1 = pos[p_str]
                parts.append(
                    f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                    'stroke="#334155" stroke-width="1.3" stroke-opacity="0.75"/>'
                )

    # Düğümler
    for m in evo_nodes:
        aid = str(m["agent_id"])
        name = str(m.get("name", aid))
        x, y = pos[aid]
        if aid == champ_id:
            fill = "#f59e0b"
        elif aid in final_ids:
            fill = "#10b981"
        else:
            fill = "#ef4444"
        pts = result.elo_history.get(aid, [])
        last_elo = f"{pts[-1]['elo']:.1f} Elo" if pts else "—"
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{fill}" fill-opacity="0.88" stroke="#020617" stroke-width="1.5">'
            f'<title>{html.escape(name)} ({last_elo})</title></circle>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{y + 20:.1f}" text-anchor="middle" fill="#cbd5e1" font-size="9.5">'
            f'{html.escape(name)}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


def generate_html_report(result: ArenaRunResult, output_path: Path) -> Path:
    """Tüm sezon sonuçlarını tek, bağımsız HTML rapor dosyasına yazar."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_season = result.seasons[-1]
    champ = final_season.standings[0]

    total_matches = len(result.all_replays)
    overall_coop = (
        sum(r.cooperation_rate for r in result.all_replays) / total_matches
        if total_matches
        else 0.0
    )
    overall_volume = sum(r.total_trade_volume for r in result.all_replays)

    # Final sıralama tablosu
    standings_rows: list[str] = []
    for s in final_season.standings:
        badge_cls = f"badge badge-{html.escape(s.family)}"
        role_txt = "Anchor" if s.is_anchor else f"G{s.generation}"
        delta_sign = "+" if s.elo_delta >= 0 else ""
        standings_rows.append(
            "<tr>"
            f"<td>#{s.rank}</td>"
            f"<td><strong>{html.escape(s.name)}</strong></td>"
            f'<td><span class="{badge_cls}">{html.escape(s.family)}</span></td>'
            f"<td>{html.escape(role_txt)}</td>"
            f"<td>{s.elo:.1f} <span class='sub'>({delta_sign}{s.elo_delta:.1f})</span></td>"
            f"<td>{s.wins}/{s.draws}/{s.losses}</td>"
            f"<td>{s.avg_net_gain:+.1f}</td>"
            f"<td>%{s.cooperation_rate * 100:.1f}</td>"
            f"<td>%{s.reputation * 100:.0f}</td>"
            f"<td>+{s.production_bonus_total:.0f}</td>"
            f"<td>{s.trades_made}</td>"
            "</tr>"
        )

    # Başa baş matris (son sezon aktif ajanları)
    final_ids = [s.agent_id for s in final_season.standings]
    final_labels = {s.agent_id: s.name for s in final_season.standings}
    agent_h2h_html = _render_h2h_table(final_ids, final_labels, result.global_head_to_head)

    fam_ids = sorted(result.global_family_matrix.keys())
    fam_labels = {f: f for f in fam_ids}
    fam_h2h_html = _render_h2h_table(fam_ids, fam_labels, result.global_family_matrix)

    # Genom evrim kayması tablosu
    g_start = result.seasons[0].meta.get("avg_genome", {})
    g_end = final_season.meta.get("avg_genome", {})
    genome_rows: list[str] = []
    for gene_name in sorted(g_start.keys()):
        v0 = float(g_start.get(gene_name, 0.0))
        v1 = float(g_end.get(gene_name, 0.0))
        diff = v1 - v0
        genome_rows.append(
            "<tr>"
            f"<td><code>{html.escape(gene_name)}</code></td>"
            f"<td>{v0:.3f}</td>"
            f"<td>{v1:.3f}</td>"
            f"<td class='{'pos' if diff >= 0 else 'neg'}'>{diff:+.3f}</td>"
            "</tr>"
        )

    # Evrim günlüğü
    evo_log_blocks: list[str] = []
    for season_res in result.seasons:
        if not season_res.eliminated and not season_res.spawned:
            continue
        elims = ", ".join(
            f"{html.escape(e.name)} ({e.elo:.0f} Elo)" for e in season_res.eliminated
        )
        spawns = ", ".join(
            f"{html.escape(sp.name)} ← [{', '.join(html.escape(p) for p in sp.parents)}]"
            for sp in season_res.spawned
        )
        evo_log_blocks.append(
            f'<div class="evo-card"><h4>Sezon {season_res.season} Sonu</h4>'
            f"<p><strong>Elenenler:</strong> {elims or '—'}</p>"
            f"<p><strong>Yeni Nesil:</strong> {spawns or '—'}</p></div>"
        )

    featured_replays = _select_featured_replays(result)
    replays_json = _safe_json_for_script(featured_replays)

    html_doc = f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Eko Oyun — Arena Turnuva Raporu</title>
<style>
  :root {{
    color-scheme: dark;
    --bg: #020617;
    --card: #0f172a;
    --border: #1e293b;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --accent: #38bdf8;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 24px;
    background: var(--bg); color: var(--text);
    font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    line-height: 1.5;
  }}
  .container {{ max-width: 1120px; margin: 0 auto; }}
  h1 {{ margin: 0 0 6px; font-size: 1.75rem; }}
  h2 {{ margin: 28px 0 12px; font-size: 1.2rem; color: #f8fafc; }}
  .subtitle {{ color: var(--muted); margin: 0 0 22px; font-size: 0.95rem; }}
  .kpi-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 14px; margin-bottom: 24px;
  }}
  .kpi {{
    background: var(--card); border: 1px solid var(--border);
    border-radius: 10px; padding: 14px 16px;
  }}
  .kpi-label {{ color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi-value {{ font-size: 1.5rem; font-weight: 700; margin-top: 4px; color: #f8fafc; }}
  .panel {{
    background: var(--card); border: 1px solid var(--border);
    border-radius: 12px; padding: 18px; margin-bottom: 20px; overflow-x: auto;
  }}
  .chart-svg {{ width: 100%; height: auto; display: block; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ color: var(--muted); font-weight: 600; }}
  .matrix th, .matrix td {{ text-align: center; border: 1px solid var(--border); font-size: 0.82rem; }}
  .matrix td.diag {{ color: #475569; background: #020617; }}
  .sub {{ color: var(--muted); font-size: 0.78rem; }}
  .badge {{ padding: 2px 8px; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }}
  .badge-rule_based {{ background: rgba(37, 99, 235, 0.25); color: #93c5fd; }}
  .badge-statistical {{ background: rgba(5, 150, 105, 0.25); color: #6ee7b7; }}
  .badge-evolutionary {{ background: rgba(217, 119, 6, 0.25); color: #fcd34d; }}
  .badge-rl {{ background: rgba(6, 182, 212, 0.25); color: #67e8f9; }}
  .badge-bandit {{ background: rgba(236, 72, 153, 0.25); color: #f9a8d4; }}
  .badge-neuro_evolution {{ background: rgba(139, 92, 246, 0.25); color: #c4b5fd; }}
  .badge-custom {{ background: rgba(20, 184, 166, 0.25); color: #5eead4; }}
  .pos {{ color: #34d399; font-weight: 600; }}
  .neg {{ color: #f87171; font-weight: 600; }}
  .evo-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }}
  .evo-card {{ background: #020617; border: 1px solid var(--border); border-radius: 8px; padding: 12px; }}
  .evo-card h4 {{ margin: 0 0 6px; color: var(--accent); }}
  .evo-card p {{ margin: 4px 0; font-size: 0.85rem; }}
  select {{
    background: #020617; color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 8px 12px; font-size: 0.9rem; margin-bottom: 12px;
  }}
  .replay-meta {{ color: var(--muted); font-size: 0.85rem; margin-bottom: 10px; }}
  .top-bar {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap; }}
  .rules-btn {{
    background: #1e293b; color: #e2e8f0; border: 1px solid #334155;
    border-radius: 8px; padding: 8px 14px; font-weight: 600; cursor: pointer;
  }}
  .rules-btn:hover {{ border-color: var(--accent); color: #e0f2fe; }}
  .modal-backdrop {{
    position: fixed; inset: 0; background: rgba(2, 6, 23, 0.8);
    display: none; align-items: center; justify-content: center; padding: 20px; z-index: 100;
  }}
  .modal-backdrop.open {{ display: flex; }}
  .modal-card {{
    background: var(--card); border: 1px solid #334155; border-radius: 12px;
    width: 100%; max-width: 860px; max-height: 84vh; display: flex; flex-direction: column; overflow: hidden;
  }}
  .modal-header {{
    display: flex; justify-content: space-between; align-items: center;
    padding: 14px 18px; border-bottom: 1px solid var(--border); background: #020617;
  }}
  .modal-header h2 {{ margin: 0; font-size: 1.05rem; }}
  .modal-body {{ padding: 16px 20px; overflow-y: auto; font-size: 0.9rem; }}
  .modal-body h3 {{ margin: 14px 0 6px; color: var(--accent); font-size: 0.95rem; }}
</style>
</head>
<body>
<div class="container">
  <div class="top-bar">
    <div>
      <h1>Eko Oyun — Çok Ajanlı Strateji &amp; Ekonomi Arenası</h1>
      <p class="subtitle">
        Format: <strong>{html.escape(result.tournament_config.format)}</strong> ·
        Seed: <strong>{result.evolution_config.seed}</strong> ·
        Tur/Maç: <strong>{result.game_config.rounds_per_match}</strong> ·
        Hibrit Havuz: Anchor + {result.evolution_config.evolvable_count} Evrimsel Ajan
      </p>
    </div>
    <button id="btnRules" class="rules-btn" type="button">? Kurallar &amp; Rehber</button>
  </div>

  <div class="kpi-grid">
    <div class="kpi"><div class="kpi-label">Sezon Sayısı</div><div class="kpi-value">{len(result.seasons)}</div></div>
    <div class="kpi"><div class="kpi-label">Toplam Maç</div><div class="kpi-value">{total_matches}</div></div>
    <div class="kpi"><div class="kpi-label">Genel İşbirliği</div><div class="kpi-value">%{overall_coop * 100:.1f}</div></div>
    <div class="kpi"><div class="kpi-label">Toplam Ticaret Hacmi</div><div class="kpi-value">{overall_volume}</div></div>
    <div class="kpi"><div class="kpi-label">Final Şampiyonu</div><div class="kpi-value">{html.escape(champ.name)}</div><div class="sub">{champ.elo:.1f} Elo</div></div>
  </div>

  <div class="panel">
    <h2>Sezonlar Arası Elo Yörüngesi</h2>
    {_render_elo_svg(result)}
  </div>

  <div class="panel">
    <h2>Sezon {final_season.season} Final Sıralaması</h2>
    <table>
      <thead>
        <tr><th>Sıra</th><th>Ajan</th><th>Aile</th><th>Rol</th><th>Elo (Δ)</th><th>G/B/M</th><th>Ort. Kazanç</th><th>İşbirliği</th><th>İtibar</th><th>Üretim</th><th>Ticaret</th></tr>
      </thead>
      <tbody>{"".join(standings_rows)}</tbody>
    </table>
  </div>

  <div class="panel">
    <h2>Başa Baş Kazanma Matrisi (Tüm Sezonlar)</h2>
    <p class="sub">Satırdaki ajanın sütundaki ajana karşı puan oranı (G=1, B=0.5, M=0).</p>
    {agent_h2h_html}
    <h2>Strateji Ailesi Karşılaşma Matrisi</h2>
    {fam_h2h_html}
  </div>

  <div class="panel">
    <h2>Ekonomi &amp; İşbirliği Dinamikleri (Çizgi: İşbirliği %, Sütun: Ticaret Hacmi)</h2>
    {_render_economy_svg(result)}
    <h2>Evrimsel Genom Kayması (Sezon 1 → Sezon {final_season.season})</h2>
    <table>
      <thead><tr><th>Gen</th><th>Sezon 1 Ort.</th><th>Sezon {final_season.season} Ort.</th><th>Değişim</th></tr></thead>
      <tbody>{"".join(genome_rows)}</tbody>
    </table>
  </div>

  <div class="panel">
    <h2>Evrimsel Soyağacı (Sarı: Şampiyon · Yeşil: Finalde · Kırmızı: Elendi)</h2>
    {_render_lineage_svg(result)}
    <h2>Evrim Günlüğü (Eleme &amp; Çaprazlama)</h2>
    <div class="evo-grid">{"".join(evo_log_blocks) or "<p class='sub'>Tek sezon koşuldu; eleme kaydı yok.</p>"}</div>
  </div>

  <div class="panel">
    <h2>Etkileşimli Maç Tekrar (Replay) İnceleyici</h2>
    <select id="replaySelect"></select>
    <div id="replayMeta" class="replay-meta"></div>
    <table id="replayTable">
      <thead>
        <tr>
          <th>Tur</th><th>Kaynak</th><th>Piyasa</th>
          <th>A Aksiyon</th><th>B Aksiyon</th>
          <th>Takas</th><th>A Net</th><th>B Net</th>
        </tr>
      </thead>
      <tbody></tbody>
    </table>
  </div>
</div>
<div id="rulesModal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="rulesTitle">
  <div class="modal-card">
    <div class="modal-header">
      <h2 id="rulesTitle">Eko Oyun — Kurallar, Ajanlar &amp; Oyun Rehberi</h2>
      <button id="btnCloseRules" class="rules-btn" type="button">× Kapat</button>
    </div>
    <div class="modal-body">
      <h3>1. Oyunun Amacı</h3>
      <p>Her maç <strong>20 tur</strong> sürer. Oyuncular gizli değerlemeleri (<code>v_E + v_D = 20.0</code>) altında işbirliği/ihanet seçip <strong>Enerji</strong> ve <strong>Veri</strong> takas ederek <code>Net Değer = Altın + Enerji×v_E + Veri×v_D</code> (başlangıç: <strong>300.0</strong>) skorunu büyütmeye çalışır.</p>
      <h3>2. Kurallar &amp; Ekonomi</h3>
      <ul>
        <li><strong>IPD Ödemeleri:</strong> <code>C/C = +8/+8</code> · <code>D/C = +15/-4</code> (+ <code>2.0/birim</code> sömürü ücreti) · <code>D/D = -3/-3</code> (ticaret bloke edilir).</li>
        <li><strong>Takas:</strong> <code>AL.limit ≥ SAT.limit</code> ise orta fiyattan eşleşir (maks. 3 birim, fiyat [4, 20]).</li>
        <li><strong>İtibar, Üretim &amp; Şok:</strong> Düşük itibar (&lt;%45) vergi öder; her 5 turda uzmanlaşanlar +16.0'ya kadar bonus alır; <code>ENERJİ KRİZİ</code>, <code>DATA_BOOM</code> ve <code>TARİFE ARTIŞI</code> makro şokları dinamik etki yaratır.</li>
      </ul>
      <h3>3. Kim Kimdir?</h3>
      <ul>
        <li><strong>FairTrader (rule_based):</strong> Affedici Tit-for-Tat, itibar duyarlı adil tüccar.</li>
        <li><strong>SharkBot (rule_based):</strong> Fırsatçı avcı, son 3 turda ihanet eder.</li>
        <li><strong>AdaptiveGrim (rule_based):</strong> Pavlov + uzmanlaşma hedefli fiyatlama.</li>
        <li><strong>BayesianMerchant (statistical):</strong> Beta güven sonsalı + rakip değerleme tahmini.</li>
        <li><strong>Evo-G1..GN (evolutionary):</strong> 11 genli çaprazlama/mutasyon havuzu.</li>
        <li><strong>QLearner (rl):</strong> Maç içi tabular Q-learning ajanı.</li>
        <li><strong>UCBTrader (bandit):</strong> UCB1 çoklu-kol bandit tüccarı.</li>
        <li><strong>TinyMLP (neuro_evolution):</strong> Saf Python 6→6→4 sinir ağı.</li>
        <li><strong>MomentumBot (custom):</strong> <code>--agent-dir</code> örnek kullanıcı botu.</li>
      </ul>
    </div>
  </div>
</div>
<script>
const REPLAYS = {replays_json};
const selectEl = document.getElementById("replaySelect");
const metaEl = document.getElementById("replayMeta");
const tbodyEl = document.querySelector("#replayTable tbody");

function renderReplay(idx) {{
  const r = REPLAYS[idx];
  if (!r) return;
  const winner = r.winner_id === r.agent_a_id ? r.agent_a_name : (r.winner_id === r.agent_b_id ? r.agent_b_name : "Berabere");
  metaEl.textContent =
    `${{r.match_id}} (S${{r.season}}, seed=${{r.seed}}) | ` +
    `${{r.agent_a_name}} [E:${{r.valuations_a.energy}}, D:${{r.valuations_a.data}}] vs ` +
    `${{r.agent_b_name}} [E:${{r.valuations_b.energy}}, D:${{r.valuations_b.data}}] | ` +
    `Kazanan: ${{winner}} | Net Kazanç: A=${{r.net_gain_a.toFixed(1)}}, B=${{r.net_gain_b.toFixed(1)}}`;

  tbodyEl.innerHTML = "";
  for (const row of r.rounds) {{
    const tr = document.createElement("tr");
    const tradeTxt = row.trade_executed
      ? `${{row.trade_qty}} @ ${{row.clearing_price.toFixed(2)}}`
      : (row.trade_blocked_by_war ? "Savaşta Blok" : "—");
    const cells = [
      row.round_num,
      row.round_resource,
      row.market_price.toFixed(2),
      `${{row.action_a.stance[0]}} · ${{row.action_a.trade.side}} ${{row.action_a.trade.quantity}}@${{row.action_a.trade.limit_price.toFixed(1)}}`,
      `${{row.action_b.stance[0]}} · ${{row.action_b.trade.side}} ${{row.action_b.trade.quantity}}@${{row.action_b.trade.limit_price.toFixed(1)}}`,
      tradeTxt,
      row.net_worth_a.toFixed(1),
      row.net_worth_b.toFixed(1),
    ];
    for (const c of cells) {{
      const td = document.createElement("td");
      td.textContent = String(c);
      tr.appendChild(td);
    }}
    tbodyEl.appendChild(tr);
  }}
}}

REPLAYS.forEach((r, idx) => {{
  const opt = document.createElement("option");
  opt.value = String(idx);
  opt.textContent = `${{r.match_id}} — ${{r.agent_a_name}} vs ${{r.agent_b_name}} (Hacim: ${{r.total_trade_volume}})`;
  selectEl.appendChild(opt);
}});
selectEl.addEventListener("change", () => renderReplay(Number(selectEl.value)));
if (REPLAYS.length > 0) renderReplay(0);

const rulesModal = document.getElementById("rulesModal");
document.getElementById("btnRules").addEventListener("click", () => rulesModal.classList.add("open"));
document.getElementById("btnCloseRules").addEventListener("click", () => rulesModal.classList.remove("open"));
rulesModal.addEventListener("click", (e) => {{
  if (e.target === rulesModal) rulesModal.classList.remove("open");
}});
window.addEventListener("keydown", (e) => {{
  if (e.key === "Escape") rulesModal.classList.remove("open");
}});
</script>
</body>
</html>
"""
    output_path.write_text(html_doc, encoding="utf-8")
    return output_path
