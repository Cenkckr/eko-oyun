"""Eko Oyun — Turnuva yöneticisi (Round-Robin / İsviçre) ve sezonluk evrim döngüsü."""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from eko_oyun.agents import (
    BaseAgent,
    GenomeAgent,
    StrategyGenome,
    TinyMLPAgent,
    TinyMLPGenome,
    create_advanced_agents,
    create_baseline_anchors,
    create_initial_evolvable_pool,
    create_initial_neuro_pool,
)
from eko_oyun.config import EvolutionConfig, GameConfig, TournamentConfig
from eko_oyun.elo import update_elo
from eko_oyun.engine import MatchEngine
from eko_oyun.meta import (
    compute_family_matrix,
    compute_head_to_head,
    compute_season_meta,
)
from eko_oyun.models import MatchReplay, Stance


@dataclass(frozen=True)
class AgentStanding:
    """Sezon sonu sıralama satırı."""

    rank: int
    agent_id: str
    name: str
    family: str
    generation: int
    is_anchor: bool
    elo: float
    elo_delta: float
    wins: int
    draws: int
    losses: int
    matches: int
    avg_net_gain: float
    total_net_gain: float
    cooperation_rate: float
    trades_made: int
    reputation: float = 0.65
    production_bonus_total: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "agent_id": self.agent_id,
            "name": self.name,
            "family": self.family,
            "generation": self.generation,
            "is_anchor": self.is_anchor,
            "elo": round(self.elo, 2),
            "elo_delta": round(self.elo_delta, 2),
            "wins": self.wins,
            "draws": self.draws,
            "losses": self.losses,
            "matches": self.matches,
            "avg_net_gain": round(self.avg_net_gain, 2),
            "total_net_gain": round(self.total_net_gain, 2),
            "cooperation_rate": round(self.cooperation_rate, 4),
            "trades_made": self.trades_made,
            "reputation": round(self.reputation, 4),
            "production_bonus_total": round(self.production_bonus_total, 2),
        }


@dataclass(frozen=True)
class EliminationEvent:
    """Sezon sonunda elenen evrimsel ajan kaydı."""

    season: int
    agent_id: str
    name: str
    generation: int
    elo: float
    avg_net_gain: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "agent_id": self.agent_id,
            "name": self.name,
            "generation": self.generation,
            "elo": round(self.elo, 2),
            "avg_net_gain": round(self.avg_net_gain, 2),
        }


@dataclass(frozen=True)
class SpawnEvent:
    """Sezon sonunda üretilen yeni nesil ajan kaydı."""

    season: int
    agent_id: str
    name: str
    generation: int
    parents: tuple[str, ...]
    genome: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "agent_id": self.agent_id,
            "name": self.name,
            "generation": self.generation,
            "parents": list(self.parents),
            "genome": dict(self.genome),
        }


@dataclass(frozen=True)
class SeasonResult:
    """Tamamlanan tek bir sezonun sonuçları."""

    season: int
    seed: int
    standings: tuple[AgentStanding, ...]
    replays: tuple[MatchReplay, ...]
    meta: dict[str, Any]
    eliminated: tuple[EliminationEvent, ...]
    spawned: tuple[SpawnEvent, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "seed": self.seed,
            "standings": [s.to_dict() for s in self.standings],
            "meta": self.meta,
            "eliminated": [e.to_dict() for e in self.eliminated],
            "spawned": [s.to_dict() for s in self.spawned],
            "match_ids": [r.match_id for r in self.replays],
        }


