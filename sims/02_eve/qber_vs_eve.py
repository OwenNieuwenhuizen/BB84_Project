"""Sweep Eve's intercept fraction and plot measured QBER against the abort threshold."""
# Used AI to write this script quickly to generate the plot for report based on my run sim.
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from qiskit_aer import AerSimulator

from bb84.protocol import random_arr, encode, measure, run_circuit, sift, estimate_qber
from bb84.eavesdrop import eavesdropping

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results" / HERE.name

FRACTIONS = np.linspace(0, 1, 11)   # Eve intercept fractions to test
N_SEEDS = 10                        # runs per fraction


def run_once(cfg, eve_fraction, rng, sim):
    """One full BB84 run up to QBER estimation; returns the sampled QBER."""
    n = cfg["n_bits"]
    a_bits, a_bases = random_arr(n, rng), random_arr(n, rng)
    b_bases = random_arr(n, rng)
    e_basis = random_arr(n, rng)
    e_inter = rng.random(n) < eve_fraction

    qc = encode(a_bits, a_bases)
    qc = eavesdropping(qc, e_basis, e_inter)
    qc = measure(qc, b_bases)
    b_bits, _ = run_circuit(qc, sim, rng)

    a_sift, b_sift, bases = sift(a_bits, b_bits, a_bases, b_bases)
    qber, *_ = estimate_qber(a_sift, b_sift, bases, cfg["sample_frac"], rng)
    return qber


def main():
    cfg = yaml.safe_load((HERE / "config.yaml").read_text())
    rng = np.random.default_rng(cfg["seed"])
    sim = AerSimulator(method=cfg["sim_method"])

    qbers = np.array([[run_once(cfg, f, rng, sim) for _ in range(N_SEEDS)]
                      for f in FRACTIONS])
    mean, std = qbers.mean(axis=1), qbers.std(axis=1)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(FRACTIONS, FRACTIONS / 4, color="#666666", linewidth=1.5,
            label="Theory: QBER = f/4")
    ax.errorbar(FRACTIONS, mean, yerr=std, fmt="o", color="#257de0",
                markersize=6, capsize=3, linewidth=1.5,
                label=f"Simulated (mean ± 1σ, {N_SEEDS} runs)")
    ax.axhline(cfg["qber_threshold"], color="#dc3c3d", linestyle="--",
               linewidth=1.5, label=f"Abort threshold ({cfg['qber_threshold']:.0%})")

    ax.set_xlabel("Eve intercept fraction f")
    ax.set_ylabel("QBER")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(0, max(0.3, (mean + std).max() * 1.1))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
    ax.grid(True, color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title(f"QBER vs Eve intercept fraction (n = {cfg['n_bits']} photons)")
    fig.tight_layout()

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "qber_vs_eve.png"
    fig.savefig(out, dpi=200)
    print(f"Saved {out}")
    for f, m, s in zip(FRACTIONS, mean, std):
        print(f"f = {f:.1f}: QBER = {m:.3f} ± {s:.3f}  (theory {f / 4:.3f})")


if __name__ == "__main__":
    main()