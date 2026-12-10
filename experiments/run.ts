/**
 * Reproducible experiments for the Hunger Royale report.
 * Every experiment uses the same engine as the live game (src/shared/simulation.ts).
 *
 * Usage: pnpm exec tsx experiments/run.ts <mode> [options as key=value]
 *   landscape   focal strategy on a grid vs. a uniformly random population
 *   encounters  per-round encounter statistics (random strategies)
 *   replicator  agent-based replicator-mutator dynamics on a strategy grid
 * Common options: out=<file.json> seed=<int> and any SimConfig key (e.g. zoneGradient=2).
 */
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname } from "node:path";
import {
  DEFAULT_CONFIG,
  createInitialMatch,
  createRng,
  stepRound,
} from "../src/shared/simulation.js";
import type { LobbyPlayer, MatchState, SimConfig, Strategy } from "../src/shared/types.js";

const [mode, ...rest] = process.argv.slice(2);
const opts: Record<string, string> = Object.fromEntries(
  rest.map((kv) => kv.split("=") as [string, string])
);
const num = (key: string, fallback: number) =>
  opts[key] !== undefined ? Number(opts[key]) : fallback;

const config: SimConfig = { ...DEFAULT_CONFIG };
for (const key of Object.keys(DEFAULT_CONFIG) as (keyof SimConfig)[]) {
  if (opts[key] !== undefined) (config[key] as number) = Number(opts[key]);
}
const N = num("players", 12);
const rng = createRng(num("seed", 1));

function lobby(strategies: Strategy[]): LobbyPlayer[] {
  return strategies.map((strategy, i) => ({
    id: `p${String(i).padStart(2, "0")}`,
    name: `p${i}`,
    color: "",
    ready: true,
    strategy,
  }));
}

interface MatchResult {
  final: MatchState;
  rounds: number;
  stalemate: boolean;
  perRound: { alive: number; engaged: number; damaged: number; radius: number }[];
}

function playMatch(strategies: Strategy[], trace = false): MatchResult {
  let state = createInitialMatch(lobby(strategies), config, Math.floor(rng() * 2 ** 31));
  const perRound: MatchResult["perRound"] = [];
  while (!state.finished) {
    const aliveBefore = state.players.filter((p) => p.alive).length;
    state = stepRound(state, config);
    if (trace) {
      perRound.push({
        alive: aliveBefore,
        engaged: state.players.filter(
          (p) => p.lastAction === "fight" || p.lastAction === "flee" ||
            (p.eliminatedRound === state.round)
        ).length,
        damaged: state.players.filter((p) => p.lastDamageTaken > 0).length,
        radius: state.mapRadius,
      });
    }
  }
  const alive = state.players.filter((p) => p.alive).length;
  return { final: state, rounds: state.round, stalemate: alive > 1, perRound };
}

const randomStrategy = (): Strategy => ({ aggression: rng(), damageRatio: rng() });

function winnerIndex(state: MatchState): number {
  let best = 0;
  state.players.forEach((p, i) => {
    if (p.points > state.players[best].points) best = i;
  });
  return best;
}

function save(data: unknown) {
  const out = opts.out ?? `experiments/results/${mode}.json`;
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, JSON.stringify({ mode, config, players: N, opts, data }));
  console.log(`wrote ${out}`);
}

