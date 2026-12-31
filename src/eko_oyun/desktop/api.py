"""Eko Oyun — pywebview JS-API köprüsü ve İnsan vs Bot oturum yöneticisi."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path
from typing import Any, Literal, cast

from eko_oyun.agents import (
    GENE_BOUNDS,
    BaseAgent,
    GenomeAgent,
    StrategyGenome,
    create_advanced_agents,
    create_baseline_anchors,
    load_custom_agents,
)
from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.desktop.game_service import GameService
from eko_oyun.desktop.studio import (
    AVATAR_THEMES,
    STUDIO_PRESETS,
    delete_custom_bot,
    list_custom_bots,
    save_custom_genome_bot,
)
from eko_oyun.engine import (
    _derive_seed,
    apply_market_event_price,
    resolve_round_step,
    sample_market_event,
    step_market_price,
)
from eko_oyun.market_table import MarketTableEngine
from eko_oyun.models import (
    AgentAction,
    MatchReplay,
    PlayerState,
    PublicRoundSummary,
    Resource,
    RoundObservation,
    RoundRecord,
    Signal,
    Stance,
    TradeOrder,
    TradeSide,
)
from eko_oyun.report_html import generate_html_report
from eko_oyun.sweep import run_multi_seed_sweep, run_what_if_ablation
from eko_oyun.tournament import ArenaRunner, ArenaRunResult
from eko_oyun.validator import validate_action

_SAFE_FOLDER_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class HumanMatchSession:
    """Kullanıcı ('Sen') ile seçilen bot arasındaki tur-tur etkileşimli maç."""

    def __init__(
        self,
        opponent: BaseAgent,
        config: GameConfig,
        *,
        seed: int = 42,
    ) -> None:
        self.opponent = opponent
        self.config = config
        self.seed = seed
        self._rng = random.Random(seed)

        self.opponent.reset(_derive_seed(seed, 2))

        v_e_h = self._rng.choice(config.valuation_choices)
        v_d_h = config.valuation_sum - v_e_h
        v_e_b = self._rng.choice(config.valuation_choices)
        v_d_b = config.valuation_sum - v_e_b

        self._human = PlayerState(
            agent_id="human",
            gold=config.initial_gold,
            energy=config.initial_energy,
            data=config.initial_data,
            v_energy=v_e_h,
            v_data=v_d_h,
        )
        self._bot = PlayerState(
            agent_id=opponent.agent_id,
            gold=config.initial_gold,
            energy=config.initial_energy,
            data=config.initial_data,
            v_energy=v_e_b,
            v_data=v_d_b,
        )
        self._init_nw_human = self._human.net_worth()
        self._init_nw_bot = self._bot.net_worth()

        self._market_prices: dict[Resource, float] = {
            Resource.ENERGY: config.base_market_price,
            Resource.DATA: config.base_market_price,
        }
        self._round_num = 1
        self._current_resource = Resource.ENERGY
        base_p = step_market_price(
            self._market_prices[self._current_resource], self._rng, self.config
        )
        self._current_event = sample_market_event(
            self._round_num, self._current_resource, self._rng, self.config
        )
        self._current_price = apply_market_event_price(
            base_p, self._current_resource, self._current_event, self.config
        )
        self._market_prices[self._current_resource] = self._current_price
        self._traded_in_cycle = False

        self._history_human: list[PublicRoundSummary] = []
        self._history_bot: list[PublicRoundSummary] = []
        self._records: list[RoundRecord] = []
        self._bot_coop_rounds = 0
        self.finished = False

    def _current_opp_reputation(self) -> float:
        if not self._records:
            return self.config.initial_reputation
        return self._bot_coop_rounds / len(self._records)

    def get_state(self) -> dict[str, Any]:
        """İnsan oyuncuya yalnızca kendi eksik-bilgili durumunu döner.

        Rakibin gizli değerlemeleri ve nihai net kazanç karşılaştırması yalnızca
        maç tamamlandığında (`finished == True`) açılır.
        """
        state: dict[str, Any] = {
            "seed": self.seed,
            "round_num": min(self._round_num, self.config.rounds_per_match),
            "total_rounds": self.config.rounds_per_match,
            "finished": self.finished,
            "round_resource": self._current_resource.value,
            "market_event": self._current_event.value,
            "market_price": round(self._current_price, 2),
            "market_prices": {
                Resource.ENERGY.value: round(self._market_prices[Resource.ENERGY], 2),
                Resource.DATA.value: round(self._market_prices[Resource.DATA], 2),
            },
            "human": {
                "gold": round(self._human.gold, 2),
                "energy": self._human.energy,
                "data": self._human.data,
                "v_energy": self._human.v_energy,
                "v_data": self._human.v_data,
                "net_worth": round(self._human.net_worth(), 2),
                "net_gain": round(self._human.net_worth() - self._init_nw_human, 2),
            },
            "opponent": {
                "agent_id": self.opponent.agent_id,
                "name": self.opponent.name,
                "family": self.opponent.family,
                "generation": self.opponent.generation,
                "reputation": round(self._current_opp_reputation(), 4),
            },
            "limits": {
                "min_price": self.config.min_price,
                "max_price": self.config.max_price,
                "max_trade_qty": self.config.max_trade_qty,
            },
            "records": [r.to_dict() for r in self._records],
        }

        if self.finished:
            gain_h = self._human.net_worth() - self._init_nw_human
            gain_b = self._bot.net_worth() - self._init_nw_bot
            if gain_h > gain_b + self.config.tie_epsilon:
                winner = "human"
            elif gain_b > gain_h + self.config.tie_epsilon:
                winner = self.opponent.agent_id
            else:
                winner = None
            best_rec = max(self._records, key=lambda r: r.gold_delta_a) if self._records else None
            worst_rec = min(self._records, key=lambda r: r.gold_delta_a) if self._records else None
            state["result"] = {
                "winner_id": winner,
                "human_net_gain": round(gain_h, 2),
                "bot_net_gain": round(gain_b, 2),
                "bot_final_net_worth": round(self._bot.net_worth(), 2),
                "opp_valuations": {
                    "energy": self._bot.v_energy,
                    "data": self._bot.v_data,
                },
                "report_card": {
                    "best_round": (
                        {"round_num": best_rec.round_num, "gold_delta": round(best_rec.gold_delta_a, 2)}
                        if best_rec is not None
                        else None
                    ),
                    "worst_round": (
                        {"round_num": worst_rec.round_num, "gold_delta": round(worst_rec.gold_delta_a, 2)}
                        if worst_rec is not None
                        else None
                    ),
                    "trades_executed": sum(1 for r in self._records if r.trade_executed),
                    "production_bonus_total": round(
                        sum(r.production_bonus_a for r in self._records), 2
                    ),
                    "bluffs_by_opp": sum(1 for r in self._records if r.bluff_b),
                    "bluffs_by_human": sum(1 for r in self._records if r.bluff_a),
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
        """Kullanıcı aksiyonunu doğrular; geçerliyse bot hamlesiyle turu çözer."""
        if self.finished:
            return {
                "ok": False,
                "errors": ["Maç tamamlandı; yeni maç başlatın."],
                "state": self.get_state(),
            }

        try:
            parsed_stance = Stance(stance.upper())
        except ValueError:
            return {
                "ok": False,
                "errors": [f"Geçersiz tutum: {stance}"],
                "state": self.get_state(),
            }

        try:
            parsed_side = TradeSide(side.upper())
        except ValueError:
            return {
                "ok": False,
                "errors": [f"Geçersiz emir yönü: {side}"],
                "state": self.get_state(),
            }

        try:
            qty_int = int(quantity)
            price_flt = float(limit_price)
        except (TypeError, ValueError):
            return {
                "ok": False,
                "errors": ["Miktar tam sayı, limit fiyat sayısal olmalıdır."],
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
        errors = validate_action(
            human_action, self._human, self._current_resource, self.config
        )
        if errors:
            return {
                "ok": False,
                "errors": errors,
                "state": self.get_state(),
            }

        obs_bot = RoundObservation(
            round_num=self._round_num,
            total_rounds=self.config.rounds_per_match,
            round_resource=self._current_resource,
            market_prices=dict(self._market_prices),
            own_gold=self._bot.gold,
            own_energy=self._bot.energy,
            own_data=self._bot.data,
            own_valuation={
                Resource.ENERGY: self._bot.v_energy,
                Resource.DATA: self._bot.v_data,
            },
            history=tuple(self._history_bot),
            own_reputation=self.config.initial_reputation,
            opp_reputation=self.config.initial_reputation,
            market_event=self._current_event,
        )
        raw_bot_action = self.opponent.decide(obs_bot)
        bot_errors = validate_action(
            raw_bot_action, self._bot, self._current_resource, self.config
        )
        if bot_errors:
            bot_action = AgentAction(
                stance=Stance.COOPERATE,
                trade=TradeOrder(
                    side=TradeSide.HOLD, quantity=0, limit_price=self._current_price
                ),
            )
        else:
            bot_action = raw_bot_action

        record = resolve_round_step(
            self._human,
            self._bot,
            human_action,
            bot_action,
            round_num=self._round_num,
            round_resource=self._current_resource,
            market_price=self._current_price,
            viol_a=(),
            viol_b=bot_errors,
            config=self.config,
            market_event=self._current_event,
            traded_recently_a=self._traded_in_cycle,
            traded_recently_b=self._traded_in_cycle,
        )
        self._records.append(record)
        if bot_action.stance == Stance.COOPERATE:
            self._bot_coop_rounds += 1
        if record.trade_executed:
            self._traded_in_cycle = True
        if self.config.production_enabled and self._round_num % self.config.production_interval == 0:
            self._traded_in_cycle = False

        self._history_human.append(
            PublicRoundSummary(
                round_num=self._round_num,
                round_resource=self._current_resource,
                market_price=self._current_price,
                own_stance=human_action.stance,
                opp_stance=bot_action.stance,
                own_order=human_action.trade,
                opp_order=bot_action.trade,
                trade_executed=record.trade_executed,
                trade_qty=record.trade_qty,
                clearing_price=record.clearing_price,
                own_round_gold_delta=record.gold_delta_a,
                opp_round_gold_delta=record.gold_delta_b,
                own_signal=human_action.signal,
                opp_signal=bot_action.signal,
            )
        )
        self._history_bot.append(
            PublicRoundSummary(
                round_num=self._round_num,
                round_resource=self._current_resource,
                market_price=self._current_price,
                own_stance=bot_action.stance,
                opp_stance=human_action.stance,
                own_order=bot_action.trade,
                opp_order=human_action.trade,
                trade_executed=record.trade_executed,
                trade_qty=record.trade_qty,
                clearing_price=record.clearing_price,
                own_round_gold_delta=record.gold_delta_b,
                opp_round_gold_delta=record.gold_delta_a,
                own_signal=bot_action.signal,
                opp_signal=human_action.signal,
            )
        )

        if self._round_num >= self.config.rounds_per_match:
            self.finished = True
        else:
            self._round_num += 1
            self._current_resource = (
                Resource.ENERGY if self._round_num % 2 == 1 else Resource.DATA
            )
            base_p = step_market_price(
                self._market_prices[self._current_resource], self._rng, self.config
            )
            self._current_event = sample_market_event(
                self._round_num, self._current_resource, self._rng, self.config
            )
            self._current_price = apply_market_event_price(
                base_p, self._current_resource, self._current_event, self.config
            )
            self._market_prices[self._current_resource] = self._current_price

        return {
            "ok": True,
            "last_round": record.to_dict(),
            "state": self.get_state(),
        }


class DesktopApi:
    """pywebview üzerinden JS katmanına açılan saf Python köprü sınıfı."""

    def __init__(self, workspace_root: Path | None = None, start_mode: str = "game") -> None:
        self._workspace_root = (workspace_root or Path.cwd()).resolve()
        self._start_mode = "sim" if start_mode == "sim" else "game"
        self._last_result: ArenaRunResult | None = None
        self._replays_by_id: dict[str, MatchReplay] = {}
        self._champion_meta: dict[str, Any] | None = None
        self._human_session: HumanMatchSession | None = None
        self._game = GameService(
            workspace_root=self._workspace_root,
            resolve_opponent=self._resolve_opponent,
            list_opponents=self._build_opponents_list,
        )

    def get_initial_mode(self) -> str:
        """Uygulama açılış modunu döner ('game' veya 'sim')."""
        return self._start_mode

    def _custom_dir(self) -> Path:
        return self._workspace_root / "examples" / "custom_agents"

    def _safe_load_custom(self, config: GameConfig) -> list[BaseAgent]:
        cdir = self._custom_dir()
        if not cdir.exists() or not cdir.is_dir():
            return []
        try:
            return load_custom_agents(cdir, config)
        except Exception:
            return []

    def _build_opponents_list(self) -> list[dict[str, Any]]:
        cfg = GameConfig()
        built_in = [*create_baseline_anchors(cfg), *create_advanced_agents(cfg)]
        custom = self._safe_load_custom(cfg)
        opponents = [
            {
                "agent_id": a.agent_id,
                "name": a.name,
                "family": a.family,
                "is_champion": False,
                "avatar_theme": str(getattr(a, "avatar_theme", "")),
            }
            for a in [*built_in, *custom]
        ]
        if self._champion_meta is not None:
            opponents.append(
                {
                    "agent_id": str(self._champion_meta["agent_id"]),
                    "name": f"{self._champion_meta['name']} (Şampiyon)",
                    "family": str(self._champion_meta["family"]),
                    "is_champion": True,
                }
            )
        return opponents

    def _resolve_opponent(self, opponent_id: str, config: GameConfig) -> BaseAgent | None:
        pool = [
            *create_baseline_anchors(config),
            *create_advanced_agents(config),
            *self._safe_load_custom(config),
        ]
        for agent in pool:
            if agent.agent_id == opponent_id:
                return agent

        if self._champion_meta is not None and self._champion_meta["agent_id"] == opponent_id:
            genome_data = self._champion_meta.get("genome")
            if isinstance(genome_data, dict):
                genome = StrategyGenome(**{k: float(v) for k, v in genome_data.items()})
                return GenomeAgent(
                    agent_id=str(self._champion_meta["agent_id"]),
                    name=str(self._champion_meta["name"]),
                    genome=genome,
                    config=config,
                    generation=int(self._champion_meta.get("generation", 1)),
                    parents=tuple(self._champion_meta.get("parents", [])),
                )
        return None

    def get_defaults(self) -> dict[str, Any]:
        """Arayüz için varsayılan parametreleri ve mevcut rakipleri döner."""
        return {
            "params": {
                "seasons": 5,
                "seed": 42,
                "format": "round_robin",
                "rounds": 20,
                "evolvable": 6,
                "eliminate": 3,
                "mutation_rate": 0.35,
                "payoff_temptation": 15.0,
                "payoff_mutual_coop": 8.0,
                "trade_exploit_surcharge": 2.0,
                "reputation_enabled": True,
                "production_enabled": True,
                "market_shocks_enabled": True,
                "include_advanced_agents": True,
                "evo_mode": "genome",
                "agent_dir": "",
            },
            "opponents": self._build_opponents_list(),
        }

    def run_tournament(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Turnuvayı çalıştırır, tekrar kayıtlarını önbelleğe alır ve özeti döner."""
        p = params or {}
        try:
            seasons = int(p.get("seasons", 5))
            seed = int(p.get("seed", 42))
            fmt_raw = str(p.get("format", "round_robin"))
            if fmt_raw not in ("round_robin", "swiss"):
                raise ValueError(f"Desteklenmeyen format: {fmt_raw}")
            fmt = cast(Literal["round_robin", "swiss"], fmt_raw)
            rounds = int(p.get("rounds", 20))
            evolvable = int(p.get("evolvable", 6))
            eliminate = int(p.get("eliminate", 3))
            mutation_rate = float(p.get("mutation_rate", 0.35))
            payoff_t = float(p.get("payoff_temptation", 15.0))
            payoff_r = float(p.get("payoff_mutual_coop", 8.0))
            surcharge = float(p.get("trade_exploit_surcharge", 2.0))
            rep_enabled = bool(p.get("reputation_enabled", True))
            prod_enabled = bool(p.get("production_enabled", True))
            shocks_enabled = bool(p.get("market_shocks_enabled", True))
            include_adv = bool(p.get("include_advanced_agents", True))
            agent_dir_raw = str(p.get("agent_dir", "")).strip()

            if not (1 <= seasons <= 20):
                raise ValueError("Sezon sayısı 1 ile 20 arasında olmalıdır.")
            if not (4 <= rounds <= 60):
                raise ValueError("Maç başına tur sayısı 4 ile 60 arasında olmalıdır.")
            if not (2 <= evolvable <= 12):
                raise ValueError("Evrimsel ajan sayısı 2 ile 12 arasında olmalıdır.")

            game_cfg = GameConfig(
                rounds_per_match=rounds,
                payoff_temptation=payoff_t,
                payoff_mutual_coop=payoff_r,
                trade_exploit_surcharge=surcharge,
                reputation_enabled=rep_enabled,
                production_enabled=prod_enabled,
                market_shocks_enabled=shocks_enabled,
            )
            tour_cfg = TournamentConfig(format=fmt)
            evo_cfg = EvolutionConfig(
                seasons=seasons,
                evolvable_count=evolvable,
                eliminate_count=eliminate,
                mutation_rate=mutation_rate,
                seed=seed,
                include_advanced_agents=include_adv,
                evo_mode=cast(Literal["genome", "neuro", "mixed"], str(p.get("evo_mode", "genome"))),
            )
            extra_agents = (
                load_custom_agents(Path(agent_dir_raw), game_cfg) if agent_dir_raw else None
            )
        except (TypeError, ValueError, FileNotFoundError) as exc:
            return {"ok": False, "error": str(exc)}

        runner = ArenaRunner(game_cfg, tour_cfg, evo_cfg, extra_agents=extra_agents)
        result = runner.run()
        self._last_result = result
        self._replays_by_id = {r.match_id: r for r in result.all_replays}

        champ_standing = result.seasons[-1].standings[0]
        champ_dir = result.agent_directory.get(champ_standing.agent_id, {})
        if not champ_standing.is_anchor and "genome" in champ_dir:
            self._champion_meta = dict(champ_dir)
        else:
            self._champion_meta = None

        match_index = [
            {
                "match_id": r.match_id,
                "season": r.season,
                "agent_a_id": r.agent_a_id,
                "agent_b_id": r.agent_b_id,
                "agent_a_name": r.agent_a_name,
                "agent_b_name": r.agent_b_name,
                "winner_id": r.winner_id,
                "net_gain_a": round(r.net_gain_a, 2),
                "net_gain_b": round(r.net_gain_b, 2),
                "total_trade_volume": r.total_trade_volume,
                "cooperation_rate": round(r.cooperation_rate, 4),
            }
            for r in result.all_replays
        ]

        return {
            "ok": True,
            "summary": result.to_summary_dict(),
            "match_index": match_index,
            "opponents": self._build_opponents_list(),
        }

    def get_match_replay(self, match_id: str) -> dict[str, Any]:
        """Önbellekteki bir maçın tur-tur tekrar kaydını döner."""
        replay = self._replays_by_id.get(str(match_id))
        if replay is None:
            return {"ok": False, "error": f"'{match_id}' maçı bulunamadı."}
        return {"ok": True, "replay": replay.to_dict()}

    def export_report(self, folder_name: str = "desktop_export") -> dict[str, Any]:
        """Son turnuva sonucunu `reports/<folder_name>` altına dışa aktarır."""
        if self._last_result is None:
            return {"ok": False, "error": "Önce bir turnuva çalıştırın."}

        cleaned = str(folder_name).strip()
        if not _SAFE_FOLDER_RE.match(cleaned):
            return {
                "ok": False,
                "error": "Klasör adı yalnızca harf, rakam, '_' ve '-' içerebilir (1-64 karakter).",
            }

        reports_root = (self._workspace_root / "reports").resolve()
        out_dir = (reports_root / cleaned).resolve()
        if out_dir.parent != reports_root:
            return {"ok": False, "error": "Geçersiz hedef klasör yolu."}

        out_dir.mkdir(parents=True, exist_ok=True)
        summary_path = out_dir / "tournament_summary.json"
        replays_path = out_dir / "replays.json"
        html_path = out_dir / "arena_report.html"

        summary_path.write_text(
            json.dumps(self._last_result.to_summary_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        replays_path.write_text(
            json.dumps(
                [r.to_dict() for r in self._last_result.all_replays], ensure_ascii=False
            ),
            encoding="utf-8",
        )
        generate_html_report(self._last_result, html_path)

        return {
            "ok": True,
            "paths": {
                "directory": str(out_dir),
                "summary": str(summary_path),
                "replays": str(replays_path),
                "html": str(html_path),
            },
        }

    def run_sweep(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Çoklu-seed istatistiksel kıyaslama çalıştırır."""
        p = params or {}
        try:
            seed_count = max(1, min(30, int(p.get("seed_count", 6))))
            base_seed = int(p.get("base_seed", 100))
            seasons = max(1, min(10, int(p.get("seasons", 4))))
            rounds = max(4, min(40, int(p.get("rounds", 16))))
            include_adv = bool(p.get("include_advanced_agents", True))
            evo_mode_raw = str(p.get("evo_mode", "genome"))
            if evo_mode_raw not in ("genome", "neuro", "mixed"):
                raise ValueError(f"Desteklenmeyen evrim modu: {evo_mode_raw}")
            evo_mode = cast(Literal["genome", "neuro", "mixed"], evo_mode_raw)
            agent_dir_raw = str(p.get("agent_dir", "")).strip()

            game_cfg = GameConfig(rounds_per_match=rounds)
            tour_cfg = TournamentConfig(format="round_robin")
            evo_cfg = EvolutionConfig(
                seasons=seasons,
                evolvable_count=6,
                eliminate_count=3,
                seed=base_seed,
                include_advanced_agents=include_adv,
                evo_mode=evo_mode,
            )
            seeds = [base_seed + i for i in range(seed_count)]
            sweep_res = run_multi_seed_sweep(
                game_cfg,
                tour_cfg,
                evo_cfg,
                seeds=seeds,
                custom_agent_dir=Path(agent_dir_raw) if agent_dir_raw else None,
            )
            return {"ok": True, "sweep": sweep_res}
        except (TypeError, ValueError, FileNotFoundError) as exc:
            return {"ok": False, "error": str(exc)}

    def run_what_if(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """4 ekonomi senaryosu için What-If duyarlılık karşılaştırması yapar."""
        p = params or {}
        try:
            seed_count = max(1, min(15, int(p.get("seed_count", 4))))
            base_seed = int(p.get("base_seed", 100))
            seasons = max(1, min(8, int(p.get("seasons", 4))))
            rounds = max(4, min(40, int(p.get("rounds", 16))))
            include_adv = bool(p.get("include_advanced_agents", True))

            game_cfg = GameConfig(rounds_per_match=rounds)
            tour_cfg = TournamentConfig(format="round_robin")
            evo_cfg = EvolutionConfig(
                seasons=seasons,
                evolvable_count=6,
                eliminate_count=3,
                seed=base_seed,
                include_advanced_agents=include_adv,
            )
            seeds = [base_seed + i for i in range(seed_count)]
            scenarios = run_what_if_ablation(game_cfg, tour_cfg, evo_cfg, seeds=seeds)
            return {"ok": True, "scenarios": scenarios, "seeds": seeds}
        except (TypeError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    def get_studio_info(self) -> dict[str, Any]:
        """Bot Tasarla stüdyosu için hazır şablonlar, gen sınırları ve mevcut botlar."""
        return {
            "ok": True,
            "presets": STUDIO_PRESETS,
            "bounds": {k: list(v) for k, v in GENE_BOUNDS.items()},
            "avatar_themes": list(AVATAR_THEMES),
            "bots": list_custom_bots(self._custom_dir()),
        }

    def save_studio_bot(
        self,
        name: str,
        genes: dict[str, float],
        avatar_theme: str = "witcher",
    ) -> dict[str, Any]:
        """Slider değerlerinden özel bot üretip kaydeder."""
        res = save_custom_genome_bot(name, genes, self._custom_dir(), avatar_theme=avatar_theme)
        if res.get("ok"):
            res["bots"] = list_custom_bots(self._custom_dir())
            res["opponents"] = self._build_opponents_list()
        return res

    def delete_studio_bot(self, filename: str) -> dict[str, Any]:
        """Kaydedilmiş bir stüdyo botunu (`studio_*.py`) siler."""
        res = delete_custom_bot(filename, self._custom_dir())
        if res.get("ok"):
            res["bots"] = list_custom_bots(self._custom_dir())
            res["opponents"] = self._build_opponents_list()
        return res

    def run_market_table(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """4 oyunculu ortak emir defterli Pazar Masası maçı koşar."""
        p = params or {}
        try:
            seed = int(p.get("seed", 42))
            rounds = max(4, min(40, int(p.get("rounds", 20))))
            raw_ids = p.get("agent_ids") or [
                "fair_trader",
                "shark_bot",
                "bayesian_merchant",
                "ucb_trader",
            ]
            agent_ids = [str(x) for x in raw_ids]
            if not (3 <= len(agent_ids) <= 6):
                raise ValueError("Pazar masası için 3 ile 6 arasında ajan seçin.")
            game_cfg = GameConfig(rounds_per_match=rounds)
            agents: list[BaseAgent] = []
            for idx, aid in enumerate(agent_ids):
                found = self._resolve_opponent(aid, game_cfg)
                if found is None:
                    raise ValueError(f"Ajan bulunamadı: {aid}")
                if any(a.agent_id == found.agent_id for a in agents):
                    found.agent_id = f"{found.agent_id}_{idx + 1}"
                    found.name = f"{found.name}-{idx + 1}"
                agents.append(found)
            replay = MarketTableEngine(game_cfg).run_table(agents, seed=seed)
            return {"ok": True, "replay": replay.to_dict()}
        except (TypeError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    def start_human_match(
        self,
        opponent_id: str = "bayesian_merchant",
        seed: int = 42,
        rounds: int = 20,
    ) -> dict[str, Any]:
        """İnsan vs Bot maçı başlatır."""
        try:
            seed_int = int(seed)
            rounds_int = int(rounds)
            if not (4 <= rounds_int <= 40):
                raise ValueError("Tur sayısı 4 ile 40 arasında olmalıdır.")
            game_cfg = GameConfig(rounds_per_match=rounds_int)
        except (TypeError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

        opponent = self._resolve_opponent(str(opponent_id), game_cfg)
        if opponent is None:
            return {"ok": False, "error": f"Rakip bulunamadı: {opponent_id}"}

        self._human_session = HumanMatchSession(opponent, game_cfg, seed=seed_int)
        return {"ok": True, "state": self._human_session.get_state()}

    def submit_human_turn(
        self,
        stance: str,
        side: str,
        quantity: int,
        limit_price: float,
        signal: str = "none",
    ) -> dict[str, Any]:
        """Aktif İnsan vs Bot maçında tek tur hamlesi oynar."""
        if self._human_session is None:
            return {"ok": False, "errors": ["Önce yeni bir maç başlatın."]}
        return self._human_session.play_turn(stance, side, quantity, limit_price, signal)

    # ------------------------------------------------------------------
    # Eko Oyun v4 — Tam Ekran Pixel-Art Oyun Modu JS-API
    # ------------------------------------------------------------------

    def game_get_overview(self) -> dict[str, Any]:
        return self._game.get_overview()

    def game_update_profile(self, nickname: str, hero_theme: str) -> dict[str, Any]:
        return self._game.update_profile(nickname, hero_theme)

    def game_start_campaign(self, stage_id: str) -> dict[str, Any]:
        return self._game.start_campaign_stage(stage_id)

    def game_start_quick_duel(
        self,
        opponent_id: str,
        rounds: int = 12,
        biome: str = "tavern",
        seed: int = 42,
    ) -> dict[str, Any]:
        return self._game.start_quick_duel(opponent_id, rounds=rounds, biome=biome, seed=seed)

    def game_submit_duel_turn(
        self,
        stance: str,
        side: str,
        quantity: int,
        limit_price: float,
        signal: str = "none",
    ) -> dict[str, Any]:
        return self._game.submit_duel_turn(stance, side, quantity, limit_price, signal)

    def game_roguelike_start(self, seed: int = 42) -> dict[str, Any]:
        return self._game.start_roguelike(seed=seed)

    def game_roguelike_battle(self) -> dict[str, Any]:
        return self._game.start_roguelike_battle()

    def game_roguelike_pick_relic(self, relic_id: str) -> dict[str, Any]:
        return self._game.pick_roguelike_relic(relic_id)

    def game_market_start(
        self,
        opponent_ids: list[str] | None = None,
        rounds: int = 12,
        seed: int = 42,
    ) -> dict[str, Any]:
        return self._game.start_market_match(opponent_ids=opponent_ids, rounds=rounds, seed=seed)

    def game_market_turn(
        self,
        stance: str,
        side: str,
        quantity: int,
        limit_price: float,
        signal: str = "none",
    ) -> dict[str, Any]:
        return self._game.submit_market_turn(stance, side, quantity, limit_price, signal)

    def game_guild_recruit(self, agent_id: str) -> dict[str, Any]:
        return self._game.recruit_trader(agent_id)

    def game_guild_upgrade(self) -> dict[str, Any]:
        return self._game.upgrade_guild()

    def game_guild_expedition(self, seed: int = 42) -> dict[str, Any]:
        return self._game.run_guild_expedition(seed=seed)

    def game_claim_contract(self, contract_id: str) -> dict[str, Any]:
        return self._game.claim_contract(contract_id)

    # ------------------------------------------------------------------
    # Eko Oyun v4.1 — Eko Dizi (Canlı Sezon İzleyici Modu) JS-API
    # ------------------------------------------------------------------

    def game_series_start_season(
        self,
        season_num: int = 0,
        theme: str = "classic",
        seed: int = 42,
        include_custom: bool = True,
    ) -> dict[str, Any]:
        return self._game.series_start_season(
            season_num=season_num,
            theme=theme,
            seed=seed,
            include_custom=include_custom,
        )

    def game_series_get_episode(self, episode_index: int = 0) -> dict[str, Any]:
        return self._game.series_get_episode(episode_index=episode_index)

    def game_series_predict(self, episode_index: int, agent_id: str) -> dict[str, Any]:
        return self._game.series_predict(episode_index=episode_index, agent_id=agent_id)

    def game_series_complete_episode(self, episode_index: int) -> dict[str, Any]:
        return self._game.series_complete_episode(episode_index=episode_index)
