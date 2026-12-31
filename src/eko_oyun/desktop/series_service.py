"""Eko Oyun v4.1 — 'Eko Dizi' Canlı Sezon İzleyici Modu (Yönetmen & Spiker Servisi)."""

from __future__ import annotations

from typing import Any, Literal, cast

from eko_oyun.agents import BaseAgent, create_advanced_agents, create_baseline_anchors
from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.market_table import MarketTableEngine, MarketTableReplay
from eko_oyun.models import MatchReplay
from eko_oyun.tournament import ArenaRunner

SERIES_THEMES: tuple[dict[str, str], ...] = (
    {
        "id": "classic",
        "label": "Klasik Entrika",
        "icon": "🎭",
        "desc": "Dengeli ekonomi, ittifaklar ve son tur ihanetleri.",
    },
    {
        "id": "chaos",
        "label": "Kaos ve İhanet",
        "icon": "🗡️",
        "desc": "Yüksek ihanet ödülü ve ağır sömürü vergisiyle sert sezon.",
    },
    {
        "id": "crisis",
        "label": "Büyük Piyasa Krizi",
        "icon": "⚡",
        "desc": "Sık makro şoklar, fırlayan fiyatlar ve kriz fırsatçıları.",
    },
    {
        "id": "neuro",
        "label": "Makine Çağı",
        "icon": "🤖",
        "desc": "Genomlu savaşçılar ile TinyMLP nöral ajanların karma savaşı.",
    },
)

_THEME_IDS: set[str] = {t["id"] for t in SERIES_THEMES}

_EVENT_LABELS: dict[str, str] = {
    "energy_crisis": "Enerji Krizi",
    "data_boom": "Veri Patlaması",
    "tariff_surge": "Tarife Artışı",
}

_SPEAKER_LINES: dict[str, dict[str, str]] = {
    "fair_trader": {
        "cc": "Sözüme sadığım, güzel anlaşma.",
        "betray": "Bunu unutmayacağım!",
        "win_betray": "Kılıcım artık kınında değil.",
        "war": "Ticaret durdu, boşuna zarar.",
        "bluff": "Yalanın kokusunu alırım!",
        "trade": "Adil fiyat, temiz takas.",
    },
    "shark_bot": {
        "cc": "Harika... güvenmeye devam et.",
        "betray": "Güzel hamleydi, takdir ettim.",
        "win_betray": "Kaos tırmanılacak merdivendir!",
        "war": "Oyun şimdi daha eğlenceli.",
        "bluff": "Gülümsememe fazla güvenme!",
        "trade": "Kârlı bir dokunuş oldu.",
    },
    "bayesian_merchant": {
        "cc": "Güven olasılığı yükseldi.",
        "betray": "Sonsal tahminim güncellendi.",
        "win_betray": "Denge bunu gerektirdi.",
        "war": "Çöl fırtınasında takas yok.",
        "bluff": "Sinyal gürültüsü tespit edildi.",
        "trade": "Beklenen değer pozitif.",
    },
    "adaptive_grim": {
        "cc": "Altın aktıkça dostuz.",
        "betray": "Bu borcu ödeyeceksin.",
        "win_betray": "Akıllı olan kazanır.",
        "war": "İkimiz de kaybediyoruz.",
        "bluff": "Saray diliyle yalan söyledin.",
        "trade": "İyi şarap, iyi pazarlık.",
    },
    "q_learner": {
        "cc": "Optimal denge sağlandı.",
        "betray": "Not aldım. Tekrarlanmayacak.",
        "win_betray": "Hesaplanmış bir hamleydi.",
        "war": "Verimsiz sonuç, kayıp yüksek.",
        "bluff": "İpucu yakalandı: blöf!",
        "trade": "Fiyat farkı doğrulandı.",
    },
    "ucb_trader": {
        "cc": "Rüzgâr ikimizden de yana!",
        "betray": "Kaptan sırtından vurulur mu?",
        "win_betray": "Ganimet benim oldu!",
        "war": "Fırtına çıktı, yelkenler fora!",
        "bluff": "Korsan sözü işte, haha!",
        "trade": "Sandık değişimi tamam!",
    },
    "tiny_mlp": {
        "cc": "Senkronize akış devam ediyor.",
        "betray": "Anomali algılandı.",
        "win_betray": "Katmanlarım bunu öngördü.",
        "war": "Sistem kilitlendi.",
        "bluff": "Yanlış sinyal çözüldü!",
        "trade": "Veri transferi tamam.",
    },
    "default": {
        "cc": "Güzel işbirliği!",
        "betray": "İhanet ha?!",
        "win_betray": "Pazarlıkta merhamet yok!",
        "war": "Takas kilitlendi!",
        "bluff": "Blöf yakalandı!",
        "trade": "Temiz takas!",
    },
}


