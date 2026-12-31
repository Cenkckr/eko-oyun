"""Eko Oyun v4 — Tam ekran 16-bit Pixel-Art Oyun Modu backend servisi.

Mevcut deterministik çekirdek motor (`engine.py`, `market_table.py`, `validator.py`)
ve `CONST.md` değişmezleri bozulmadan; Şampiyona Kariyeri, Sonsuz Roguelike Koşusu,
oynanabilir 4'lü Pazar Masası ve Lonca yönetimini sağlar.
"""

from __future__ import annotations

import json
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

from eko_oyun.agents import (
    BaseAgent,
    GenomeAgent,
    StrategyGenome,
)
from eko_oyun.config import GameConfig
from eko_oyun.desktop.series_service import SERIES_THEMES, SeriesDirector
from eko_oyun.engine import (
    _derive_seed,
    apply_market_event_price,
    compute_production_bonus,
    sample_market_event,
    step_market_price,
)
from eko_oyun.market_table import MarketTableEngine, MarketTradeFill
from eko_oyun.models import (
    AgentAction,
    MarketEvent,
    PlayerState,
    PublicRoundSummary,
    Resource,
    RoundObservation,
    Signal,
    Stance,
    TradeOrder,
    TradeSide,
)
from eko_oyun.validator import validate_action

PLAYABLE_HEROES: tuple[dict[str, str], ...] = (
    {
        "id": "witcher",
        "name": "Geralt of Rivia",
        "title": "Gümüş Tüccar",
        "universe": "The Witcher",
        "quote": "Sözüne sadık olana adilim. İhanet edene kılıç.",
        "color": "#38bdf8",
    },
    {
        "id": "fremen",
        "name": "Paul Atreides",
        "title": "Baharat Kâhini",
        "universe": "Dune",
        "quote": "Piyasayı kontrol eden, geleceği de görür.",
        "color": "#0ea5e9",
    },
    {
        "id": "matrix",
        "name": "Neo",
        "title": "Seçilmiş Analist",
        "universe": "The Matrix",
        "quote": "Fiyatların arkasındaki kodu görebiliyorum.",
        "color": "#22c55e",
    },
    {
        "id": "pirate",
        "name": "Jack Sparrow",
        "title": "Kurnaz Kaptan",
        "universe": "Karayip Korsanları",
        "quote": "Bu piyasada tek kural: fırsat kaçmadan yakala!",
        "color": "#ec4899",
    },
    {
        "id": "detective",
        "name": "Sherlock Holmes",
        "title": "İpucu Avcısı",
        "universe": "Sherlock Holmes",
        "quote": "İmkânsızı elediğinde geriye kâr kalır.",
        "color": "#06b6d4",
    },
    {
        "id": "assassin",
        "name": "Ezio Auditore",
        "title": "Gölge Banker",
        "universe": "Assassin's Creed",
        "quote": "Sessizce al, zamanında sat.",
        "color": "#14b8a6",
    },
    {
        "id": "lannister",
        "name": "Tyrion Lannister",
        "title": "Kraliyet Maliyecisi",
        "universe": "Game of Thrones",
        "quote": "Bir Lannister pazarlığını her zaman kazanır.",
        "color": "#f59e0b",
    },
    {
        "id": "noble",
        "name": "Littlefinger",
        "title": "Kaos Mimarı",
        "universe": "Game of Thrones",
        "quote": "Kaos bir çukur değil, tırmanılacak merdivendir.",
        "color": "#ef4444",
    },
)

CAMPAIGN_STAGES: tuple[dict[str, Any], ...] = (
    {
        "id": "stage_1",
        "order": 1,
        "slug": "kaer_morhen",
        "title": "Kaer Morhen Hanı",
        "opponent_id": "fair_trader",
        "opponent_name": "Geralt of Rivia",
        "opponent_theme": "witcher",
        "rounds": 10,
        "biome": "tavern",
        "reward_gold": 80,
        "seed": 101,
        "is_boss": False,
        "intro_line": "Adil bir takas mı istiyorsun? Görelim bakalım sözünde duracak mısın.",
        "win_line": "İyi ticaret yaptın. Kurt madalyonu sana yol göstersin.",
        "lose_line": "Bir dahaki sefere daha dikkatli pazarlık et.",
    },
    {
        "id": "stage_2",
        "order": 2,
        "slug": "tortuga",
        "title": "Tortuga Limanı",
        "opponent_id": "ucb_trader",
        "opponent_name": "Jack Sparrow",
        "opponent_theme": "pirate",
        "rounds": 12,
        "biome": "harbor",
        "reward_gold": 100,
        "seed": 202,
        "is_boss": False,
        "intro_line": "Kuzey mi? Benim pusulam her zaman en kârlı sandığı gösterir!",
        "win_line": "Vay canına, ganimeti elimden kaptın kaptan!",
        "lose_line": "Haha! Bir sandık daha bana kaldı dostum.",
    },
    {
        "id": "stage_3",
        "order": 3,
        "slug": "baker_street",
        "title": "Baker Sokağı",
        "opponent_id": "q_learner",
        "opponent_name": "Sherlock Holmes",
        "opponent_theme": "detective",
        "rounds": 14,
        "biome": "london",
        "reward_gold": 120,
        "seed": 303,
        "is_boss": False,
        "intro_line": "İlk hamleni görmeden bile üç olasılığı hesapladım.",
        "win_line": "Etkileyici... Verilerimde küçük bir sapma oldu.",
        "lose_line": "Basit bir çıkarımdı dostum.",
    },
    {
        "id": "stage_4",
        "order": 4,
        "slug": "red_keep",
        "title": "Kızıl Kale",
        "opponent_id": "adaptive_grim",
        "opponent_name": "Tyrion Lannister",
        "opponent_theme": "lannister",
        "rounds": 16,
        "biome": "throne",
        "reward_gold": 140,
        "seed": 404,
        "is_boss": False,
        "intro_line": "Altın konuşur. Bakalım şarabım bitmeden beni geçebilecek misin?",
        "win_line": "Kadehim sana kalkıyor. Taht salonu cesur tüccarları sever.",
        "lose_line": "Saray oyunlarında biraz daha tecrübe gerek.",
    },
    {
        "id": "stage_5",
        "order": 5,
        "slug": "arrakis",
        "title": "Arrakis Çölü",
        "opponent_id": "bayesian_merchant",
        "opponent_name": "Paul Atreides",
        "opponent_theme": "fremen",
        "rounds": 16,
        "biome": "dune",
        "reward_gold": 160,
        "seed": 505,
        "is_boss": False,
        "intro_line": "Kumların altındaki her olasılığı tarttım. Başlayalım.",
        "win_line": "Beklemediğim bir yol açtın. Çöl sana selam veriyor.",
        "lose_line": "Olasılıklar zaten bu sonu gösteriyordu.",
    },
    {
        "id": "stage_6",
        "order": 6,
        "slug": "shadows",
        "title": "Gölgeler Konseyi",
        "opponent_id": "shark_bot",
        "opponent_name": "Littlefinger",
        "opponent_theme": "noble",
        "rounds": 18,
        "biome": "shadows",
        "reward_gold": 180,
        "seed": 606,
        "is_boss": False,
        "intro_line": "Sana barış sözü veriyorum... en azından işime yarayana kadar.",
        "win_line": "Tebrikler, kendi oyunumda beni alt ettin.",
        "lose_line": "Güven pahalı bir lükstür, değil mi?",
    },
    {
        "id": "stage_7",
        "order": 7,
        "slug": "zion_core",
        "title": "Zion Çekirdeği",
        "opponent_id": "tiny_mlp",
        "opponent_name": "Neo",
        "opponent_theme": "matrix",
        "rounds": 20,
        "biome": "matrix",
        "reward_gold": 250,
        "seed": 707,
        "is_boss": True,
        "intro_line": "Artık rakamları değil, sistemin ta kendisini görüyorum. Hazır mısın?",
        "win_line": "Sistemi kırdın... Arena şampiyonu sensin!",
        "lose_line": "Matris hâlâ benden yana. Tekrar dene.",
    },
)