@dataclass(frozen=True)
class ArenaRunResult:
    """Çok sezonlu arena koşumunun bütünsel sonucu."""

    game_config: GameConfig
    tournament_config: TournamentConfig
    evolution_config: EvolutionConfig
    seasons: tuple[SeasonResult, ...]
    all_replays: tuple[MatchReplay, ...]
    elo_history: dict[str, list[dict[str, Any]]]
    global_head_to_head: dict[str, dict[str, dict[str, float | int]]]
    global_family_matrix: dict[str, dict[str, dict[str, float | int]]]
    agent_directory: dict[str, dict[str, Any]]

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "config": {
                "game": {
                    "rounds_per_match": self.game_config.rounds_per_match,
                    "initial_gold": self.game_config.initial_gold,
                    "initial_energy": self.game_config.initial_energy,
                    "initial_data": self.game_config.initial_data,
                    "payoff_mutual_coop": self.game_config.payoff_mutual_coop,
                    "payoff_temptation": self.game_config.payoff_temptation,
                    "payoff_sucker": self.game_config.payoff_sucker,
                    "payoff_mutual_defect": self.game_config.payoff_mutual_defect,
                    "trade_exploit_surcharge": self.game_config.trade_exploit_surcharge,
                },
                "tournament": {
                    "format": self.tournament_config.format,
                    "double_round_robin": self.tournament_config.double_round_robin,
                    "swiss_rounds": self.tournament_config.swiss_rounds,
                    "elo_k_factor": self.tournament_config.elo_k_factor,
                    "initial_elo": self.tournament_config.initial_elo,
                },
                "evolution": {
                    "seasons": self.evolution_config.seasons,
                    "evolvable_count": self.evolution_config.evolvable_count,
                    "eliminate_count": self.evolution_config.eliminate_count,
                    "mutation_rate": self.evolution_config.mutation_rate,
                    "mutation_sigma": self.evolution_config.mutation_sigma,
                    "seed": self.evolution_config.seed,
                },
            },
            "total_matches": len(self.all_replays),
            "seasons": [s.to_dict() for s in self.seasons],
            "elo_history": self.elo_history,
            "global_head_to_head": self.global_head_to_head,
            "global_family_matrix": self.global_family_matrix,
            "agent_directory": self.agent_directory,
        }


def _swiss_pairings(
    agents: Sequence[BaseAgent],
    points: dict[str, float],
    ratings: dict[str, float],
    played_pairs: set[frozenset[str]],
) -> list[tuple[BaseAgent, BaseAgent]]:
    """Mevcut puan/Elo sırasına göre tekrar eşleşmeden kaçınarak İsviçre çiftleri kurar."""
    ordered = sorted(
        agents,
        key=lambda a: (points.get(a.agent_id, 0.0), ratings.get(a.agent_id, 1500.0), a.agent_id),
        reverse=True,
    )
    used: set[str] = set()
    pairs: list[tuple[BaseAgent, BaseAgent]] = []

    for i, agent_a in enumerate(ordered):
        if agent_a.agent_id in used:
            continue
        opponent: BaseAgent | None = None
        # Önce daha önce oynanmamış en yakın sıradaki rakibi seç
        for j in range(i + 1, len(ordered)):
            cand = ordered[j]
            if cand.agent_id in used:
                continue
            if frozenset((agent_a.agent_id, cand.agent_id)) not in played_pairs:
                opponent = cand
                break
        # Tüm rakiplerle oynandıysa ilk boş rakibi al
        if opponent is None:
            for j in range(i + 1, len(ordered)):
                cand = ordered[j]
                if cand.agent_id not in used:
                    opponent = cand
                    break
        if opponent is not None:
            used.add(agent_a.agent_id)
            used.add(opponent.agent_id)
            pairs.append((agent_a, opponent))

    return pairs