def _theme_configs(theme: str, seed: int, rounds: int) -> tuple[GameConfig, EvolutionConfig]:
    safe_theme = theme if theme in _THEME_IDS else "classic"
    if safe_theme == "chaos":
        game_cfg = GameConfig(
            rounds_per_match=rounds,
            payoff_temptation=16.5,
            trade_exploit_surcharge=2.5,
        )
        evo_mode: Literal["genome", "neuro", "mixed"] = "genome"
    elif safe_theme == "crisis":
        game_cfg = GameConfig(
            rounds_per_match=rounds,
            market_shocks_enabled=True,
            market_shock_prob=0.45,
        )
        evo_mode = "genome"
    elif safe_theme == "neuro":
        game_cfg = GameConfig(rounds_per_match=rounds)
        evo_mode = "mixed"
    else:
        game_cfg = GameConfig(rounds_per_match=rounds)
        evo_mode = "genome"

    evo_cfg = EvolutionConfig(
        seasons=1,
        evolvable_count=4,
        eliminate_count=2,
        seed=seed,
        include_advanced_agents=True,
        evo_mode=evo_mode,
    )
    return game_cfg, evo_cfg


def _speaker_line(agent_id: str, key: str) -> str:
    bank = _SPEAKER_LINES.get(agent_id, _SPEAKER_LINES["default"])
    return bank.get(key, _SPEAKER_LINES["default"].get(key, ""))


def _build_duel_script(replay: MatchReplay) -> list[dict[str, Any]]:
    name_a = replay.agent_a_name
    name_b = replay.agent_b_name
    id_a = replay.agent_a_id
    id_b = replay.agent_b_id
    script: list[dict[str, Any]] = []

    for rec in replay.rounds:
        sa = rec.action_a.stance.value
        sb = rec.action_b.stance.value
        ev = rec.market_event.value
        drama = 18
        res_tr = "Enerji" if rec.round_resource.value == "energy" else "Veri"
        parts: list[str] = []

        if ev != "none":
            parts.append(f"⚡ {_EVENT_LABELS.get(ev, ev)} piyasayı sarstı!")
            drama += 24

        if rec.bluff_a:
            parts.append(f"🎭 {name_a} barış sinyali verip arkadan bıçakladı!")
            drama += 32
            side = "left"
            line = _speaker_line(id_a, "bluff")
        elif rec.bluff_b:
            parts.append(f"🎭 {name_b} barış sinyali verip BLÖF yaptı!")
            drama += 32
            side = "right"
            line = _speaker_line(id_b, "bluff")
        elif sa == "DEFECT" and sb == "DEFECT":
            parts.append(f"🔥 İkisi de ihanet etti! {res_tr} ticareti kilitlendi.")
            drama += 28
            side = "left" if rec.round_num % 2 == 1 else "right"
            line = _speaker_line(id_a if side == "left" else id_b, "war")
        elif sa == "DEFECT" and sb == "COOPERATE":
            parts.append(f"🗡️ {name_a}, {name_b}'nin güvenini sömürüp öne fırladı!")
            drama += 26
            side = "left"
            line = _speaker_line(id_a, "win_betray")
        elif sa == "COOPERATE" and sb == "DEFECT":
            parts.append(f"🗡️ {name_b} sürpriz ihanetle {name_a}'yı ters köşe yaptı!")
            drama += 26
            side = "right"
            line = _speaker_line(id_b, "win_betray")
        else:
            if rec.trade_executed:
                parts.append(
                    f"🤝 Barış içinde {rec.trade_qty} {res_tr} "
                    f"@{rec.clearing_price:.1f} el değiştirdi."
                )
                drama += 10
                side = "left" if rec.round_num % 2 == 1 else "right"
                line = _speaker_line(id_a if side == "left" else id_b, "trade")
            else:
                parts.append(f"🕊️ {name_a} ve {name_b} ateşkesi korudu.")
                side = "right" if rec.round_num % 2 == 0 else "left"
                line = _speaker_line(id_a if side == "left" else id_b, "cc")

        if rec.production_bonus_a > 0:
            parts.append(f"🔨 {name_a} +{rec.production_bonus_a:.0f} üretim bonusu kaptı!")
            drama += 12
        if rec.production_bonus_b > 0:
            parts.append(f"🔨 {name_b} +{rec.production_bonus_b:.0f} üretim bonusu kaptı!")
            drama += 12

        script.append(
            {
                "round_num": rec.round_num,
                "narrator": " ".join(parts),
                "speaker_side": side,
                "speaker_line": line,
                "drama": min(100, drama),
            }
        )
    return script