RELIC_CATALOG: tuple[dict[str, str], ...] = (
    {
        "id": "gold_pouch",
        "name": "Altın Kese",
        "icon": "💰",
        "desc": "Her maçın başında +15 bonus altınla başla.",
        "rarity": "common",
    },
    {
        "id": "master_hammer",
        "name": "Usta Çekiç",
        "icon": "🔨",
        "desc": "Üretim/uzmanlaşma bonusun +%50 daha fazla altın kazandırır.",
        "rarity": "common",
    },
    {
        "id": "oracle_lens",
        "name": "Kahin Merceği",
        "icon": "🔮",
        "desc": "Rakibin geçmiş ihanet/blöf eğilimine göre risk uyarısı verir.",
        "rarity": "rare",
    },
    {
        "id": "guild_insurance",
        "name": "Lonca Sigortası",
        "icon": "🛡️",
        "desc": "Tek taraflı ihanete (C/D) uğradığında zararının %35'i iade edilir.",
        "rarity": "rare",
    },
    {
        "id": "crisis_hunter",
        "name": "Kriz Fırsatçısı",
        "icon": "⚡",
        "desc": "Makro şok turlarında gerçekleşen her takastan +4 altın kazan.",
        "rarity": "rare",
    },
    {
        "id": "diplomat_ring",
        "name": "Diplomat Yüzüğü",
        "icon": "💍",
        "desc": "Karşılıklı işbirliği (C/C) turlarında +2.5 ekstra altın kazan.",
        "rarity": "common",
    },
    {
        "id": "merchant_compass",
        "name": "Tüccar Pusulası",
        "icon": "🧭",
        "desc": "Roguelike maç sonu skoruna +%20 çarpan ekler.",
        "rarity": "epic",
    },
    {
        "id": "heart_elixir",
        "name": "Can İksiri",
        "icon": "❤️",
        "desc": "Anında +1 kalp yeniler (maks. 4 kalp).",
        "rarity": "epic",
    },
)

GUILD_CONTRACTS: tuple[dict[str, Any], ...] = (
    {
        "id": "trade_master",
        "title": "Usta Tüccar",
        "icon": "📦",
        "desc": "Tek bir maçta en az 5 takas gerçekleştir.",
        "target": 5,
        "reward_gold": 120,
    },
    {
        "id": "bazaar_king",
        "title": "Pazar Kralı",
        "icon": "👑",
        "desc": "4'lü Pazar Masasında ilk 2'ye gir.",
        "target": 2,
        "reward_gold": 160,
    },
    {
        "id": "clean_hands",
        "title": "Temiz Eller",
        "icon": "🕊️",
        "desc": "Hiç ihanet etmeden 1v1 düello kazan.",
        "target": 1,
        "reward_gold": 140,
    },
)

CHARACTER_LINES: dict[str, dict[str, str]] = {
    "fair_trader": {
        "intro": "Dürüst oynarsan adil davranırım.",
        "cc": "Güzel anlaşma, böyle devam.",
        "dc_betrayed": "Bunu unutmayacağım!",
        "cd_betrayed_opp": "Kılıçlar konuşuyor artık.",
        "dd_war": "Ticaret durdu. İyi olmadı.",
        "trade": "Adil fiyat, temiz el.",
        "bluff": "Sözünle hareketin çelişiyor!",
        "shock": "Piyasa dalgalı, dikkat!",
    },
    "ucb_trader": {
        "intro": "Bakalım bugün rüzgâr ne yönden esiyor?",
        "cc": "Harika! Rom yerine altın!",
        "dc_betrayed": "Ah, sırtımdan mı vurdun?",
        "cd_betrayed_opp": "Kaptan bazen kuralı esnetir!",
        "dd_war": "Fırtına çıktı, yelkenleri topla!",
        "trade": "İyi bir ganimet değişimi!",
        "bluff": "Korsan sözü işte, haha!",
        "shock": "Dalgalar yükseliyor!",
    },
    "q_learner": {
        "intro": "Örüntülerini kaydediyorum.",
        "cc": "Optimal denge korundu.",
        "dc_betrayed": "İlginç. Tabloma işledim.",
        "cd_betrayed_opp": "Hesaplanmış bir hamleydi.",
        "dd_war": "Verimsiz sonuç. Kayıp büyük.",
        "trade": "Fiyat farkı doğrulandı.",
        "bluff": "Yalan sinyali tespit edildi!",
        "shock": "Yeni değişken: makro şok.",
    },
    "adaptive_grim": {
        "intro": "İyi şarap ve iyi pazarlık severim.",
        "cc": "Kazandığımız sürece dostuz.",
        "dc_betrayed": "Borcunu ödeyeceksin.",
        "cd_betrayed_opp": "Akıllı olan kazanır.",
        "dd_war": "İki taraf da kaybediyor.",
        "trade": "Altın el değiştirdi, güzel.",
        "bluff": "Saray diliyle yalan söyledin.",
        "shock": "Krizde fiyatlar oynar.",
    },
    "bayesian_merchant": {
        "intro": "Olasılıklar netleşiyor.",
        "cc": "Güven katsayısı yükseldi.",
        "dc_betrayed": "Sonsal inancım güncellendi.",
        "cd_betrayed_opp": "Denge bunu gerektirdi.",
        "dd_war": "Çöl fırtınasında takas yok.",
        "trade": "Beklenen değer pozitif.",
        "bluff": "Sinyal gürültüsü tespit edildi.",
        "shock": "Baharat fiyatları fırladı!",
    },
    "shark_bot": {
        "intro": "Barışalım mı? Tabii ki... şimdilik.",
        "cc": "Güzel, güvenini kazanıyorum.",
        "dc_betrayed": "Beni şaşırttın, bravo.",
        "cd_betrayed_opp": "Kaos bir merdivendir!",
        "dd_war": "Oyun sertleşti.",
        "trade": "Kârlı bir dokunuş oldu.",
        "bluff": "Gülümsemem hep gerçektir... değil.",
        "shock": "Kriz, benim en sevdiğim mevsim!",
    },
    "tiny_mlp": {
        "intro": "Nöral ağım seni izliyor.",
        "cc": "Senkronize akış sağlandı.",
        "dc_betrayed": "Anomali algılandı.",
        "cd_betrayed_opp": "Katmanlarım bunu öngördü.",
        "dd_war": "Sistem kilitlendi.",
        "trade": "Veri paketi aktarıldı.",
        "bluff": "Yanlış sinyal yakalandı!",
        "shock": "Matris dalgalanıyor!",
    },
    "default": {
        "intro": "Arenaya hoş geldin!",
        "cc": "Güzel işbirliği!",
        "dc_betrayed": "İhanet ha?!",
        "cd_betrayed_opp": "Pazarlıkta merhamet yok!",
        "dd_war": "Takas kilitlendi!",
        "trade": "Takas tamamlandı!",
        "bluff": "Blöf yakalandı!",
        "shock": "Makro şok geldi!",
    },
}

_BIOMES: tuple[str, ...] = ("tavern", "harbor", "london", "throne", "dune", "shadows", "matrix")
_ROGUELIKE_POOL: tuple[str, ...] = (
    "fair_trader",
    "ucb_trader",
    "q_learner",
    "adaptive_grim",
    "bayesian_merchant",
    "shark_bot",
    "tiny_mlp",
)
_RECRUIT_COST = 100
_MAX_GUILD_LEVEL = 5

_RELIC_BY_ID: dict[str, dict[str, str]] = {r["id"]: r for r in RELIC_CATALOG}
_STAGE_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in CAMPAIGN_STAGES}


def _pick_dialogue(
    opponent_id: str,
    record: dict[str, Any] | None,
    market_event: str,
) -> str:
    bank = CHARACTER_LINES.get(opponent_id, CHARACTER_LINES["default"])
    if record is None:
        return bank["intro"]
    st_a = record["action_a"]["stance"]
    st_b = record["action_b"]["stance"]
    if record.get("bluff_a"):
        return bank["bluff"]
    if market_event != "none" and not record.get("trade_executed"):
        return bank["shock"]
    if st_a == "COOPERATE" and st_b == "COOPERATE":
        return bank["trade"] if record.get("trade_executed") else bank["cc"]
    if st_a == "DEFECT" and st_b == "COOPERATE":
        return bank["dc_betrayed"]
    if st_a == "COOPERATE" and st_b == "DEFECT":
        return bank["cd_betrayed_opp"]
    return bank["dd_war"]


