import type { SimPlayer } from "../shared/types";

const CORNERS = [
  { name: "tortoise", a: 0, d: 0 },
  { name: "ostrich", a: 0, d: 1 },
  { name: "honey badger", a: 1, d: 0 },
  { name: "bee", a: 1, d: 1 },
];

interface StrategyChartProps {
  players: SimPlayer[];
}

export function StrategyChart({ players }: StrategyChartProps) {
  const width = 320;
  const height = 220;
  const padL = 44;
  const padR = 16;
  const padT = 18;
  const padB = 40;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const maxPoints = Math.max(1, ...players.map((p) => p.points));

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="strategy-chart"
      role="img"
      aria-label="Strategy space: damage ratio across, aggression down"
    >
      {/* Grid */}
      {[0, 0.5, 1].map((t) => {
        const x = padL + t * plotW;
        const y = padT + (1 - t) * plotH;
        return (
          <g key={t}>
            <line
              x1={x}
              y1={padT}
              x2={x}
              y2={padT + plotH}
              stroke="#1e293b"
              strokeWidth="1"
            />
            <line
              x1={padL}
              y1={y}
              x2={padL + plotW}
              y2={y}
              stroke="#1e293b"
              strokeWidth="1"
            />
          </g>
        );
      })}

      {/* Axes */}
      <line
        x1={padL}
        y1={padT + plotH}
        x2={padL + plotW}
        y2={padT + plotH}
        stroke="#475569"
      />
      <line
        x1={padL}
        y1={padT}
        x2={padL}
        y2={padT + plotH}
        stroke="#475569"
      />

      {/* Axis labels (same orientation as the "Four extreme strategies" slide:
          damage ratio across, aggression down) */}
      <text
        x={padL + plotW / 2}
        y={height - 6}
        textAnchor="middle"
        fill="#94a3b8"
        fontSize="10"
      >
        Damage ratio d (full defence → full offence)
      </text>
      <text
        x={10}
        y={padT + plotH / 2}
        textAnchor="middle"
        fill="#94a3b8"
        fontSize="10"
        transform={`rotate(90 10 ${padT + plotH / 2})`}
      >
        Aggression a (flee → fight)
      </text>
      {[0, 1].map((t) => (
        <g key={`ticks-${t}`} fill="#64748b" fontSize="9">
          <text x={padL + t * plotW} y={padT + plotH + 22} textAnchor="middle">
            {t}
          </text>
          <text x={padL - 15} y={padT + t * plotH + 3} textAnchor="end">
            {t}
          </text>
        </g>
      ))}

      {/* Corner names, matching the slide */}
      {CORNERS.map((c) => (
        <text
          key={c.name}
          x={padL + c.d * plotW + (c.d ? -16 : 16)}
          y={padT + c.a * plotH + (c.a ? -8 : 15)}
          textAnchor={c.d ? "end" : "start"}
          fill="#64748b"
          fontSize="9"
          fontStyle="italic"
        >
          {c.name}
        </text>
      ))}

      {/* Player bubbles */}
      {players.map((p) => {
        const cx = padL + p.strategy.damageRatio * plotW;
        const cy = padT + p.strategy.aggression * plotH;
        const r = 4 + (p.points / maxPoints) * 8;
        return (
          <g key={p.id}>
            <circle
              cx={cx}
              cy={cy}
              r={r}
              fill={p.color}
              fillOpacity={p.alive ? 0.85 : 0.35}
              stroke={p.alive ? "#f8fafc" : "#64748b"}
              strokeWidth="1"
            >
              <title>
                {`${p.name}: ${p.points.toFixed(1)} pts | Aggr ${Math.round(
                  p.strategy.aggression * 100
                )}% | Dmg ${Math.round(p.strategy.damageRatio * 100)}%`}
              </title>
            </circle>
          </g>
        );
      })}
    </svg>
  );
}
