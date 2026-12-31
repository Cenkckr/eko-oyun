"""Eko Oyun — Dış klasörden özel Python bot (*.py) yükleyici."""

from __future__ import annotations

import importlib.util
import inspect
from pathlib import Path
from typing import Any

from eko_oyun.agents.base import BaseAgent
from eko_oyun.config import GameConfig


def load_custom_agents(
    agent_dir: Path,
    config: GameConfig | None = None,
) -> list[BaseAgent]:
    """Verilen klasördeki `*.py` dosyalarından `BaseAgent` alt sınıflarını yükler."""
    if not agent_dir.exists() or not agent_dir.is_dir():
        raise FileNotFoundError(f"Özel bot klasörü bulunamadı: {agent_dir}")

    cfg = config or GameConfig()
    loaded: list[BaseAgent] = []
    seen_ids: set[str] = set()

    for idx, py_file in enumerate(sorted(agent_dir.glob("*.py")), start=1):
        if py_file.name.startswith("_"):
            continue

        mod_name = f"eko_oyun_custom_{idx}_{py_file.stem}"
        spec = importlib.util.spec_from_file_location(mod_name, py_file)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                obj is BaseAgent
                or not issubclass(obj, BaseAgent)
                or obj.__module__ != module.__name__
                or inspect.isabstract(obj)
            ):
                continue

            ctor: Any = obj
            try:
                instance: BaseAgent = ctor(config=cfg)
            except TypeError:
                instance = ctor()

            instance.is_anchor = True
            if instance.agent_id in seen_ids:
                instance.agent_id = f"{instance.agent_id}_{idx}"
            seen_ids.add(instance.agent_id)
            loaded.append(instance)

    return loaded