class TournamentManager:
    """Sezonluk Round-Robin veya İsviçre usulü turnuva yürütücüsü."""

    def __init__(self, engine: MatchEngine, config: TournamentConfig | None = None) -> None:
        self.engine = engine
        self.config = config or TournamentConfig()

    def run_season(
        self,
        agents: Sequence[BaseAgent],
        ratings: dict[str, float],
        *,
        season: int,
        seed: int,
        reputations: dict[str, float] | None = None,
    ) -> SeasonResult:
        rng = random.Random(seed)
        cfg = self.engine.config
        start_ratings = {a.agent_id: ratings.get(a.agent_id, self.config.initial_elo) for a in agents}
        for aid, r in start_ratings.items():
            ratings[aid] = r

        rep_map: dict[str, float] = reputations if reputations is not None else {}
        for a in agents:
            rep_map.setdefault(a.agent_id, cfg.initial_reputation)

        stats: dict[str, dict[str, float | int]] = {
            a.agent_id: {
                "wins": 0,
                "draws": 0,
                "losses": 0,
                "matches": 0,
                "total_net_gain": 0.0,
                "coop_actions": 0,
                "total_actions": 0,
                "trades_made": 0,
                "points": 0.0,
                "production_bonus_total": 0.0,
            }
            for a in agents
        }

        replays: list[MatchReplay] = []
        match_idx = 0

        def play_pair(
            agent_a: BaseAgent,
            agent_b: BaseAgent,
            fixed_valuations: tuple[tuple[float, float], tuple[float, float]] | None = None,
        ) -> MatchReplay:
            nonlocal match_idx
            match_idx += 1
            match_seed = rng.randint(1, 2_000_000_000)
            match_id = f"S{season}-M{match_idx:03d}"
            replay = self.engine.run_match(
                agent_a,
                agent_b,
                seed=match_seed,
                match_id=match_id,
                season=season,
                fixed_valuations=fixed_valuations,
                rep_a=rep_map[agent_a.agent_id],
                rep_b=rep_map[agent_b.agent_id],
            )
            replays.append(replay)

            sa = stats[agent_a.agent_id]
            sb = stats[agent_b.agent_id]
            sa["matches"] = int(sa["matches"]) + 1
            sb["matches"] = int(sb["matches"]) + 1
            sa["total_net_gain"] = float(sa["total_net_gain"]) + replay.net_gain_a
            sb["total_net_gain"] = float(sb["total_net_gain"]) + replay.net_gain_b
            sa["trades_made"] = int(sa["trades_made"]) + replay.total_trades_executed
            sb["trades_made"] = int(sb["trades_made"]) + replay.total_trades_executed
            sa["production_bonus_total"] = (
                float(sa["production_bonus_total"]) + replay.total_production_bonus_a
            )
            sb["production_bonus_total"] = (
                float(sb["production_bonus_total"]) + replay.total_production_bonus_b
            )

            coop_a = sum(1 for r in replay.rounds if r.action_a.stance == Stance.COOPERATE)
            coop_b = sum(1 for r in replay.rounds if r.action_b.stance == Stance.COOPERATE)
            sa["coop_actions"] = int(sa["coop_actions"]) + coop_a
            sa["total_actions"] = int(sa["total_actions"]) + len(replay.rounds)
            sb["coop_actions"] = int(sb["coop_actions"]) + coop_b
            sb["total_actions"] = int(sb["total_actions"]) + len(replay.rounds)

            # Maç sonu sezon içi itibar EMA güncellemesi
            if cfg.reputation_enabled and replay.rounds:
                n_r = float(len(replay.rounds))
                alpha = cfg.reputation_ema_alpha
                rep_map[agent_a.agent_id] = (1.0 - alpha) * rep_map[agent_a.agent_id] + alpha * (
                    coop_a / n_r
                )
                rep_map[agent_b.agent_id] = (1.0 - alpha) * rep_map[agent_b.agent_id] + alpha * (
                    coop_b / n_r
                )

            if replay.winner_id == agent_a.agent_id:
                score_a = 1.0
                sa["wins"] = int(sa["wins"]) + 1
                sb["losses"] = int(sb["losses"]) + 1
                sa["points"] = float(sa["points"]) + 1.0
            elif replay.winner_id == agent_b.agent_id:
                score_a = 0.0
                sb["wins"] = int(sb["wins"]) + 1
                sa["losses"] = int(sa["losses"]) + 1
                sb["points"] = float(sb["points"]) + 1.0
            else:
                score_a = 0.5
                sa["draws"] = int(sa["draws"]) + 1
                sb["draws"] = int(sb["draws"]) + 1
                sa["points"] = float(sa["points"]) + 0.5
                sb["points"] = float(sb["points"]) + 0.5

            new_a, new_b = update_elo(
                ratings[agent_a.agent_id],
                ratings[agent_b.agent_id],
                score_a,
                k_factor=self.config.elo_k_factor,
            )
            ratings[agent_a.agent_id] = new_a
            ratings[agent_b.agent_id] = new_b
            return replay

        if self.config.format == "round_robin":
            base_pairs: list[tuple[BaseAgent, BaseAgent]] = []
            for i in range(len(agents)):
                for j in range(i + 1, len(agents)):
                    base_pairs.append((agents[i], agents[j]))
            rng.shuffle(base_pairs)

            for agent_a, agent_b in base_pairs:
                first_replay = play_pair(agent_a, agent_b)
                if self.config.double_round_robin:
                    # Rövanş maçında gizli değerlemeler takas edilir
                    swapped = (first_replay.valuations_b, first_replay.valuations_a)
                    play_pair(agent_b, agent_a, fixed_valuations=swapped)
        else:
            played_pairs: set[frozenset[str]] = set()
            for _ in range(self.config.swiss_rounds):
                pts = {aid: float(s["points"]) for aid, s in stats.items()}
                round_pairs = _swiss_pairings(agents, pts, ratings, played_pairs)
                for agent_a, agent_b in round_pairs:
                    played_pairs.add(frozenset((agent_a.agent_id, agent_b.agent_id)))
                    play_pair(agent_a, agent_b)

        standings_raw: list[AgentStanding] = []
        for a in agents:
            st = stats[a.agent_id]
            m = int(st["matches"])
            tot_act = int(st["total_actions"])
            elo_now = ratings[a.agent_id]
            standings_raw.append(
                AgentStanding(
                    rank=0,
                    agent_id=a.agent_id,
                    name=a.name,
                    family=a.family,
                    generation=a.generation,
                    is_anchor=a.is_anchor,
                    elo=elo_now,
                    elo_delta=elo_now - start_ratings[a.agent_id],
                    wins=int(st["wins"]),
                    draws=int(st["draws"]),
                    losses=int(st["losses"]),
                    matches=m,
                    avg_net_gain=(float(st["total_net_gain"]) / m) if m > 0 else 0.0,
                    total_net_gain=float(st["total_net_gain"]),
                    cooperation_rate=(int(st["coop_actions"]) / tot_act) if tot_act > 0 else 0.0,
                    trades_made=int(st["trades_made"]),
                    reputation=rep_map[a.agent_id],
                    production_bonus_total=float(st["production_bonus_total"]),
                )
            )

        standings_raw.sort(
            key=lambda s: (s.elo, s.avg_net_gain, s.wins, s.agent_id),
            reverse=True,
        )
        standings = tuple(
            AgentStanding(
                rank=idx,
                agent_id=s.agent_id,
                name=s.name,
                family=s.family,
                generation=s.generation,
                is_anchor=s.is_anchor,
                elo=s.elo,
                elo_delta=s.elo_delta,
                wins=s.wins,
                draws=s.draws,
                losses=s.losses,
                matches=s.matches,
                avg_net_gain=s.avg_net_gain,
                total_net_gain=s.total_net_gain,
                cooperation_rate=s.cooperation_rate,
                trades_made=s.trades_made,
                reputation=s.reputation,
                production_bonus_total=s.production_bonus_total,
            )
            for idx, s in enumerate(standings_raw, start=1)
        )

        meta = compute_season_meta(season, replays, agents)
        return SeasonResult(
            season=season,
            seed=seed,
            standings=standings,
            replays=tuple(replays),
            meta=meta,
            eliminated=(),
            spawned=(),
        )


