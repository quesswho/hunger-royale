"""Seminar-slide versions of the report figures (deck palette and fonts).

Usage: python3 experiments/slide_figures.py <fonts_dir> <out_dir>
"""
import glob
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap, to_rgb

FONTS, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
for f in ("Inter.ttf", "Oswald.ttf"):
    fm.fontManager.addfont(str(FONTS / f))
RES = Path(__file__).resolve().parent / "results"

PAPER, INK, BODY, MUTED, GRID = "#F4F1EA", "#14171F", "#4A4F5C", "#9C968A", "#DDD6C8"
FIGHT, FLEE = "#F0602A", "#2F7BEA"
NIGHT, NIGHT_LINE = "#10131C", "#2A3142"
HEAT = LinearSegmentedColormap.from_list("heat", ["#F7EBDD", "#FFC7A6", "#FF8A57", "#E2521C", "#8E2A0B"])
AGG = LinearSegmentedColormap.from_list("agg", [FLEE, "#B9A9C9", FIGHT])
PX = 100  # 1 inch = 100 slide pixels; saved at 2x

plt.rcParams.update({
    "font.family": "Inter", "font.size": 19, "axes.labelsize": 19,
    "xtick.labelsize": 17, "ytick.labelsize": 17,
    "axes.edgecolor": MUTED, "axes.labelcolor": BODY, "xtick.color": BODY, "ytick.color": BODY,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 1.2,
    "xtick.major.size": 0, "ytick.major.size": 0, "xtick.major.pad": 8, "ytick.major.pad": 8,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1, "axes.axisbelow": True,
    "lines.linewidth": 3.2, "lines.solid_capstyle": "round", "legend.frameon": False,
})


def load(name):
    return json.load(open(RES / name))["data"]


def fig(w, h, bg=PAPER):
    f = plt.figure(figsize=(w / PX, h / PX), facecolor=bg)
    return f


def save(f, name, bg=PAPER):
    f.savefig(OUT / name, dpi=200, facecolor=bg)
    plt.close(f)


def encounters():
    f = fig(1060, 600)
    ax = f.add_axes([0.1, 0.16, 0.86, 0.8], facecolor=PAPER)
    for n, color, lw in [("noshrink", MUTED, 2.6), ("base", INK, 3.6)]:
        pr = [r for r in load(f"encounters_{n}.json")["perRound"] if r["matches"] >= 300 and r["round"] <= 110]
        ax.plot([r["round"] for r in pr], [100 * r["engagedPerAlive"] for r in pr], color=color, lw=lw)
    ax.axvline(35.5, color=FIGHT, lw=1.6, ls=(0, (4, 4)))
    ax.plot([35], [79.4], "o", ms=13, color=FIGHT, mec=PAPER, mew=3, zorder=5)
    ax.set_xlim(0, 110); ax.set_ylim(0, 90)
    ax.set_xlabel("round"); ax.set_ylabel("players in an encounter (%)")
    ax.grid(axis="x", visible=False)
    save(f, "encounters.png")