def _compute_smart_prices(
    market_price: float,
    own_val: float,
    min_price: float,
    max_price: float,
) -> list[dict[str, Any]]:
    def clamp(val: float) -> float:
        return round(max(min_price, min(max_price, val)), 1)

    return [
        {"key": "cheap", "label": "Ucuz", "price": clamp(market_price - 2.0)},
        {"key": "market", "label": "Piyasa", "price": clamp(market_price)},
        {"key": "value", "label": "Değerim", "price": clamp(own_val)},
        {"key": "high", "label": "Yüksek", "price": clamp(market_price + 2.0)},
    ]


class GameDuelSession:
    """1v1 oyun modu oturumu (Şampiyona / Roguelike / Hızlı Düello)."""

    def __init__(
        self,
        opponent: BaseAgent,
        config: GameConfig,
        *,
        seed: int = 42,
        mode: str = "quick",
        biome: str = "tavern",
        stage_id: str | None = None,
        floor: int = 1,
        active_relics: tuple[str, ...] = (),
        intro_line: str | None = None,
    ) -> None:
        from eko_oyun.desktop.api import HumanMatchSession

        self._inner = HumanMatchSession(opponent, config, seed=seed)
        self.mode = mode
        self.biome = biome if biome in _BIOMES else "tavern"
        self.stage_id = stage_id
        self.floor = floor
        self.active_relics = tuple(r for r in active_relics if r in _RELIC_BY_ID)
        self._intro_line = intro_line
        self._last_triggers: list[str] = []
        self._opp_defect_count = 0
        self._human_defect_count = 0

        if self.mode == "roguelike" and "gold_pouch" in self.active_relics:
            self._inner._human.gold += 15.0
            self._last_triggers.append("💰 Altın Kese: +15.0 altın!")

    @property
    def finished(self) -> bool:
        return self._inner.finished

    def get_state(self) -> dict[str, Any]:
        st = self._inner.get_state()
        records: list[dict[str, Any]] = st.get("records", [])
        last_rec = records[-1] if records else None
        own_v = (
            float(st["human"]["v_energy"])
            if st["round_resource"] == "energy"
            else float(st["human"]["v_data"])
        )
        limits = st["limits"]
        smart_prices = _compute_smart_prices(
            float(st["market_price"]),
            own_v,
            float(limits["min_price"]),
            float(limits["max_price"]),
        )
        opp_id = str(st["opponent"]["agent_id"])
        dialogue = (
            self._intro_line
            if last_rec is None and self._intro_line
            else _pick_dialogue(opp_id, last_rec, str(st["market_event"]))
        )
        bluff_warning = False
        if (
            self.mode == "roguelike"
            and "oracle_lens" in self.active_relics
            and len(records) >= 1
        ):
            bluff_warning = (self._opp_defect_count / len(records)) >= 0.35

        st["mode"] = self.mode
        st["biome"] = self.biome
        st["stage_id"] = self.stage_id
        st["floor"] = self.floor
        st["active_relics"] = [_RELIC_BY_ID[r] for r in self.active_relics]
        st["relic_triggers"] = list(self._last_triggers)
        st["opp_dialogue"] = dialogue
        st["bluff_warning"] = bluff_warning
        st["smart_prices"] = smart_prices
        st["human_defects"] = self._human_defect_count
        return st

    def play_turn(
        self,
        stance: str,
        side: str,
        quantity: int,
        limit_price: float,
        signal: str = "none",
    ) -> dict[str, Any]:
        self._last_triggers = []
        res = self._inner.play_turn(stance, side, quantity, limit_price, signal)
        if not res.get("ok"):
            res["state"] = self.get_state()
            return res

        rec = res["last_round"]
        if rec["action_b"]["stance"] == "DEFECT":
            self._opp_defect_count += 1
        if rec["action_a"]["stance"] == "DEFECT":
            self._human_defect_count += 1

        if self.mode == "roguelike" and self.active_relics:
            bonus = 0.0
            st_a = rec["action_a"]["stance"]
            st_b = rec["action_b"]["stance"]
            if "diplomat_ring" in self.active_relics and st_a == "COOPERATE" and st_b == "COOPERATE":
                bonus += 2.5
                self._last_triggers.append("💍 Diplomat Yüzüğü: +2.5 altın")
            if (
                "crisis_hunter" in self.active_relics
                and rec.get("market_event") != "none"
                and rec.get("trade_executed")
            ):
                bonus += 4.0
                self._last_triggers.append("⚡ Kriz Fırsatçısı: +4.0 altın")
            if (
                "guild_insurance" in self.active_relics
                and st_a == "COOPERATE"
                and st_b == "DEFECT"
                and rec["gold_delta_a"] < 0
            ):
                refund = round(abs(float(rec["gold_delta_a"])) * 0.35, 2)
                bonus += refund
                self._last_triggers.append(f"🛡️ Lonca Sigortası: +{refund:.1f} iade")
            if (
                "master_hammer" in self.active_relics
                and float(rec.get("production_bonus_a", 0.0)) > 0
            ):
                extra = round(float(rec["production_bonus_a"]) * 0.5, 2)
                bonus += extra
                self._last_triggers.append(f"🔨 Usta Çekiç: +{extra:.1f} altın")

            if bonus > 0:
                self._inner._human.gold += bonus

        res["state"] = self.get_state()
        return res


