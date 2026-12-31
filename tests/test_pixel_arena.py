"""Pixel-Art sprite/animasyon motoru, ikonik karakter kadrosu ve avatar tema testleri."""

from __future__ import annotations

from pathlib import Path

from eko_oyun.desktop.api import DesktopApi


def test_pixel_arena_js_contains_iconic_roster_and_is_offline() -> None:
    js_path = Path("src/eko_oyun/desktop/pixel_arena.js")
    assert js_path.is_file()
    js = js_path.read_text(encoding="utf-8")

    for name in (
        "Geralt of Rivia",
        "Paul Atreides",
        "Littlefinger",
        "Tyrion Lannister",
        "Neo",
        "Jack Sparrow",
        "Sherlock Holmes",
        "Ezio Auditore",
        "DuelCanvasStage",
        "MarketCanvasStage",
        "PixelSFX",
        "renderStudioPreview",
    ):
        assert name in js

    assert "http://" not in js
    assert "https://" not in js


def test_ui_html_mounts_pixel_stages_and_audio_toggle() -> None:
    ui = Path("src/eko_oyun/desktop/ui.html").read_text(encoding="utf-8")
    for token in (
        'src="pixel_arena.js"',
        "replayCanvas",
        "marketCanvas",
        "playCanvas",
        "studioAvatarCanvas",
        "studioAvatarTheme",
        "humanAvatarSelect",
        "btnSound",
    ):
        assert token in ui

    without_svg_ns = ui.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in without_svg_ns
    assert "https://" not in without_svg_ns


def test_studio_persists_avatar_theme(tmp_path: Path) -> None:
    api = DesktopApi(workspace_root=tmp_path)
    info = api.get_studio_info()
    assert "fremen" in info["avatar_themes"]
    genes = info["presets"]["dengeli_stratejist"]["genes"]

    saved = api.save_studio_bot("Gölge Fremen", genes, "fremen")
    assert saved["ok"] is True
    assert saved["avatar_theme"] == "fremen"
    opp = next(o for o in saved["opponents"] if o["name"] == "Gölge Fremen")
    assert opp["avatar_theme"] == "fremen"


def test_all_sprites_are_24x24_hd_pixel_art() -> None:
    import re

    js = Path("src/eko_oyun/desktop/pixel_arena.js").read_text(encoding="utf-8")
    expected = (
        "witcher",
        "fremen",
        "noble",
        "lannister",
        "matrix",
        "pirate",
        "detective",
        "assassin",
        "evo",
        "cyber",
    )
    for key in expected:
        m = re.search(rf"{key}:\s*\{{\s*palette:\s*\{{(.*?)\}},\s*rows:\s*\[(.*?)\]", js, re.S)
        assert m is not None, f"Sprite bulunamadı: {key}"
        palette_keys = set(re.findall(r"\b([A-Za-z]):", m.group(1)))
        rows = re.findall(r'"([A-Za-z.]+)"', m.group(2))
        assert len(rows) == 24, f"{key} satır sayısı 24 değil: {len(rows)}"
        for idx, row in enumerate(rows):
            assert len(row) == 24, f"{key} satır {idx} uzunluğu 24 değil: {len(row)}"
            missing = {ch for ch in row if ch != "." and ch not in palette_keys}
            assert not missing, f"{key} satır {idx} tanımsız palet harfi: {missing}"

    assert "useShadow" in js
    assert "bounceY" in js
    assert "torsoCut" not in js
    assert "#23191d" in js
