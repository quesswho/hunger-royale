"""Make the report figures from experiments/results/*.json.

Usage: python3 experiments/plots.py   (writes docs/figures/*.pdf)
"""
import glob
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "experiments" / "results"
FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, GREEN, TEXT2 = "#257de0", "#f47230", "#008a17", "#666666"
SEQ = LinearSegmentedColormap.from_list(
    "blue", ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.grid": False, "lines.linewidth": 2, "legend.frameon": False,
    "savefig.bbox": "tight", "font.family": "serif",
})


def load(name):
    return json.load(open(RES / name))


# --- Figure: analytical baseline -------------------------------------------
def baseline():
    cb = np.linspace(1.0, 6.0, 600)
    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    for rho, color, ls in [(0.5, BLUE, "-"), (0.75, BLUE, "--")]:
        a = np.minimum(1.0, rho / ((1 - rho) * np.maximum(cb - 1, 1e-9)))
        ax.plot(cb, a, color=color, ls=ls, label=rf"$a^*$, $\rho={rho}$")
    d = np.clip((2 - cb) / (1 + cb), 0, 1)
    ax.plot(cb, d, color=ORANGE, label=r"$d^*$ (when $a^*=1$)")
    ax.set_xlabel(r"cost of health relative to value of damage, $C/B$")
    ax.set_ylabel("equilibrium value")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=7.5)
    fig.savefig(FIG / "baseline.pdf")
    plt.close(fig)


# --- Figure: arena snapshots ------------------------------------------------
def arena():
    frames = load("snapshot.json")["data"]["frames"]
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.3), constrained_layout=True)
    for ax, fr in zip(axes, frames):
        ax.add_patch(plt.Circle((0, 0), 100, fill=False, ls="--", ec=TEXT2, lw=0.8))
        ax.add_patch(plt.Circle((0, 0), fr["radius"], fc="#eaf3fe", ec=BLUE, lw=1.5))
        for c in fr["combat"]:
            ax.plot([c["fromX"], c["toX"]], [c["fromY"], c["toY"]], color=ORANGE, lw=1.5, zorder=2)
        for p in fr["players"]:
            if not p["alive"]:
                ax.plot(p["x"], p["y"], marker="x", color=TEXT2, ms=5, mew=1, zorder=3)
                continue
            if p["action"] == "flee":
                ax.annotate("", xy=(p["x"], p["y"]), xytext=(p["prevX"], p["prevY"]),
                            arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.2), zorder=2)
            ax.scatter(p["x"], p["y"], s=46, c=[SEQ(0.15 + 0.85 * p["a"])], ec="white", lw=1, zorder=4)
            w = 9
            ax.plot([p["x"] - w / 2, p["x"] - w / 2 + w * p["hp"]], [p["y"] + 6] * 2, color="#191919", lw=2, zorder=4,
                    solid_capstyle="butt")
        ax.set_xlim(-104, 104); ax.set_ylim(-104, 104); ax.set_aspect("equal"); ax.axis("off")
        alive = sum(p["alive"] for p in fr["players"])
        ax.set_title(f"round {fr['round']}: $R={fr['radius']:.0f}$, {alive} alive")
    sm = plt.cm.ScalarMappable(cmap=SEQ, norm=plt.Normalize(0, 1))
    fig.colorbar(sm, ax=axes, shrink=0.6, label="aggression $a$")
    fig.savefig(FIG / "arena.pdf")
    plt.close(fig)


# --- Figure: payoff landscape vs random population --------------------------
def landscape():
    cells = [c for f in sorted(glob.glob(str(RES / "landscape_*.json"))) for c in json.load(open(f))["data"]]
    G = 11
    P, W = np.zeros((G, G)), np.zeros((G, G))
    for c in cells:
        i, j = round(c["a"] * (G - 1)), round(c["d"] * (G - 1))
        P[i, j], W[i, j] = c["points"], c["win"]
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.7), constrained_layout=True)
    for ax, M, title, fmt in [(axes[0], P, "mean final points", "{:.0f}"),
                              (axes[1], W * 100, "win probability (%)", "{:.0f}")]:
        im = ax.imshow(M, origin="lower", cmap=SEQ, extent=(-0.05, 1.05, -0.05, 1.05), aspect="auto")
        i, j = np.unravel_index(M.argmax(), M.shape)
        ax.plot(j / 10, i / 10, marker="o", ms=8, mfc="none", mec="white", mew=2)
        ax.set_xlabel("damage ratio $d$")
        ax.set_ylabel("aggression $a$")
        ax.set_title(title)
        fig.colorbar(im, ax=ax, shrink=0.85)
    fig.savefig(FIG / "landscape.pdf")
    plt.close(fig)
    return P, W