if (mode === "landscape") {
  // Focal player at grid strategy, N-1 opponents drawn uniformly from [0,1]^2.
  const G = num("grid", 11);
  const reps = num("reps", 300);
  const shard = num("shard", 0);
  const shards = num("shards", 1);
  const cells: unknown[] = [];
  for (let ia = 0; ia < G; ia++) {
    if (ia % shards !== shard) continue;
    for (let id = 0; id < G; id++) {
      const focal = { aggression: ia / (G - 1), damageRatio: id / (G - 1) };
      let points = 0, wins = 0, survived = 0, kills = 0, lifetime = 0, relRank = 0;
      for (let r = 0; r < reps; r++) {
        const strategies = [focal, ...Array.from({ length: N - 1 }, randomStrategy)];
        const { final } = playMatch(strategies);
        const f = final.players[0];
        points += f.points;
        wins += winnerIndex(final) === 0 ? 1 : 0;
        survived += f.alive ? 1 : 0;
        kills += f.kills;
        lifetime += f.eliminatedRound ?? final.round;
        relRank += final.players.filter((p) => p.points < f.points).length / (N - 1);
      }
      cells.push({
        a: focal.aggression, d: focal.damageRatio,
        points: points / reps, win: wins / reps, survive: survived / reps,
        kills: kills / reps, lifetime: lifetime / reps, percentile: relRank / reps,
      });
    }
  }
  save(cells);
} else if (mode === "encounters") {
  const reps = num("reps", 2000);
  const maxT = 150;
  const sums = Array.from({ length: maxT }, () => ({ n: 0, alive: 0, engaged: 0, damaged: 0, radius: 0 }));
  const lengths: number[] = [];
  let stalemates = 0;
  for (let r = 0; r < reps; r++) {
    const res = playMatch(Array.from({ length: N }, randomStrategy), true);
    lengths.push(res.rounds);
    if (res.stalemate) stalemates++;
    res.perRound.forEach((pr, t) => {
      if (t >= maxT) return;
      const s = sums[t];
      s.n++; s.alive += pr.alive; s.engaged += pr.engaged; s.damaged += pr.damaged; s.radius += pr.radius;
    });
  }
  save({
    stalemateShare: stalemates / reps,
    lengths,
    perRound: sums.map((s, t) => ({
      round: t + 1, matches: s.n,
      alive: s.n ? s.alive / s.n : 0,
      engagedPerAlive: s.alive ? s.engaged / s.alive : 0,
      damagedPerAlive: s.alive ? s.damaged / s.alive : 0,
      radius: s.n ? s.radius / s.n : 0,
    })),
  });
} else if (mode === "replicator") {
  // Agent-based replicator-mutator dynamics on a G x G strategy grid.
  const G = num("grid", 6);
  const gens = num("gens", 150);
  const matchesPerGen = num("matches", 240);
  const mu = num("mu", 0.002);
  const K = G * G;
  const strategies: Strategy[] = Array.from({ length: K }, (_, k) => ({
    aggression: Math.floor(k / G) / (G - 1),
    damageRatio: (k % G) / (G - 1),
  }));
  let x = new Array(K).fill(1 / K);
  const sample = () => {
    let u = rng(), k = 0;
    while (k < K - 1 && u >= x[k]) { u -= x[k]; k++; }
    return k;
  };
  const history: { gen: number; meanA: number; meanD: number; meanPoints: number; x: number[] }[] = [];
  for (let g = 0; g <= gens; g++) {
    const meanA = x.reduce((s, xi, k) => s + xi * strategies[k].aggression, 0);
    const meanD = x.reduce((s, xi, k) => s + xi * strategies[k].damageRatio, 0);
    const pay = new Array(K).fill(0), cnt = new Array(K).fill(0);
    let total = 0, totalN = 0;
    for (let m = 0; m < matchesPerGen; m++) {
      const ks = Array.from({ length: N }, sample);
      const { final } = playMatch(ks.map((k) => strategies[k]));
      final.players.forEach((p, i) => {
        pay[ks[i]] += p.points; cnt[ks[i]]++; total += p.points; totalN++;
      });
    }
    const mean = total / totalN;
    history.push({ gen: g, meanA, meanD, meanPoints: mean, x: [...x] });
    if (g === gens) break;
    // Discrete replicator step x_k' = x_k * pi_k / pi_bar, then uniform mutation.
    const pi = pay.map((s, k) => (cnt[k] ? s / cnt[k] : mean));
    const norm = x.reduce((s, xi, k) => s + xi * pi[k], 0);
    x = x.map((xi, k) => (1 - mu) * (xi * pi[k]) / norm + mu / K);
  }
  save({ grid: G, strategies, history });
} else if (mode === "snapshot") {
  // Positions of one seeded match at selected rounds, for the arena figure.
  const rounds = (opts.rounds ?? "5,30").split(",").map(Number);
  const strategies = Array.from({ length: N }, randomStrategy);
  let state = createInitialMatch(lobby(strategies), config, num("matchSeed", 3));
  const frames: unknown[] = [];
  while (!state.finished && state.round < Math.max(...rounds)) {
    state = stepRound(state, config);
    if (rounds.includes(state.round)) {
      frames.push({
        round: state.round,
        radius: state.mapRadius,
        players: state.players.map((p) => ({
          x: p.x, y: p.y, prevX: p.prevX, prevY: p.prevY, hp: p.hp, alive: p.alive,
          action: p.lastAction, a: p.strategy.aggression, d: p.strategy.damageRatio,
        })),
        combat: state.combatLines,
      });
    }
  }
  save({ frames });
} else {
  console.error("unknown mode", mode);
  process.exit(1);
}