def _build_market_script(replay: MarketTableReplay) -> list[dict[str, Any]]:
    names = replay.agent_names
    script: list[dict[str, Any]] = []
    for rec in replay.rounds:
        ev = rec.market_event.value
        res_tr = "Enerji" if rec.round_resource.value == "energy" else "Veri"
        drama = 20
        parts: list[str] = []
        if ev != "none":
            parts.append(f"⚡ {_EVENT_LABELS.get(ev, ev)}!")
            drama += 25
        if rec.fills:
            top = rec.fills[0]
            parts.append(
                f"📦 {len(rec.fills)} emir eşleşti! "
                f"{names.get(top.buyer_id, top.buyer_id)} ← "
                f"{names.get(top.seller_id, top.seller_id)} "
                f"({top.quantity} {res_tr}@{top.clearing_price:.1f})."
            )
            drama += min(25, len(rec.fills) * 9)
        else:
            parts.append(f"⏸️ Bu tur {res_tr} tahtasında eşleşme olmadı.")
        if rec.bluffs:
            bnames = ", ".join(names.get(b, b) for b in rec.bluffs)
            parts.append(f"🎭 Blöf yapan: {bnames}!")
            drama += 25
        leader_id = max(rec.net_worths, key=lambda k: rec.net_worths[k])
        parts.append(f"👑 Lider: {names.get(leader_id, leader_id)} ({rec.net_worths[leader_id]:.0f}).")
        script.append(
            {
                "round_num": rec.round_num,
                "narrator": " ".join(parts),
                "drama": min(100, drama),
            }
        )
    return script


def _duel_drama_score(replay: MatchReplay) -> int:
    score = 0
    for rec in replay.rounds:
        if rec.bluff_a or rec.bluff_b:
            score += 5
        if rec.action_a.stance != rec.action_b.stance:
            score += 3
        if rec.market_event.value != "none":
            score += 2
    return score