class ArenaRunner:
    """Çok sezonlu hibrit (sabit kıyaslama + evrimleşen havuz) arena yürütücüsü."""

    def __init__(
        self,
        game_config: GameConfig | None = None,
        tournament_config: TournamentConfig | None = None,
        evolution_config: EvolutionConfig | None = None,
        anchors: Sequence[BaseAgent] | None = None,
        extra_agents: Sequence[BaseAgent] | None = None,
    ) -> None:
        self.game_config = game_config or GameConfig()
        self.tournament_config = tournament_config or TournamentConfig()
        self.evolution_config = evolution_config or EvolutionConfig()
        self.engine = MatchEngine(self.game_config)
        self.tournament = TournamentManager(self.engine, self.tournament_config)
        self._custom_anchors = list(anchors) if anchors is not None else None
        self._extra_agents = list(extra_agents) if extra_agents is not None else []

    def run(self) -> ArenaRunResult:
        evo_cfg = self.evolution_config
        master_rng = random.Random(evo_cfg.seed)

        anchors = (
            list(self._custom_anchors)
            if self._custom_anchors is not None
            else create_baseline_anchors(self.game_config)
        )
        if evo_cfg.include_advanced_agents:
            anchors.extend(create_advanced_agents(self.game_config, seed=evo_cfg.seed))
        if self._extra_agents:
            existing_ids = {a.agent_id for a in anchors}
            for extra in self._extra_agents:
                if extra.agent_id not in existing_ids:
                    extra.is_anchor = True
                    anchors.append(extra)
                    existing_ids.add(extra.agent_id)
        if evo_cfg.evo_mode == "neuro":
            evolvable: list[BaseAgent] = list(
                create_initial_neuro_pool(evo_cfg.evolvable_count, master_rng, self.game_config)
            )
        elif evo_cfg.evo_mode == "mixed":
            half = max(1, evo_cfg.evolvable_count // 2)
            evolvable = [
                *create_initial_evolvable_pool(half, master_rng, self.game_config),
                *create_initial_neuro_pool(
                    evo_cfg.evolvable_count - half, master_rng, self.game_config
                ),
            ]
        else:
            evolvable = list(
                create_initial_evolvable_pool(
                    evo_cfg.evolvable_count, master_rng, self.game_config
                )
            )

        ratings: dict[str, float] = {}
        reputations: dict[str, float] = {}
        agent_directory: dict[str, dict[str, Any]] = {}
        elo_history: dict[str, list[dict[str, Any]]] = {}

        for a in [*anchors, *evolvable]:
            ratings[a.agent_id] = self.tournament_config.initial_elo
            reputations[a.agent_id] = self.game_config.initial_reputation
            agent_directory[a.agent_id] = a.metadata()
            elo_history[a.agent_id] = []

        season_results: list[SeasonResult] = []
        all_replays: list[MatchReplay] = []

        for season in range(1, evo_cfg.seasons + 1):
            roster: list[BaseAgent] = [*anchors, *evolvable]
            season_seed = master_rng.randint(1, 2_000_000_000)

            s_result = self.tournament.run_season(
                roster, ratings, season=season, seed=season_seed, reputations=reputations
            )
            all_replays.extend(s_result.replays)

            # Sezonlar arası yumuşak itibar regresyonu
            for aid in list(reputations.keys()):
                reputations[aid] = (
                    0.5 * reputations[aid] + 0.5 * self.game_config.initial_reputation
                )

            for st in s_result.standings:
                elo_history.setdefault(st.agent_id, []).append(
                    {
                        "season": season,
                        "elo": round(st.elo, 2),
                        "rank": st.rank,
                        "avg_net_gain": round(st.avg_net_gain, 2),
                    }
                )

            eliminated_events: list[EliminationEvent] = []
            spawned_events: list[SpawnEvent] = []

            if season < evo_cfg.seasons and evo_cfg.eliminate_count > 0:
                evo_standings = [s for s in s_result.standings if not s.is_anchor]
                evo_standings.sort(key=lambda s: (s.elo, s.avg_net_gain, s.agent_id))

                to_eliminate = evo_standings[: evo_cfg.eliminate_count]
                eliminated_ids = {s.agent_id for s in to_eliminate}

                for s in to_eliminate:
                    eliminated_events.append(
                        EliminationEvent(
                            season=season,
                            agent_id=s.agent_id,
                            name=s.name,
                            generation=s.generation,
                            elo=s.elo,
                            avg_net_gain=s.avg_net_gain,
                        )
                    )

                survivors_by_id = {
                    a.agent_id: a for a in evolvable if a.agent_id not in eliminated_ids
                }
                survivor_standings = [s for s in evo_standings if s.agent_id not in eliminated_ids]
                survivor_standings.sort(
                    key=lambda s: (s.elo, s.avg_net_gain, s.agent_id), reverse=True
                )
                ordered_survivors = [survivors_by_id[s.agent_id] for s in survivor_standings]

                next_gen = season + 1
                new_children: list[BaseAgent] = []
                genome_survivors = [a for a in ordered_survivors if isinstance(a, GenomeAgent)]
                neuro_survivors = [a for a in ordered_survivors if isinstance(a, TinyMLPAgent)]

                for idx in range(1, evo_cfg.eliminate_count + 1):
                    parent_a = ordered_survivors[(idx - 1) % len(ordered_survivors)]
                    if isinstance(parent_a, TinyMLPAgent):
                        cand_n = [a for a in neuro_survivors if a.agent_id != parent_a.agent_id]
                        parent_nb = master_rng.choice(cand_n) if cand_n else parent_a
                        child_n_genome = TinyMLPGenome.crossover(
                            parent_a.genome, parent_nb.genome, master_rng
                        ).mutate(
                            master_rng,
                            mutation_rate=evo_cfg.mutation_rate,
                            mutation_sigma=evo_cfg.mutation_sigma,
                        )
                        child_id = f"neuro_g{next_gen}_{idx:02d}"
                        child_name = f"Neuro-G{next_gen}-{idx:02d}"
                        child_n = TinyMLPAgent(
                            agent_id=child_id,
                            name=child_name,
                            genome=child_n_genome,
                            config=self.game_config,
                            is_anchor=False,
                            generation=next_gen,
                            parents=(parent_a.agent_id, parent_nb.agent_id),
                        )
                        new_children.append(child_n)
                        ratings[child_id] = self.tournament_config.initial_elo
                        reputations[child_id] = self.game_config.initial_reputation
                        agent_directory[child_id] = child_n.metadata()
                        elo_history[child_id] = []
                        spawned_events.append(
                            SpawnEvent(
                                season=season,
                                agent_id=child_id,
                                name=child_name,
                                generation=next_gen,
                                parents=(parent_a.agent_id, parent_nb.agent_id),
                                genome={"arch_hidden": 6.0, "mlp_params": 64.0},
                            )
                        )
                    elif isinstance(parent_a, GenomeAgent):
                        cand_g = [a for a in genome_survivors if a.agent_id != parent_a.agent_id]
                        parent_gb = master_rng.choice(cand_g) if cand_g else parent_a
                        child_genome = StrategyGenome.crossover(
                            parent_a.genome, parent_gb.genome, master_rng
                        ).mutate(
                            master_rng,
                            mutation_rate=evo_cfg.mutation_rate,
                            mutation_sigma=evo_cfg.mutation_sigma,
                        )
                        child_id = f"evo_g{next_gen}_{idx:02d}"
                        child_name = f"Evo-G{next_gen}-{idx:02d}"
                        child = GenomeAgent(
                            agent_id=child_id,
                            name=child_name,
                            genome=child_genome,
                            config=self.game_config,
                            generation=next_gen,
                            parents=(parent_a.agent_id, parent_gb.agent_id),
                        )
                        new_children.append(child)
                        ratings[child_id] = self.tournament_config.initial_elo
                        reputations[child_id] = self.game_config.initial_reputation
                        agent_directory[child_id] = child.metadata()
                        elo_history[child_id] = []
                        spawned_events.append(
                            SpawnEvent(
                                season=season,
                                agent_id=child_id,
                                name=child_name,
                                generation=next_gen,
                                parents=(parent_a.agent_id, parent_gb.agent_id),
                                genome=child_genome.to_dict(),
                            )
                        )

                evolvable = [*ordered_survivors, *new_children]

            season_results.append(
                SeasonResult(
                    season=s_result.season,
                    seed=s_result.seed,
                    standings=s_result.standings,
                    replays=s_result.replays,
                    meta=s_result.meta,
                    eliminated=tuple(eliminated_events),
                    spawned=tuple(spawned_events),
                )
            )

        all_agent_ids = sorted(agent_directory.keys())
        return ArenaRunResult(
            game_config=self.game_config,
            tournament_config=self.tournament_config,
            evolution_config=self.evolution_config,
            seasons=tuple(season_results),
            all_replays=tuple(all_replays),
            elo_history=elo_history,
            global_head_to_head=compute_head_to_head(all_replays, all_agent_ids),
            global_family_matrix=compute_family_matrix(all_replays),
            agent_directory=agent_directory,
        )
