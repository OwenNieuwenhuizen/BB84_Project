import json
from pathlib import Path
import numpy as np
import yaml
from qiskit_aer import AerSimulator
from bb84.protocol import (random_arr, encode, measure, run_circuit,
                           sift, estimate_qber)
from bb84.eavesdrop import (eavesdropping)

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results" / HERE.name


def main():
    cfg = yaml.safe_load((HERE / "config.yaml").read_text())
    rng = np.random.default_rng(cfg["seed"])
    sim = AerSimulator(method="stabilizer")
    n = cfg["n_bits"]

    a_bits, a_bases = random_arr(n, rng), random_arr(n, rng)
    b_bases = random_arr(n, rng)

    e_basis = random_arr(n, rng)
    e_inter = rng.random(n) < cfg["eve_fraction"]

    qc = encode(a_bits, a_bases)
    qc = eavesdropping(qc, e_basis, e_inter)
    qc = measure(qc, b_bases)
    b_bits, _ = run_circuit(qc, sim)

    a_key, b_key = sift(a_bits, b_bits, a_bases, b_bases)
    qber, a_key, b_key = estimate_qber(a_key, b_key, cfg["sample_frac"], rng)
    detected = qber >= cfg["qber_threshold"]

    summary = {
        "n_bits": n,
        "sifted": len(a_key),
        "qber": float(qber),
        "eve_detected": bool(detected),
        "keys_match": bool(np.array_equal(a_key, b_key)),
    }
    print(json.dumps(summary, indent=2))

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()