def landscape():
    cells = [c for p in sorted(glob.glob(str(RES / "landscape_*.json"))) for c in json.load(open(p))["data"]]
    P = np.zeros((11, 11))
    for c in cells:
        P[round(c["a"] * 10), round(c["d"] * 10)] = c["points"]
    f = fig(760, 700)
    ax = f.add_axes([0.15, 0.14, 0.8, 0.82], facecolor=PAPER)
    ax.imshow(P, origin="lower", cmap=HEAT, extent=(-0.05, 1.05, -0.05, 1.05), aspect="auto")
    i, j = np.unravel_index(P.argmax(), P.shape)
    ax.plot(j / 10, i / 10, "o", ms=20, mfc="none", mec=INK, mew=3)
    ax.set_xlabel("damage ratio  d"); ax.set_ylabel("aggression  a")
    ax.set_xticks([0, 0.5, 1]); ax.set_yticks([0, 0.5, 1]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    save(f, "landscape.png")
    return P


def replicator():
    f = fig(1060, 600)
    ax = f.add_axes([0.1, 0.14, 0.5, 0.82], facecolor=PAPER)
    runs = [("rep_rho0.75.json", FIGHT, 3.2, "running is less safe (\u03c1 = 0.75)"),
            ("rep_base_s11.json", INK, 3.8, "base game"),
            ("rep_noshrink.json", MUTED, 3.0, "arena does not shrink"),
            ("rep_rho0.25.json", FLEE, 3.2, "running is very safe (\u03c1 = 0.25)")]
    for name, color, lw, label in runs:
        h = load(name)["history"]
        y = [r["meanA"] for r in h]
        ax.plot([r["gen"] for r in h], y, color=color, lw=lw, clip_on=False)
        ax.annotate(f"{y[-1]:.2f}  {label}", xy=(150, y[-1]), xytext=(14, 0), textcoords="offset points",
                    va="center", fontsize=16, color=color if color != MUTED else BODY,
                    fontweight="bold" if name.startswith("rep_base") else "normal", annotation_clip=False)
    h = load("rep_base_s11.json")["history"]
    yd = [r["meanD"] for r in h]
    ax.plot([r["gen"] for r in h], yd, color=INK, lw=2, ls=(0, (2, 3)), clip_on=False)
    ax.annotate(f"{yd[-1]:.2f}  average damage ratio (base)", xy=(150, yd[-1]), xytext=(14, 0),
                textcoords="offset points", va="center", fontsize=16, color=BODY, annotation_clip=False)
    ax.text(4, 0.95, "All runs start at 0.5: every strategy equally common", fontsize=15, color=BODY, va="top")
    ax.set_xlim(0, 150); ax.set_ylim(0, 1)
    ax.set_xlabel("generation"); ax.set_ylabel("average aggression in the population")
    ax.grid(axis="x", visible=False)
    save(f, "replicator.png")


def baseline():
    cb = np.linspace(1.0, 6.0, 600)
    f = fig(860, 560)
    ax = f.add_axes([0.12, 0.17, 0.84, 0.79], facecolor=PAPER)
    for rho, color, ls in [(0.75, FIGHT, "-"), (0.5, INK, "-")]:
        a = np.minimum(1.0, rho / ((1 - rho) * np.maximum(cb - 1, 1e-9)))
        ax.plot(cb, a, color=color, ls=ls, lw=3.6)
    ax.plot(cb, np.clip((2 - cb) / (1 + cb), 0, 1), color=FLEE, lw=3.2, ls=(0, (2, 3)))
    ax.set_xlim(1, 6); ax.set_ylim(0, 1.05)
    ax.set_xlabel("C / B   (cost of health ÷ value of damage)"); ax.set_ylabel("equilibrium value")
    ax.grid(axis="x", visible=False)
    save(f, "baseline.png")


def arena():
    frames = load("snapshot.json")["frames"]
    f = fig(1560, 760, NIGHT)
    for k, fr in enumerate(frames):
        ax = f.add_axes([0.02 + 0.5 * k, 0.02, 0.46, 0.96], facecolor=NIGHT)
        ax.add_patch(plt.Circle((0, 0), 100, fill=False, ls=(0, (3, 4)), ec="#4A5268", lw=1.6))
        ax.add_patch(plt.Circle((0, 0), fr["radius"], fc="#182034", ec="#7FB0FF", lw=2.4))
        for c in fr["combat"]:
            ax.plot([c["fromX"], c["toX"]], [c["fromY"], c["toY"]], color=FIGHT, lw=3, zorder=3)
        for p in fr["players"]:
            if not p["alive"]:
                ax.plot(p["x"], p["y"], marker="x", color="#6B7385", ms=9, mew=2.4, zorder=3)
                continue
            if p["action"] == "flee":
                ax.annotate("", xy=(p["x"], p["y"]), xytext=(p["prevX"], p["prevY"]),
                            arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.7", color=FLEE, lw=2.6), zorder=3)
            ax.scatter(p["x"], p["y"], s=460, color=AGG(p["a"]), ec=NIGHT, lw=2.5, zorder=4)
            ax.plot([p["x"] - 6, p["x"] - 6 + 12 * p["hp"]], [p["y"] + 9] * 2, color="#E9E4D8", lw=3.4,
                    solid_capstyle="butt", zorder=4)
        ax.set_xlim(-104, 104); ax.set_ylim(-104, 104); ax.set_aspect("equal"); ax.axis("off")
    save(f, "arena.png", NIGHT)


if __name__ == "__main__":
    encounters(); landscape(); replicator(); baseline(); arena()
    print("ok")