class SeriesDirector:
    """Eko Dizi sezonu üretir, kürate eder ve izleyici tahminlerini takip eder."""

    def __init__(self) -> None:
        self._season_num: int = 1
        self._theme: str = "classic"
        self._seed: int = 42
        self._episodes: list[dict[str, Any]] = []
        self._watched: set[int] = set()
        self._predictions: dict[int, str] = {}
        self._standings: list[dict[str, Any]] = []
        self._eliminated: list[str] = []
        self._spawned: list[str] = []
        self._has_season: bool = False

    def has_season(self) -> bool:
        return self._has_season

    def generate_season(
        self,
        season_num: int,
        theme: str = "classic",
        seed: int = 42,
        rounds: int = 14,
        extra_agents: list[BaseAgent] | None = None,
    ) -> dict[str, Any]:
        safe_theme = theme if theme in _THEME_IDS else "classic"
        safe_season = max(1, int(season_num))
        safe_seed = int(seed) + safe_season * 97
        safe_rounds = max(8, min(20, int(rounds)))

        game_cfg, evo_cfg = _theme_configs(safe_theme, safe_seed, safe_rounds)
        tour_cfg = TournamentConfig(format="round_robin")
        runner = ArenaRunner(game_cfg, tour_cfg, evo_cfg, extra_agents=extra_agents)
        result = runner.run()
        season = result.seasons[0]
        replays = list(result.all_replays)

        # 1) Açılış: en yüksek ticaret hacimli maç
        ep1_rep = max(replays, key=lambda r: (r.total_trade_volume, r.cooperation_rate))

        # 2) İhanet & Blöf Gecesi: ep1 dışında en yüksek drama puanlı maç
        rem_for_ep3 = [r for r in replays if r.match_id != ep1_rep.match_id] or replays
        ep3_rep = max(rem_for_ep3, key=_duel_drama_score)

        # 3) Zirve Finali: lider iki ajanın maçı (yoksa en yüksek ortalama net değerli)
        top2 = {s.agent_id for s in season.standings[:2]}
        rem_for_ep4 = [
            r for r in replays if r.match_id not in {ep1_rep.match_id, ep3_rep.match_id}
        ] or replays
        ep4_rep = next(
            (r for r in rem_for_ep4 if {r.agent_a_id, r.agent_b_id} == top2),
            max(rem_for_ep4, key=lambda r: r.net_gain_a + r.net_gain_b),
        )

        # 4) 4'lü Pazar özel bölümü (gerçek MarketTableEngine)
        pool: list[BaseAgent] = [
            *create_baseline_anchors(game_cfg),
            *create_advanced_agents(game_cfg),
            *(extra_agents or []),
        ]
        by_id: dict[str, BaseAgent] = {a.agent_id: a for a in pool}
        chosen_market: list[BaseAgent] = []
        for s in season.standings:
            if s.agent_id in by_id and by_id[s.agent_id] not in chosen_market:
                chosen_market.append(by_id[s.agent_id])
            if len(chosen_market) >= 4:
                break
        for a in pool:
            if len(chosen_market) >= 4:
                break
            if a not in chosen_market:
                chosen_market.append(a)
        market_replay = MarketTableEngine(game_cfg).run_table(
            chosen_market[:4], seed=safe_seed + 555
        )

        # Eleme Konseyi verileri
        standings_view = [s.to_dict() for s in season.standings]
        eliminated = [str(e.name or e.agent_id) for e in season.eliminated]
        spawned = [str(sp.name or sp.agent_id) for sp in season.spawned]

        self._season_num = safe_season
        self._theme = safe_theme
        self._seed = int(seed)
        self._watched = set()
        self._predictions = {}
        self._standings = standings_view
        self._eliminated = eliminated
        self._spawned = spawned
        self._has_season = True

        self._episodes = [
            {
                "index": 0,
                "id": "ep_1",
                "number": 1,
                "type": "duel",
                "biome": "tavern",
                "title": "Açılış Çarpışması",
                "teaser": f"{ep1_rep.agent_a_name} ve {ep1_rep.agent_b_name} sezonun perdesini açıyor!",
                "replay": ep1_rep.to_dict(),
                "script": _build_duel_script(ep1_rep),
                "winner_id": ep1_rep.winner_id,
                "contenders": [
                    {"agent_id": ep1_rep.agent_a_id, "name": ep1_rep.agent_a_name, "family": ep1_rep.agent_a_family},
                    {"agent_id": ep1_rep.agent_b_id, "name": ep1_rep.agent_b_name, "family": ep1_rep.agent_b_family},
                ],
            },
            {
                "index": 1,
                "id": "ep_2",
                "number": 2,
                "type": "market",
                "biome": "harbor",
                "title": "Büyük 4'lü Pazar Krizi",
                "teaser": "Dört tüccar ortak emir defterinde servet savaşı veriyor!",
                "replay": market_replay.to_dict(),
                "script": _build_market_script(market_replay),
                "winner_id": str(market_replay.standings[0]["agent_id"]),
                "contenders": [
                    {
                        "agent_id": aid,
                        "name": market_replay.agent_names[aid],
                        "family": market_replay.agent_families[aid],
                    }
                    for aid in market_replay.agent_ids
                ],
            },
            {
                "index": 2,
                "id": "ep_3",
                "number": 3,
                "type": "duel",
                "biome": "shadows",
                "title": "İhanet ve Blöf Gecesi",
                "teaser": f"Gölge sokaklarında {ep3_rep.agent_a_name} vs {ep3_rep.agent_b_name}!",
                "replay": ep3_rep.to_dict(),
                "script": _build_duel_script(ep3_rep),
                "winner_id": ep3_rep.winner_id,
                "contenders": [
                    {"agent_id": ep3_rep.agent_a_id, "name": ep3_rep.agent_a_name, "family": ep3_rep.agent_a_family},
                    {"agent_id": ep3_rep.agent_b_id, "name": ep3_rep.agent_b_name, "family": ep3_rep.agent_b_family},
                ],
            },
            {
                "index": 3,
                "id": "ep_4",
                "number": 4,
                "type": "duel",
                "biome": "matrix" if safe_theme == "neuro" else "throne",
                "title": "Zirve Finali (Taht Maçı)",
                "teaser": f"Sezonun zirvesinde dev randevu: {ep4_rep.agent_a_name} vs {ep4_rep.agent_b_name}!",
                "replay": ep4_rep.to_dict(),
                "script": _build_duel_script(ep4_rep),
                "winner_id": ep4_rep.winner_id,
                "contenders": [
                    {"agent_id": ep4_rep.agent_a_id, "name": ep4_rep.agent_a_name, "family": ep4_rep.agent_a_family},
                    {"agent_id": ep4_rep.agent_b_id, "name": ep4_rep.agent_b_name, "family": ep4_rep.agent_b_family},
                ],
            },
            {
                "index": 4,
                "id": "ep_5",
                "number": 5,
                "type": "council",
                "biome": "dune",
                "title": "Sezon Finali & Eleme Konseyi",
                "teaser": "Şampiyon taç giyiyor, zayıflar arenaya veda ediyor!",
                "standings": standings_view,
                "eliminated": eliminated,
                "spawned": spawned,
                "winner_id": standings_view[0]["agent_id"] if standings_view else None,
                "contenders": [
                    {
                        "agent_id": str(s["agent_id"]),
                        "name": str(s["name"]),
                        "family": str(s["family"]),
                    }
                    for s in standings_view[:4]
                ],
            },
        ]

        return self.get_season_summary()

    def get_season_summary(self) -> dict[str, Any]:
        """Spoiler vermeden sezon rehberini (bölüm kartlarını) döner."""
        theme_meta = next((t for t in SERIES_THEMES if t["id"] == self._theme), SERIES_THEMES[0])
        episodes_public: list[dict[str, Any]] = []
        for ep in self._episodes:
            idx = int(ep["index"])
            episodes_public.append(
                {
                    "index": idx,
                    "id": ep["id"],
                    "number": ep["number"],
                    "type": ep["type"],
                    "biome": ep["biome"],
                    "title": ep["title"],
                    "teaser": ep["teaser"],
                    "contenders": list(ep["contenders"]),
                    "watched": idx in self._watched,
                    "prediction": self._predictions.get(idx),
                }
            )
        return {
            "ok": True,
            "season_num": self._season_num,
            "theme": self._theme,
            "theme_label": theme_meta["label"],
            "theme_icon": theme_meta["icon"],
            "seed": self._seed,
            "episodes": episodes_public,
            "watched_count": len(self._watched),
            "total_episodes": len(self._episodes),
        }

    def get_episode(self, episode_index: int) -> dict[str, Any]:
        idx = int(episode_index)
        if not self._has_season or not (0 <= idx < len(self._episodes)):
            return {"ok": False, "error": "Bölüm bulunamadı."}
        ep = dict(self._episodes[idx])
        ep["season_num"] = self._season_num
        ep["theme"] = self._theme
        ep["watched"] = idx in self._watched
        ep["prediction"] = self._predictions.get(idx)
        ep["total_episodes"] = len(self._episodes)
        return {"ok": True, "episode": ep}

    def predict(self, episode_index: int, agent_id: str) -> dict[str, Any]:
        idx = int(episode_index)
        if not self._has_season or not (0 <= idx < len(self._episodes)):
            return {"ok": False, "error": "Bölüm bulunamadı."}
        ep = self._episodes[idx]
        if ep["type"] == "council":
            return {"ok": False, "error": "Eleme Konseyinde tahmin yapılamaz."}
        valid_ids = {str(c["agent_id"]) for c in ep["contenders"]}
        if str(agent_id) not in valid_ids:
            return {"ok": False, "error": "Geçersiz yarışmacı seçimi."}
        self._predictions[idx] = str(agent_id)
        return {"ok": True, "episode_index": idx, "prediction": str(agent_id)}

    def complete_episode(self, episode_index: int) -> dict[str, Any]:
        idx = int(episode_index)
        if not self._has_season or not (0 <= idx < len(self._episodes)):
            return {"ok": False, "error": "Bölüm bulunamadı."}
        ep = self._episodes[idx]
        first_watch = idx not in self._watched
        self._watched.add(idx)

        pred = self._predictions.get(idx)
        winner = cast(str | None, ep.get("winner_id"))
        pred_result: str | None = None
        if pred is not None and ep["type"] != "council":
            if winner is not None and pred == winner:
                pred_result = "hit"
            else:
                pred_result = "miss"

        return {
            "ok": True,
            "first_watch": first_watch,
            "winner_id": winner,
            "prediction": pred,
            "prediction_result": pred_result,
            "season_finished": len(self._watched) >= len(self._episodes),
            "season_num": self._season_num,
        }