class HumanMarketSession:
    """Oynanabilir 4 oyunculu ortak emir defterli (Double-Auction) Pazar Masası."""

    def __init__(
        self,
        opponents: list[BaseAgent],
        config: GameConfig,
        *,
        seed: int = 42,
        biome: str = "harbor",
    ) -> None:
        if len(opponents) != 3:
            raise ValueError("4'lü Pazar Masası için tam 3 rakip ajan gereklidir.")

        self.config = config
        self.seed = seed
        self.biome = biome if biome in _BIOMES else "harbor"
        self._rng = random.Random(seed)
        self._opponents: list[BaseAgent] = []

        # Aynı ID'li bot çakışmasını engelle
        used_ids = {"human"}
        for idx, opp in enumerate(opponents):
            if opp.agent_id in used_ids:
                opp.agent_id = f"{opp.agent_id}_{idx + 1}"
                opp.name = f"{opp.name}-{idx + 1}"
            used_ids.add(opp.agent_id)
            opp.reset(_derive_seed(seed, idx + 2))
            self._opponents.append(opp)

        self._agent_ids: list[str] = ["human", *(o.agent_id for o in self._opponents)]
        self._agent_names: dict[str, str] = {"human": "Sen"}
        self._agent_families: dict[str, str] = {"human": "custom"}
        for opp in self._opponents:
            self._agent_names[opp.agent_id] = opp.name
            self._agent_families[opp.agent_id] = opp.family

        self._states: dict[str, PlayerState] = {}
        self._init_nw: dict[str, float] = {}
        self._histories: dict[str, list[PublicRoundSummary]] = {}
        self._coop_counts: dict[str, int] = {}
        self._fill_counts: dict[str, int] = {}
        self._bluff_counts: dict[str, int] = {}
        self._traded_in_cycle: dict[str, bool] = {}

        for aid in self._agent_ids:
            v_e = self._rng.choice(config.valuation_choices)
            v_d = config.valuation_sum - v_e
            st = PlayerState(
                agent_id=aid,
                gold=config.initial_gold,
                energy=config.initial_energy,
                data=config.initial_data,
                v_energy=v_e,
                v_data=v_d,
            )
            self._states[aid] = st
            self._init_nw[aid] = st.net_worth()
            self._histories[aid] = []
            self._coop_counts[aid] = 0
            self._fill_counts[aid] = 0
            self._bluff_counts[aid] = 0
            self._traded_in_cycle[aid] = False

        self._market_prices: dict[Resource, float] = {
            Resource.ENERGY: config.base_market_price,
            Resource.DATA: config.base_market_price,
        }
        self._round_num = 1
        self._current_resource = Resource.ENERGY
        base_p = step_market_price(
            self._market_prices[self._current_resource], self._rng, config
        )
        self._current_event = sample_market_event(
            self._round_num, self._current_resource, self._rng, config
        )
        self._current_price = apply_market_event_price(
            base_p, self._current_resource, self._current_event, config
        )
        self._market_prices[self._current_resource] = self._current_price
        self._rounds: list[dict[str, Any]] = []
        self._human_trades = 0
        self.finished = False

    def _public_players(self) -> list[dict[str, Any]]:
        rounds_done = len(self._rounds)
        out: list[dict[str, Any]] = []
        for aid in self._agent_ids:
            st = self._states[aid]
            rep = (
                self._coop_counts[aid] / rounds_done
                if rounds_done > 0
                else self.config.initial_reputation
            )
            entry: dict[str, Any] = {
                "agent_id": aid,
                "name": self._agent_names[aid],
                "family": self._agent_families[aid],
                "reputation": round(rep, 4),
                "trades_filled": self._fill_counts[aid],
                "bluffs": self._bluff_counts[aid],
                "is_human": aid == "human",
            }
            if aid == "human" or self.finished:
                entry["gold"] = round(st.gold, 2)
                entry["net_worth"] = round(st.net_worth(), 2)
                entry["net_gain"] = round(st.net_worth() - self._init_nw[aid], 2)
            out.append(entry)
        return out

    def get_state(self) -> dict[str, Any]:
        h_st = self._states["human"]
        own_v = (
            h_st.v_energy if self._current_resource == Resource.ENERGY else h_st.v_data
        )
        state: dict[str, Any] = {
            "mode": "market",
            "biome": self.biome,
            "seed": self.seed,
            "round_num": min(self._round_num, self.config.rounds_per_match),
            "total_rounds": self.config.rounds_per_match,
            "finished": self.finished,
            "round_resource": self._current_resource.value,
            "market_event": self._current_event.value,
            "market_price": round(self._current_price, 2),
            "human": {
                "gold": round(h_st.gold, 2),
                "energy": h_st.energy,
                "data": h_st.data,
                "v_energy": h_st.v_energy,
                "v_data": h_st.v_data,
                "net_worth": round(h_st.net_worth(), 2),
                "net_gain": round(h_st.net_worth() - self._init_nw["human"], 2),
                "trades_filled": self._human_trades,
            },
            "limits": {
                "min_price": self.config.min_price,
                "max_price": self.config.max_price,
                "max_trade_qty": self.config.max_trade_qty,
            },
            "smart_prices": _compute_smart_prices(
                self._current_price, own_v, self.config.min_price, self.config.max_price
            ),
            "players": self._public_players(),
            "rounds": list(self._rounds),
            "last_round": self._rounds[-1] if self._rounds else None,
        }
        if self.finished:
            standings = sorted(
                self._agent_ids,
                key=lambda aid: -(self._states[aid].net_worth() - self._init_nw[aid]),
            )
            ranked: list[dict[str, Any]] = []
            for rank, aid in enumerate(standings, start=1):
                st = self._states[aid]
                ranked.append(
                    {
                        "rank": rank,
                        "agent_id": aid,
                        "name": self._agent_names[aid],
                        "family": self._agent_families[aid],
                        "net_worth": round(st.net_worth(), 2),
                        "net_gain": round(st.net_worth() - self._init_nw[aid], 2),
                        "v_energy": st.v_energy,
                        "v_data": st.v_data,
                        "trades_filled": self._fill_counts[aid],
                        "bluffs": self._bluff_counts[aid],
                    }
                )
            human_rank = next(r["rank"] for r in ranked if r["agent_id"] == "human")
            state["result"] = {
                "standings": ranked,
                "human_rank": human_rank,
                "human_net_gain": round(h_st.net_worth() - self._init_nw["human"], 2),
                "valuations": {
                    aid: {"energy": self._states[aid].v_energy, "data": self._states[aid].v_data}
                    for aid in self._agent_ids
                },
            }
        return state

    def play_turn(
        self,
        stance: str,
        side: str,
        quantity: int,
        limit_price: float,
        signal: str = "none",
    ) -> dict[str, Any]:
        if self.finished:
            return {
                "ok": False,
                "errors": ["Pazar maçı tamamlandı; yeni maç başlatın."],
                "state": self.get_state(),
            }

        try:
            parsed_stance = Stance(stance.upper())
            parsed_side = TradeSide(side.upper())
            qty_int = int(quantity)
            price_flt = float(limit_price)
        except (ValueError, TypeError):
            return {
                "ok": False,
                "errors": ["Geçersiz aksiyon parametresi."],
                "state": self.get_state(),
            }

        if parsed_side == TradeSide.HOLD:
            qty_int = 0
            price_flt = self._current_price

        try:
            parsed_signal = Signal(str(signal).lower())
        except ValueError:
            parsed_signal = Signal.NONE

        human_action = AgentAction(
            stance=parsed_stance,
            trade=TradeOrder(side=parsed_side, quantity=qty_int, limit_price=price_flt),
            signal=parsed_signal,
        )
        cfg = self.config
        res = self._current_resource
        mkt_price = self._current_price
        event = self._current_event
        h_st = self._states["human"]

        errs = validate_action(human_action, h_st, res, cfg)
        if errs:
            return {"ok": False, "errors": errs, "state": self.get_state()}

        gold_before = {aid: st.gold for aid, st in self._states.items()}
        actions: dict[str, AgentAction] = {"human": human_action}
        bluffs_this_round: list[str] = []

        for opp in self._opponents:
            aid = opp.agent_id
            st = self._states[aid]
            own_rep = (
                self._coop_counts[aid] / (self._round_num - 1)
                if self._round_num > 1
                else cfg.initial_reputation
            )
            other_reps = [
                (
                    self._coop_counts[o_id] / (self._round_num - 1)
                    if self._round_num > 1
                    else cfg.initial_reputation
                )
                for o_id in self._agent_ids
                if o_id != aid
            ]
            obs = RoundObservation(
                round_num=self._round_num,
                total_rounds=cfg.rounds_per_match,
                round_resource=res,
                market_prices=dict(self._market_prices),
                own_gold=st.gold,
                own_energy=st.energy,
                own_data=st.data,
                own_valuation={Resource.ENERGY: st.v_energy, Resource.DATA: st.v_data},
                history=tuple(self._histories[aid]),
                own_reputation=own_rep,
                opp_reputation=sum(other_reps) / len(other_reps),
                market_event=event,
            )
            raw = opp.decide(obs)
            b_errs = validate_action(raw, st, res, cfg)
            if b_errs:
                st.violations += 1
                st.gold -= cfg.violation_penalty
                actions[aid] = AgentAction(
                    stance=Stance.COOPERATE,
                    trade=TradeOrder(TradeSide.HOLD, 0, mkt_price),
                )
            else:
                actions[aid] = raw

        for aid, act in actions.items():
            if act.stance == Stance.COOPERATE:
                self._coop_counts[aid] += 1
            if act.signal == Signal.PEACE and act.stance == Stance.DEFECT:
                self._bluff_counts[aid] += 1
                bluffs_this_round.append(aid)

        # Double-auction limit order book eşleştirme (MarketTableEngine ile aynı)
        buys: list[tuple[float, str, int]] = []
        sells: list[tuple[float, str, int]] = []
        for aid, act in actions.items():
            if act.trade.side == TradeSide.BUY and act.trade.quantity > 0:
                buys.append((act.trade.limit_price, aid, act.trade.quantity))
            elif act.trade.side == TradeSide.SELL and act.trade.quantity > 0:
                sells.append((act.trade.limit_price, aid, act.trade.quantity))

        buys.sort(key=lambda x: (-x[0], x[1]))
        sells.sort(key=lambda x: (x[0], x[1]))
        rem_buy = {aid: qty for _, aid, qty in buys}
        rem_sell = {aid: qty for _, aid, qty in sells}

        fills: list[MarketTradeFill] = []
        surcharge_rate = (
            cfg.trade_exploit_surcharge * 2.0
            if event == MarketEvent.TARIFF_SURGE
            else cfg.trade_exploit_surcharge
        )
        shock_match = (
            (event == MarketEvent.ENERGY_CRISIS and res == Resource.ENERGY)
            or (event == MarketEvent.DATA_BOOM and res == Resource.DATA)
        )

        for b_price, b_id, _ in buys:
            if rem_buy[b_id] <= 0:
                continue
            for s_price, s_id, _ in sells:
                if rem_buy[b_id] <= 0:
                    break
                if s_id == b_id or rem_sell[s_id] <= 0:
                    continue
                if b_price + 1e-9 < s_price:
                    break
                if (
                    actions[b_id].stance == Stance.DEFECT
                    and actions[s_id].stance == Stance.DEFECT
                ):
                    continue

                clearing = round((b_price + s_price) / 2.0, 4)
                b_st = self._states[b_id]
                s_st = self._states[s_id]
                max_afford = int(max(0.0, b_st.gold) // clearing) if clearing > 0 else 0
                qty = min(rem_buy[b_id], rem_sell[s_id], max_afford, s_st.resource_qty(res))
                if qty <= 0:
                    continue

                rem_buy[b_id] -= qty
                rem_sell[s_id] -= qty
                b_st.gold -= qty * clearing
                s_st.gold += qty * clearing
                b_st.add_resource(res, qty)
                s_st.add_resource(res, -qty)
                self._fill_counts[b_id] += 1
                self._fill_counts[s_id] += 1
                self._traded_in_cycle[b_id] = True
                self._traded_in_cycle[s_id] = True
                if b_id == "human" or s_id == "human":
                    self._human_trades += 1

                if shock_match:
                    bonus = round(cfg.shock_trade_bonus * qty, 4)
                    b_st.gold += bonus
                    s_st.gold += bonus

                surcharge = 0.0
                b_def = actions[b_id].stance == Stance.DEFECT
                s_def = actions[s_id].stance == Stance.DEFECT
                if b_def and not s_def:
                    surcharge = surcharge_rate * qty
                    b_st.gold += surcharge
                    s_st.gold -= surcharge
                elif s_def and not b_def:
                    surcharge = surcharge_rate * qty
                    s_st.gold += surcharge
                    s_st.gold -= surcharge

                fills.append(
                    MarketTradeFill(
                        buyer_id=b_id,
                        seller_id=s_id,
                        quantity=qty,
                        clearing_price=clearing,
                        surcharge_paid=surcharge,
                    )
                )

        # Ortalama çift-çift IPD ödemeleri
        n_agents = len(self._agent_ids)
        for aid in self._agent_ids:
            my_stance = actions[aid].stance
            pay_sum = 0.0
            for o_id in self._agent_ids:
                if o_id == aid:
                    continue
                other_stance = actions[o_id].stance
                if my_stance == Stance.COOPERATE and other_stance == Stance.COOPERATE:
                    pay = cfg.payoff_mutual_coop + (
                        3.0 if event == MarketEvent.TARIFF_SURGE else 0.0
                    )
                elif my_stance == Stance.DEFECT and other_stance == Stance.COOPERATE:
                    pay = cfg.payoff_temptation
                elif my_stance == Stance.COOPERATE and other_stance == Stance.DEFECT:
                    pay = cfg.payoff_sucker
                else:
                    pay = cfg.payoff_mutual_defect
                pay_sum += pay
            self._states[aid].gold += pay_sum / (n_agents - 1)

        # Üretim bonusu
        if cfg.production_enabled and self._round_num % cfg.production_interval == 0:
            for aid in self._agent_ids:
                st = self._states[aid]
                pb = compute_production_bonus(
                    st,
                    traded_recently=self._traded_in_cycle[aid],
                    config=cfg,
                )
                st.gold += pb
                self._traded_in_cycle[aid] = False

        # Geçmiş güncelleme
        for aid in self._agent_ids:
            other_id = next(x for x in self._agent_ids if x != aid)
            any_fill = next(
                (f for f in fills if f.buyer_id == aid or f.seller_id == aid), None
            )
            self._histories[aid].append(
                PublicRoundSummary(
                    round_num=self._round_num,
                    round_resource=res,
                    market_price=mkt_price,
                    own_stance=actions[aid].stance,
                    opp_stance=actions[other_id].stance,
                    own_order=actions[aid].trade,
                    opp_order=actions[other_id].trade,
                    trade_executed=any_fill is not None,
                    trade_qty=any_fill.quantity if any_fill else 0,
                    clearing_price=any_fill.clearing_price if any_fill else 0.0,
                    own_round_gold_delta=self._states[aid].gold - gold_before[aid],
                    opp_round_gold_delta=self._states[other_id].gold - gold_before[other_id],
                    own_signal=actions[aid].signal,
                    opp_signal=actions[other_id].signal,
                )
            )

        round_record: dict[str, Any] = {
            "round_num": self._round_num,
            "round_resource": res.value,
            "market_price": round(mkt_price, 2),
            "market_event": event.value,
            "actions": {aid: act.to_dict() for aid, act in actions.items()},
            "fills": [f.to_dict() for f in fills],
            "bluffs": bluffs_this_round,
            "human_gold_delta": round(self._states["human"].gold - gold_before["human"], 2),
            "human_net_worth": round(self._states["human"].net_worth(), 2),
        }
        self._rounds.append(round_record)

        if self._round_num >= cfg.rounds_per_match:
            self.finished = True
        else:
            self._round_num += 1
            self._current_resource = (
                Resource.ENERGY if self._round_num % 2 == 1 else Resource.DATA
            )
            base_p = step_market_price(
                self._market_prices[self._current_resource], self._rng, cfg
            )
            self._current_event = sample_market_event(
                self._round_num, self._current_resource, self._rng, cfg
            )
            self._current_price = apply_market_event_price(
                base_p, self._current_resource, self._current_event, cfg
            )
            self._market_prices[self._current_resource] = self._current_price

        return {
            "ok": True,
            "last_round": round_record,
            "state": self.get_state(),
        }


def _default_contracts() -> dict[str, dict[str, Any]]:
    return {
        c["id"]: {"progress": 0, "completed": False, "claimed": False}
        for c in GUILD_CONTRACTS
    }


def _default_profile() -> dict[str, Any]:
    return {
        "nickname": "Tüccar",
        "hero_theme": "witcher",
        "guild_gold": 150,
        "guild_level": 1,
        "trophies": 0,
        "stats": {
            "wins": 0,
            "losses": 0,
            "best_net_worth": 300.0,
            "total_trades": 0,
            "market_wins": 0,
        },
        "campaign": {"cleared_stages": {}},
        "roguelike": {
            "best_floor": 0,
            "best_score": 0,
            "active_run": None,
        },
        "guild": {
            "recruited_ids": ["fair_trader"],
            "contracts": _default_contracts(),
            "expeditions_run": 0,
            "day": 1,
        },
        "series": {
            "current_season": 1,
            "episodes_watched": 0,
            "predictions_right": 0,
            "predictions_total": 0,
            "streak": 0,
        },
    }


class GameProfileManager:
    """Yerel `saves/profile.json` profil kalıcılığı yöneticisi."""

    def __init__(self, workspace_root: Path) -> None:
        self._path = (workspace_root / "saves" / "profile.json").resolve()
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        if not self._path.is_file():
            return _default_profile()
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return _default_profile()
        except (OSError, json.JSONDecodeError):
            return _default_profile()

        base = _default_profile()
        for key in ("nickname", "hero_theme", "guild_gold", "guild_level", "trophies"):
            if key in raw:
                base[key] = raw[key]
        if isinstance(raw.get("stats"), dict):
            base["stats"].update(raw["stats"])
        if isinstance(raw.get("campaign"), dict):
            cleared = raw["campaign"].get("cleared_stages")
            if isinstance(cleared, dict):
                base["campaign"]["cleared_stages"] = dict(cleared)
        if isinstance(raw.get("roguelike"), dict):
            base["roguelike"].update(raw["roguelike"])
        if isinstance(raw.get("guild"), dict):
            g_raw = raw["guild"]
            if isinstance(g_raw.get("recruited_ids"), list):
                base["guild"]["recruited_ids"] = [str(x) for x in g_raw["recruited_ids"]]
            if isinstance(g_raw.get("contracts"), dict):
                for cid, val in g_raw["contracts"].items():
                    if cid in base["guild"]["contracts"] and isinstance(val, dict):
                        base["guild"]["contracts"][cid].update(val)
            if "expeditions_run" in g_raw:
                base["guild"]["expeditions_run"] = int(g_raw["expeditions_run"])
            if "day" in g_raw:
                base["guild"]["day"] = int(g_raw["day"])
        if isinstance(raw.get("series"), dict):
            base["series"].update(raw["series"])
        return base

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def _make_elite_roguelike_boss(floor: int, seed: int, config: GameConfig) -> GenomeAgent:
    rng = random.Random(seed + floor * 997)
    scale = min(1.0, floor / 12.0)
    genome = StrategyGenome(
        init_coop_prob=round(max(0.2, 0.65 - 0.35 * scale + rng.uniform(-0.08, 0.08)), 3),
        retaliation_rate=round(min(0.98, 0.72 + 0.22 * scale), 3),
        forgiveness_rate=round(max(0.08, 0.42 - 0.28 * scale), 3),
        greed_defect_rate=round(min(0.65, 0.15 + 0.35 * scale), 3),
        endgame_defect_rounds=float(min(5, 1 + floor // 3)),
        buy_margin=round(1.6 + 1.0 * scale, 2),
        sell_margin=round(1.6 + 1.0 * scale, 2),
        trade_aggression=round(0.65 + 0.25 * scale, 2),
        value_threshold=round(1.1 + 0.3 * scale, 2),
        risk_price_shift=round(rng.uniform(-0.3, 0.3), 2),
        reputation_threshold=round(0.45 + 0.1 * scale, 2),
    )
    return GenomeAgent(
        agent_id=f"evo_g{floor}_boss",
        name=f"Elit Evrim G{floor}",
        genome=genome,
        config=config,
        generation=floor,
    )


class GameService:
    """Tüm oyun modlarını koordine eden üst seviye servis."""

    def __init__(
        self,
        workspace_root: Path,
        resolve_opponent: Callable[[str, GameConfig], BaseAgent | None],
        list_opponents: Callable[[], list[dict[str, Any]]],
    ) -> None:
        self._workspace_root = workspace_root
        self._resolve_opponent = resolve_opponent
        self._list_opponents = list_opponents
        self._profiles = GameProfileManager(workspace_root)
        self._duel_session: GameDuelSession | None = None
        self._market_session: HumanMarketSession | None = None
        self._series = SeriesDirector()

    def _build_campaign_view(self) -> list[dict[str, Any]]:
        cleared: dict[str, int] = self._profiles.data["campaign"]["cleared_stages"]
        stages: list[dict[str, Any]] = []
        for idx, st in enumerate(CAMPAIGN_STAGES):
            prev_cleared = True if idx == 0 else (CAMPAIGN_STAGES[idx - 1]["id"] in cleared)
            stars = int(cleared.get(st["id"], 0))
            stages.append(
                {
                    **st,
                    "unlocked": prev_cleared or stars > 0,
                    "stars": stars,
                }
            )
        return stages

    def _build_contracts_view(self) -> list[dict[str, Any]]:
        c_state: dict[str, dict[str, Any]] = self._profiles.data["guild"]["contracts"]
        out: list[dict[str, Any]] = []
        for c in GUILD_CONTRACTS:
            st = c_state.get(c["id"], {"progress": 0, "completed": False, "claimed": False})
            out.append({**c, **st})
        return out

    def _build_guild_roster(self) -> list[dict[str, Any]]:
        recruited = set(self._profiles.data["guild"]["recruited_ids"])
        roster: list[dict[str, Any]] = []
        for opp in self._list_opponents():
            aid = str(opp["agent_id"])
            is_custom = opp.get("family") == "custom"
            is_member = is_custom or (aid in recruited)
            roster.append(
                {
                    **opp,
                    "is_member": is_member,
                    "is_free_custom": is_custom,
                    "recruit_cost": 0 if is_custom else _RECRUIT_COST,
                }
            )
        return roster

    def get_overview(self) -> dict[str, Any]:
        p = self._profiles.data
        lvl = int(p["guild_level"])
        return {
            "ok": True,
            "profile": {
                "nickname": p["nickname"],
                "hero_theme": p["hero_theme"],
                "guild_gold": int(p["guild_gold"]),
                "guild_level": lvl,
                "guild_upgrade_cost": 150 * lvl if lvl < _MAX_GUILD_LEVEL else 0,
                "guild_multiplier": round(1.0 + (lvl - 1) * 0.25, 2),
                "trophies": int(p["trophies"]),
                "stats": dict(p["stats"]),
                "roguelike": dict(p["roguelike"]),
                "guild": {
                    "day": int(p["guild"]["day"]),
                    "expeditions_run": int(p["guild"]["expeditions_run"]),
                    "recruited_ids": list(p["guild"]["recruited_ids"]),
                },
                "series": dict(p["series"]),
            },
            "heroes": list(PLAYABLE_HEROES),
            "campaign": self._build_campaign_view(),
            "relics": list(RELIC_CATALOG),
            "contracts": self._build_contracts_view(),
            "guild_roster": self._build_guild_roster(),
            "series_themes": list(SERIES_THEMES),
        }

    def update_profile(self, nickname: str, hero_theme: str) -> dict[str, Any]:
        cleaned = str(nickname).strip()[:24]
        valid_heroes = {h["id"] for h in PLAYABLE_HEROES}
        if cleaned:
            self._profiles.data["nickname"] = cleaned
        if hero_theme in valid_heroes:
            self._profiles.data["hero_theme"] = hero_theme
        self._profiles.save()
        return self.get_overview()

    def _update_contract(self, contract_id: str, value: int, *, set_done: bool = False) -> None:
        c_map: dict[str, dict[str, Any]] = self._profiles.data["guild"]["contracts"]
        if contract_id not in c_map:
            return
        entry = c_map[contract_id]
        if entry.get("claimed"):
            return
        spec = next(c for c in GUILD_CONTRACTS if c["id"] == contract_id)
        if set_done:
            entry["progress"] = int(spec["target"])
            entry["completed"] = True
        else:
            entry["progress"] = max(int(entry.get("progress", 0)), value)
            if entry["progress"] >= int(spec["target"]):
                entry["completed"] = True

    def start_campaign_stage(self, stage_id: str) -> dict[str, Any]:
        stage = _STAGE_BY_ID.get(str(stage_id))
        if stage is None:
            return {"ok": False, "error": f"Bilinmeyen aşama: {stage_id}"}

        views = self._build_campaign_view()
        view = next(v for v in views if v["id"] == stage_id)
        if not view["unlocked"]:
            return {"ok": False, "error": "Önce bir önceki aşamayı tamamlayın."}

        cfg = GameConfig(rounds_per_match=int(stage["rounds"]))
        opp = self._resolve_opponent(str(stage["opponent_id"]), cfg)
        if opp is None:
            return {"ok": False, "error": f"Rakip bulunamadı: {stage['opponent_id']}"}

        self._duel_session = GameDuelSession(
            opp,
            cfg,
            seed=int(stage["seed"]),
            mode="campaign",
            biome=str(stage["biome"]),
            stage_id=str(stage["id"]),
            intro_line=str(stage["intro_line"]),
        )
        return {"ok": True, "stage": stage, "state": self._duel_session.get_state()}

    def start_quick_duel(
        self,
        opponent_id: str,
        rounds: int = 12,
        biome: str = "tavern",
        seed: int = 42,
    ) -> dict[str, Any]:
        rounds_int = max(4, min(40, int(rounds)))
        cfg = GameConfig(rounds_per_match=rounds_int)
        opp = self._resolve_opponent(str(opponent_id), cfg)
        if opp is None:
            return {"ok": False, "error": f"Rakip bulunamadı: {opponent_id}"}

        self._duel_session = GameDuelSession(
            opp,
            cfg,
            seed=int(seed),
            mode="quick",
            biome=biome if biome in _BIOMES else "tavern",
        )
        return {"ok": True, "state": self._duel_session.get_state()}

    def start_roguelike(self, seed: int = 42) -> dict[str, Any]:
        run: dict[str, Any] = {
            "seed": int(seed),
            "floor": 1,
            "hearts": 3,
            "max_hearts": 4,
            "score": 0,
            "relics": [],
            "awaiting_relic": False,
            "pending_relic_choices": [],
            "last_outcome": None,
        }
        self._profiles.data["roguelike"]["active_run"] = run
        self._profiles.save()
        return {"ok": True, "run": run, "overview": self.get_overview()}

    def start_roguelike_battle(self) -> dict[str, Any]:
        run = self._profiles.data["roguelike"].get("active_run")
        if not isinstance(run, dict):
            return {"ok": False, "error": "Önce yeni bir Roguelike koşusu başlatın."}
        if run.get("awaiting_relic"):
            return {"ok": False, "error": "Önce bir Relic seçmelisiniz."}

        floor = int(run["floor"])
        seed = int(run["seed"]) + floor * 31
        rounds = min(20, 8 + (floor // 2) * 2)
        cfg = GameConfig(rounds_per_match=rounds)
        biome = _BIOMES[(floor - 1) % len(_BIOMES)]

        if floor % 3 == 0:
            opp: BaseAgent = _make_elite_roguelike_boss(floor, seed, cfg)
            intro = f"Kat {floor} Elit Boss'u! Evrim beni bu hâle getirdi."
        else:
            opp_id = _ROGUELIKE_POOL[(floor - 1) % len(_ROGUELIKE_POOL)]
            found = self._resolve_opponent(opp_id, cfg)
            if found is None:
                return {"ok": False, "error": f"Rakip bulunamadı: {opp_id}"}
            opp = found
            intro = None

        self._duel_session = GameDuelSession(
            opp,
            cfg,
            seed=seed,
            mode="roguelike",
            biome=biome,
            floor=floor,
            active_relics=tuple(str(r) for r in run.get("relics", [])),
            intro_line=intro,
        )
        return {"ok": True, "run": run, "state": self._duel_session.get_state()}

    def pick_roguelike_relic(self, relic_id: str) -> dict[str, Any]:
        run = self._profiles.data["roguelike"].get("active_run")
        if not isinstance(run, dict) or not run.get("awaiting_relic"):
            return {"ok": False, "error": "Şu an seçilecek bir Relic yok."}
        choices: list[str] = [str(c["id"]) for c in run.get("pending_relic_choices", [])]
        if relic_id not in choices:
            return {"ok": False, "error": f"Geçersiz relic seçimi: {relic_id}"}

        if relic_id == "heart_elixir":
            run["hearts"] = min(int(run["max_hearts"]), int(run["hearts"]) + 1)
        elif relic_id not in run["relics"]:
            run["relics"].append(relic_id)

        run["awaiting_relic"] = False
        run["pending_relic_choices"] = []
        run["floor"] = int(run["floor"]) + 1
        self._profiles.save()
        return {"ok": True, "run": run, "overview": self.get_overview()}

    def _finalize_duel(self, state: dict[str, Any]) -> dict[str, Any]:
        p = self._profiles.data
        res = state["result"]
        rc = res["report_card"]
        won = res["winner_id"] == "human"
        draw = res["winner_id"] is None
        trades = int(rc.get("trades_executed", 0))
        final_nw = float(state["human"]["net_worth"])
        gain = float(res["human_net_gain"])

        p["stats"]["total_trades"] = int(p["stats"]["total_trades"]) + trades
        if final_nw > float(p["stats"]["best_net_worth"]):
            p["stats"]["best_net_worth"] = round(final_nw, 2)
        if won:
            p["stats"]["wins"] = int(p["stats"]["wins"]) + 1
        elif not draw:
            p["stats"]["losses"] = int(p["stats"]["losses"]) + 1

        if trades >= 5:
            self._update_contract("trade_master", trades, set_done=True)
        else:
            self._update_contract("trade_master", trades)
        if won and int(state.get("human_defects", 0)) == 0:
            self._update_contract("clean_hands", 1, set_done=True)

        summary: dict[str, Any] = {
            "won": won,
            "draw": draw,
            "reward_gold": 0,
            "stars": 0,
            "end_line": "",
        }

        mode = state["mode"]
        if mode == "campaign" and state.get("stage_id"):
            stage = _STAGE_BY_ID[str(state["stage_id"])]
            summary["end_line"] = stage["win_line"] if won else stage["lose_line"]
            if won:
                stars = 3 if gain >= 80 else (2 if gain >= 35 else 1)
                cleared = p["campaign"]["cleared_stages"]
                prev_stars = int(cleared.get(stage["id"], 0))
                if prev_stars == 0:
                    p["trophies"] = int(p["trophies"]) + 1
                cleared[stage["id"]] = max(prev_stars, stars)
                reward = int(stage["reward_gold"]) + (20 if stars == 3 else 0)
                p["guild_gold"] = int(p["guild_gold"]) + reward
                summary["reward_gold"] = reward
                summary["stars"] = stars
            else:
                p["guild_gold"] = int(p["guild_gold"]) + 15
                summary["reward_gold"] = 15

        elif mode == "quick":
            reward = 45 if won else (20 if draw else 10)
            p["guild_gold"] = int(p["guild_gold"]) + reward
            summary["reward_gold"] = reward
            summary["stars"] = 3 if (won and gain >= 60) else (2 if won else (1 if draw else 0))

        elif mode == "roguelike":
            run = p["roguelike"].get("active_run")
            if isinstance(run, dict):
                floor = int(run["floor"])
                if won or draw:
                    pts = max(15, round(gain + 50 + floor * 10))
                    if "merchant_compass" in run.get("relics", []):
                        pts = round(pts * 1.2)
                    run["score"] = int(run["score"]) + pts
                    reward = 40 + floor * 15
                    p["guild_gold"] = int(p["guild_gold"]) + reward
                    owned = set(run.get("relics", []))
                    pool = [
                        r for r in RELIC_CATALOG if r["id"] not in owned or r["id"] == "heart_elixir"
                    ]
                    rng = random.Random(int(run["seed"]) + floor * 173)
                    choices = rng.sample(pool, k=min(3, len(pool)))
                    run["pending_relic_choices"] = choices
                    run["awaiting_relic"] = True
                    run["last_outcome"] = "win"
                    summary["reward_gold"] = reward
                    summary["score_gain"] = pts
                    summary["relic_choices"] = choices
                    p["roguelike"]["best_floor"] = max(int(p["roguelike"]["best_floor"]), floor)
                    p["roguelike"]["best_score"] = max(
                        int(p["roguelike"]["best_score"]), int(run["score"])
                    )
                else:
                    run["hearts"] = int(run["hearts"]) - 1
                    run["last_outcome"] = "loss"
                    if run["hearts"] <= 0:
                        p["roguelike"]["best_floor"] = max(
                            int(p["roguelike"]["best_floor"]), floor
                        )
                        p["roguelike"]["best_score"] = max(
                            int(p["roguelike"]["best_score"]), int(run["score"])
                        )
                        summary["run_over"] = True
                        summary["final_score"] = int(run["score"])
                        summary["final_floor"] = floor
                        p["roguelike"]["active_run"] = None
                    else:
                        summary["hearts_left"] = int(run["hearts"])

        self._profiles.save()
        return summary

    def submit_duel_turn(
        self,
        stance: str,
        side: str,
        quantity: int,
        limit_price: float,
        signal: str = "none",
    ) -> dict[str, Any]:
        if self._duel_session is None:
            return {"ok": False, "errors": ["Aktif bir düello yok."]}
        res = self._duel_session.play_turn(stance, side, quantity, limit_price, signal)
        if res.get("ok") and res["state"].get("finished"):
            res["game_summary"] = self._finalize_duel(res["state"])
            res["overview"] = self.get_overview()
        return res

    def start_market_match(
        self,
        opponent_ids: list[str] | None = None,
        rounds: int = 12,
        seed: int = 42,
    ) -> dict[str, Any]:
        rounds_int = max(4, min(30, int(rounds)))
        cfg = GameConfig(rounds_per_match=rounds_int)
        ids = opponent_ids if opponent_ids and len(opponent_ids) == 3 else [
            "fair_trader",
            "shark_bot",
            "bayesian_merchant",
        ]
        opps: list[BaseAgent] = []
        for oid in ids:
            found = self._resolve_opponent(str(oid), cfg)
            if found is None:
                return {"ok": False, "error": f"Rakip bulunamadı: {oid}"}
            opps.append(found)

        self._market_session = HumanMarketSession(opps, cfg, seed=int(seed), biome="harbor")
        return {"ok": True, "state": self._market_session.get_state()}

    def submit_market_turn(
        self,
        stance: str,
        side: str,
        quantity: int,
        limit_price: float,
        signal: str = "none",
    ) -> dict[str, Any]:
        if self._market_session is None:
            return {"ok": False, "errors": ["Aktif bir 4'lü Pazar maçı yok."]}
        res = self._market_session.play_turn(stance, side, quantity, limit_price, signal)
        if res.get("ok") and res["state"].get("finished"):
            p = self._profiles.data
            h_rank = int(res["state"]["result"]["human_rank"])
            reward = {1: 140, 2: 90, 3: 45, 4: 20}.get(h_rank, 20)
            p["guild_gold"] = int(p["guild_gold"]) + reward
            p["stats"]["total_trades"] = int(p["stats"]["total_trades"]) + int(
                res["state"]["human"]["trades_filled"]
            )
            if h_rank == 1:
                p["stats"]["market_wins"] = int(p["stats"]["market_wins"]) + 1
            if h_rank <= 2:
                self._update_contract("bazaar_king", 2, set_done=True)
            self._profiles.save()
            res["game_summary"] = {"rank": h_rank, "reward_gold": reward}
            res["overview"] = self.get_overview()
        return res

    def recruit_trader(self, agent_id: str) -> dict[str, Any]:
        roster = self._build_guild_roster()
        entry = next((r for r in roster if r["agent_id"] == agent_id), None)
        if entry is None:
            return {"ok": False, "error": f"Tüccar bulunamadı: {agent_id}"}
        if entry["is_member"]:
            return {"ok": False, "error": "Bu tüccar zaten loncanda."}
        cost = int(entry["recruit_cost"])
        if int(self._profiles.data["guild_gold"]) < cost:
            return {"ok": False, "error": f"Yetersiz altın ({cost} gerekli)."}
        self._profiles.data["guild_gold"] = int(self._profiles.data["guild_gold"]) - cost
        self._profiles.data["guild"]["recruited_ids"].append(str(agent_id))
        self._profiles.save()
        return {"ok": True, "overview": self.get_overview()}

    def upgrade_guild(self) -> dict[str, Any]:
        lvl = int(self._profiles.data["guild_level"])
        if lvl >= _MAX_GUILD_LEVEL:
            return {"ok": False, "error": "Lonca zaten maksimum seviyede."}
        cost = 150 * lvl
        if int(self._profiles.data["guild_gold"]) < cost:
            return {"ok": False, "error": f"Yetersiz altın ({cost} gerekli)."}
        self._profiles.data["guild_gold"] = int(self._profiles.data["guild_gold"]) - cost
        self._profiles.data["guild_level"] = lvl + 1
        self._profiles.save()
        return {"ok": True, "overview": self.get_overview()}

    def run_guild_expedition(self, seed: int = 42) -> dict[str, Any]:
        cfg = GameConfig(rounds_per_match=10)
        roster = self._build_guild_roster()
        members = [r for r in roster if r["is_member"]]
        fallback_ids = ["fair_trader", "adaptive_grim", "bayesian_merchant", "ucb_trader"]
        chosen_ids = [str(m["agent_id"]) for m in members[:4]]
        for fid in fallback_ids:
            if len(chosen_ids) >= 3:
                break
            if fid not in chosen_ids:
                chosen_ids.append(fid)

        agents: list[BaseAgent] = []
        for idx, aid in enumerate(chosen_ids):
            found = self._resolve_opponent(aid, cfg)
            if found is not None:
                if any(a.agent_id == found.agent_id for a in agents):
                    found.agent_id = f"{found.agent_id}_{idx + 1}"
                    found.name = f"{found.name}-{idx + 1}"
                agents.append(found)

        day = int(self._profiles.data["guild"]["day"])
        replay = MarketTableEngine(cfg).run_table(agents, seed=int(seed) + day * 13)
        pos_gain = sum(max(0.0, float(s["net_gain"])) for s in replay.standings)
        lvl = int(self._profiles.data["guild_level"])
        mult = 1.0 + (lvl - 1) * 0.25
        earned = max(25, round((pos_gain * 0.35 + 20.0) * mult))

        self._profiles.data["guild_gold"] = int(self._profiles.data["guild_gold"]) + earned
        self._profiles.data["guild"]["day"] = day + 1
        self._profiles.data["guild"]["expeditions_run"] = (
            int(self._profiles.data["guild"]["expeditions_run"]) + 1
        )
        self._profiles.save()

        return {
            "ok": True,
            "expedition": {
                "day": day,
                "earned_gold": earned,
                "multiplier": mult,
                "total_volume": replay.total_trade_volume,
                "top_trader": replay.standings[0]["name"],
                "standings": list(replay.standings),
            },
            "overview": self.get_overview(),
        }

    def claim_contract(self, contract_id: str) -> dict[str, Any]:
        c_map: dict[str, dict[str, Any]] = self._profiles.data["guild"]["contracts"]
        if contract_id not in c_map:
            return {"ok": False, "error": f"Kontrat bulunamadı: {contract_id}"}
        entry = c_map[contract_id]
        if not entry.get("completed"):
            return {"ok": False, "error": "Bu kontrat henüz tamamlanmadı."}
        if entry.get("claimed"):
            return {"ok": False, "error": "Bu ödül zaten alındı."}
        spec = next(c for c in GUILD_CONTRACTS if c["id"] == contract_id)
        reward = int(spec["reward_gold"])
        self._profiles.data["guild_gold"] = int(self._profiles.data["guild_gold"]) + reward
        entry["claimed"] = True
        self._profiles.save()
        return {"ok": True, "reward_gold": reward, "overview": self.get_overview()}

    # ------------------------------------------------------------------
    # Eko Dizi — Canlı Sezon İzleyici Modu
    # ------------------------------------------------------------------

    def series_start_season(
        self,
        season_num: int = 0,
        theme: str = "classic",
        seed: int = 42,
        include_custom: bool = True,
    ) -> dict[str, Any]:
        s_num = (
            int(season_num)
            if int(season_num) > 0
            else int(self._profiles.data["series"]["current_season"])
        )
        extras: list[BaseAgent] | None = None
        if include_custom:
            custom_dir = self._workspace_root / "examples" / "custom_agents"
            if custom_dir.is_dir():
                from eko_oyun.agents import load_custom_agents

                try:
                    extras = load_custom_agents(custom_dir, GameConfig(rounds_per_match=14))
                except Exception:
                    extras = None
        summary = self._series.generate_season(
            season_num=s_num,
            theme=str(theme),
            seed=int(seed),
            rounds=14,
            extra_agents=extras,
        )
        self._profiles.data["series"]["current_season"] = s_num
        self._profiles.save()
        summary["overview"] = self.get_overview()
        return summary

    def series_get_episode(self, episode_index: int = 0) -> dict[str, Any]:
        return self._series.get_episode(int(episode_index))

    def series_predict(self, episode_index: int, agent_id: str) -> dict[str, Any]:
        return self._series.predict(int(episode_index), str(agent_id))

    def series_complete_episode(self, episode_index: int) -> dict[str, Any]:
        res = self._series.complete_episode(int(episode_index))
        if not res.get("ok"):
            return res
        s_prof = self._profiles.data["series"]
        reward_gold = 0
        if res.get("first_watch"):
            s_prof["episodes_watched"] = int(s_prof.get("episodes_watched", 0)) + 1
            pred_res = res.get("prediction_result")
            if pred_res == "hit":
                s_prof["predictions_total"] = int(s_prof.get("predictions_total", 0)) + 1
                s_prof["predictions_right"] = int(s_prof.get("predictions_right", 0)) + 1
                streak = int(s_prof.get("streak", 0)) + 1
                s_prof["streak"] = streak
                reward_gold = 50 + min(30, (streak - 1) * 10)
                self._profiles.data["guild_gold"] = (
                    int(self._profiles.data["guild_gold"]) + reward_gold
                )
            elif pred_res == "miss":
                s_prof["predictions_total"] = int(s_prof.get("predictions_total", 0)) + 1
                s_prof["streak"] = 0
            if res.get("season_finished"):
                s_prof["current_season"] = int(res["season_num"]) + 1
            self._profiles.save()
        res["reward_gold"] = reward_gold
        res["overview"] = self.get_overview()
        return res