# --- Figure: encounter rate over time ---------------------------------------
def encounters():
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.4), constrained_layout=True)
    out = {}
    for name, label, color in [("base", r"shrinking arena ($\delta=2.2$)", BLUE),
                               ("noshrink", r"fixed arena ($\delta=0$)", ORANGE)]:
        d = load(f"encounters_{name}.json")["data"]
        pr = [r for r in d["perRound"] if r["matches"] >= 300]
        t = [r["round"] for r in pr]
        axes[0].plot(t, [r["engagedPerAlive"] for r in pr], color=color, label=label)
        axes[1].plot(t, [r["alive"] for r in pr], color=color, label=label)
        out[name] = d
    axes[0].set_ylabel("share of living players\nin an encounter")
    axes[1].set_ylabel("players alive")
    for ax in axes:
        ax.set_xlabel("round $t$")
    axes[0].axvline((100 - 22) / 2.2, color=TEXT2, lw=0.8, ls=":")
    axes[0].text((100 - 22) / 2.2 + 9, 0.7, r"$R(t)=R_{\min}$ from here", color=TEXT2, fontsize=8)
    axes[1].legend(loc="upper right")
    fig.savefig(FIG / "encounters.pdf")
    plt.close(fig)
    return out


# --- Figure: replicator dynamics --------------------------------------------
def replicator():
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.6), constrained_layout=True,
                             gridspec_kw={"width_ratios": [1.35, 1]})
    ax = axes[0]
    for name, color, label in [("rep_base_s11.json", BLUE, "base, run 1"),
                               ("rep_base_s12.json", BLUE, "base, run 2"),
                               ("rep_noshrink.json", ORANGE, r"fixed arena"),
                               ("rep_k1.json", GREEN, r"bounty $k=1$")]:
        h = load(name)["data"]["history"]
        g = [r["gen"] for r in h]
        ls = "--" if name.endswith("s12.json") else "-"
        ax.plot(g, [r["meanA"] for r in h], color=color, ls=ls, label=label)
        ax.plot(g, [r["meanD"] for r in h], color=color, ls=ls, lw=1.2, alpha=0.6)
    ax.set_xlabel("generation")
    ax.set_ylabel("population mean")
    ax.set_ylim(0, 1)
    ax.legend(loc="upper center", ncol=2, fontsize=7.5, bbox_to_anchor=(0.5, 1.02))

    D = load("rep_base_s11.json")["data"]
    G = D["grid"]
    X = np.array(D["history"][-1]["x"]).reshape(G, G) * 100
    ax = axes[1]
    ax.imshow(X, origin="lower", cmap=SEQ, extent=(-0.1, 1.1, -0.1, 1.1), vmin=0, vmax=X.max())
    for i in range(G):
        for j in range(G):
            if X[i, j] >= 1:
                ax.text(j / (G - 1), i / (G - 1), f"{X[i, j]:.0f}", ha="center", va="center",
                        color="white" if X[i, j] > 30 else "#191919", fontsize=8)
    ax.set_xlabel("damage ratio $d$")
    ax.set_ylabel("aggression $a$")
    ax.set_title("final population, base run 1 (%)")
    fig.savefig(FIG / "replicator.pdf")
    plt.close(fig)


def sensitivity_table():
    rows = [("Base (run 1)", "rep_base_s11.json"), ("Base (run 2)", "rep_base_s12.json"),
            (r"Fixed arena, $\delta=0$", "rep_noshrink.json"),
            (r"Flee protects more, $\rho=0.25$", "rep_rho0.25.json"), (r"Flee protects less, $\rho=0.75$", "rep_rho0.75.json"),
            (r"Low lethality, $\lambda=0.1$", "rep_lambda0.1.json"), (r"High lethality, $\lambda=0.5$", "rep_lambda0.5.json"),
            (r"Large bounty, $k=1$", "rep_k1.json"), (r"Small bounty, $k=4$", "rep_k4.json")]
    lines = []
    for label, f in rows:
        D = load(f)["data"]
        h = D["history"][-1]
        x = np.array(h["x"])
        k = int(x.argmax())
        s = D["strategies"][k]
        lines.append(f"{label} & {h['meanA']:.2f} & {h['meanD']:.2f} & "
                     f"$({s['aggression']:.1f},\\,{s['damageRatio']:.1f})$ & {100 * x[k]:.0f}\\% \\\\")
    (FIG / "sensitivity_rows.tex").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    baseline()
    arena()
    P, W = landscape()
    enc = encounters()
    replicator()
    sensitivity_table()
    for n, d in enc.items():
        L = np.array(d["lengths"])
        print(n, "stalemate share", d["stalemateShare"], "mean length", L.mean())
