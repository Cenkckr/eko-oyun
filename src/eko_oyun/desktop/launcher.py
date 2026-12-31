"""Eko Oyun — pywebview masaüstü uygulaması başlatıcısı."""

from __future__ import annotations

import sys
from pathlib import Path

from eko_oyun.desktop.api import DesktopApi


def launch_app(workspace_root: Path | None = None, start_mode: str = "game") -> int:
    """Eko Oyun WebView2 masaüstü penceresini açar."""
    try:
        import webview
    except ImportError:
        print(
            "Hata: 'pywebview' kurulu değil. Kurmak için:\n"
            '  .venv\\Scripts\\python.exe -m pip install -e ".[app]"',
            file=sys.stderr,
        )
        return 1

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        ui_path = Path(str(meipass)) / "eko_oyun" / "desktop" / "ui.html"
    else:
        ui_path = Path(__file__).with_name("ui.html")
    if not ui_path.is_file():
        print(f"Hata: Arayüz dosyası bulunamadı: {ui_path}", file=sys.stderr)
        return 1

    api = DesktopApi(workspace_root=workspace_root or Path.cwd(), start_mode=start_mode)
    webview.create_window(
        "Eko Oyun — Strateji & Ekonomi Arenası",
        url=str(ui_path),
        js_api=api,
        width=1360,
        height=880,
        min_size=(1024, 680),
        background_color="#020617",
    )
    webview.start(gui="edgechromium", http_server=True)
    return 0


def main() -> int:
    return launch_app()
