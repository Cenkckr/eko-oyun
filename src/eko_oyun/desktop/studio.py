"""Eko Oyun — Bot Tasarla Stüdyosu backend'i (kodsuz özel ajan üretici)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from eko_oyun.agents.evolutionary import GENE_BOUNDS
from eko_oyun.agents.loader import load_custom_agents
from eko_oyun.config import GameConfig

_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9ÇĞİÖŞÜçğıöşü _-]{2,32}$")
_SAFE_STUDIO_FILE_RE = re.compile(r"^studio_[a-z0-9_]{1,40}\.py$")

_TR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

AVATAR_THEMES: tuple[str, ...] = (
    "witcher",
    "fremen",
    "matrix",
    "pirate",
    "detective",
    "assassin",
    "noble",
    "lannister",
)

STUDIO_PRESETS: dict[str, dict[str, Any]] = {
    "bariscil_tuccar": {
        "label": "Barışçıl Tüccar",
        "genes": {
            "init_coop_prob": 0.95,
            "retaliation_rate": 0.60,
            "forgiveness_rate": 0.70,
            "greed_defect_rate": 0.05,
            "endgame_defect_rounds": 1.0,
            "buy_margin": 1.4,
            "sell_margin": 1.4,
            "trade_aggression": 0.75,
            "value_threshold": 1.0,
            "risk_price_shift": 0.0,
            "reputation_threshold": 0.42,
        },
    },
    "sert_avci": {
        "label": "Sert Avcı",
        "genes": {
            "init_coop_prob": 0.35,
            "retaliation_rate": 0.95,
            "forgiveness_rate": 0.15,
            "greed_defect_rate": 0.55,
            "endgame_defect_rounds": 4.0,
            "buy_margin": 2.8,
            "sell_margin": 2.8,
            "trade_aggression": 0.85,
            "value_threshold": 1.5,
            "risk_price_shift": -0.4,
            "reputation_threshold": 0.55,
        },
    },
    "dengeli_stratejist": {
        "label": "Dengeli Stratejist",
        "genes": {
            "init_coop_prob": 0.75,
            "retaliation_rate": 0.80,
            "forgiveness_rate": 0.45,
            "greed_defect_rate": 0.15,
            "endgame_defect_rounds": 2.0,
            "buy_margin": 1.8,
            "sell_margin": 1.8,
            "trade_aggression": 0.65,
            "value_threshold": 1.2,
            "risk_price_shift": 0.0,
            "reputation_threshold": 0.45,
        },
    },
}


def _slugify(name: str) -> str:
    ascii_name = name.translate(_TR_MAP).lower()
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_name).strip("_")
    return slug[:36] or "bot"


def _clamp_genes(genes: dict[str, float]) -> dict[str, float]:
    clamped: dict[str, float] = {}
    for key, (lo, hi) in GENE_BOUNDS.items():
        raw = float(genes.get(key, (lo + hi) / 2.0))
        clamped[key] = round(max(lo, min(hi, raw)), 4)
    return clamped


def save_custom_genome_bot(
    bot_name: str,
    genes: dict[str, float],
    custom_dir: Path,
    avatar_theme: str = "witcher",
) -> dict[str, Any]:
    """Kullanıcının slider'larla tasarladığı botu `studio_<slug>.py` olarak kaydeder."""
    cleaned_name = str(bot_name).strip()
    if not _SAFE_NAME_RE.match(cleaned_name):
        return {
            "ok": False,
            "error": "Bot adı 2-32 karakter olmalı (harf, rakam, boşluk, '_', '-').",
        }

    slug = _slugify(cleaned_name)
    filename = f"studio_{slug}.py"
    if not _SAFE_STUDIO_FILE_RE.match(filename):
        return {"ok": False, "error": "Geçersiz bot dosya adı üretildi."}

    class_name = "Studio" + "".join(part.capitalize() for part in slug.split("_")) + "Bot"
    agent_id = f"studio_{slug}"
    clamped = _clamp_genes(genes)
    safe_theme = avatar_theme if avatar_theme in AVATAR_THEMES else "witcher"

    custom_dir.mkdir(parents=True, exist_ok=True)
    target = (custom_dir / filename).resolve()
    if target.parent != custom_dir.resolve():
        return {"ok": False, "error": "Güvenlik reddi: geçersiz hedef yol."}

    gene_lines = ",\n            ".join(f"{k}={v}" for k, v in clamped.items())
    source = (
        f'"""Bot Tasarla Stüdyosu tarafından üretildi: {cleaned_name}."""\n\n'
        "from __future__ import annotations\n\n"
        "from eko_oyun.agents.evolutionary import GenomeAgent, StrategyGenome\n"
        "from eko_oyun.config import GameConfig\n\n\n"
        f"class {class_name}(GenomeAgent):\n"
        f'    """Özel stüdyo botu: {cleaned_name}."""\n\n'
        "    def __init__(self, config: GameConfig | None = None) -> None:\n"
        "        genome = StrategyGenome(\n"
        f"            {gene_lines},\n"
        "        )\n"
        "        super().__init__(\n"
        f'            agent_id="{agent_id}",\n'
        f'            name="{cleaned_name}",\n'
        "            genome=genome,\n"
        "            config=config,\n"
        "            generation=0,\n"
        "        )\n"
        '        self.family = "custom"\n'
        "        self.is_anchor = True\n"
        f'        self.avatar_theme = "{safe_theme}"\n'
    )
    target.write_text(source, encoding="utf-8")

    # Üretilen botun yüklenebilir olduğunu doğrula
    loaded = load_custom_agents(custom_dir, GameConfig())
    if not any(a.agent_id == agent_id for a in loaded):
        return {"ok": False, "error": "Üretilen bot yüklenemedi."}

    return {
        "ok": True,
        "filename": filename,
        "agent_id": agent_id,
        "name": cleaned_name,
        "path": str(target),
        "genes": clamped,
        "avatar_theme": safe_theme,
    }


def list_custom_bots(custom_dir: Path) -> list[dict[str, Any]]:
    """Özel bot klasöründeki mevcut botları listeler."""
    if not custom_dir.exists() or not custom_dir.is_dir():
        return []
    result: list[dict[str, Any]] = []
    for py_file in sorted(custom_dir.glob("*.py")):
        if py_file.name.startswith("_"):
            continue
        result.append(
            {
                "filename": py_file.name,
                "deletable": bool(_SAFE_STUDIO_FILE_RE.match(py_file.name)),
                "path": str(py_file),
            }
        )
    return result


def delete_custom_bot(filename: str, custom_dir: Path) -> dict[str, Any]:
    """Yalnızca `studio_*.py` stüdyo botlarını güvenle siler."""
    cleaned = str(filename).strip()
    if not _SAFE_STUDIO_FILE_RE.match(cleaned):
        return {"ok": False, "error": "Yalnızca stüdyo botları (studio_*.py) silinebilir."}

    root = custom_dir.resolve()
    target = (root / cleaned).resolve()
    if target.parent != root or not target.is_file():
        return {"ok": False, "error": f"Bot dosyası bulunamadı: {cleaned}"}

    target.unlink()
    return {"ok": True, "deleted": cleaned}
