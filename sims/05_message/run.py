import json
from pathlib import Path
import numpy as np
import yaml
from qiskit_aer import AerSimulator
from bb84.protocol import (random_arr, encode, measure, run_circuit, sift, estimate_qber)
from bb84.eavesdrop import (eavesdropping)
from bb84.channel import (drift_angles, apply_rotation)
from bb84.error_correction import (cascade_error_correction, privacy_amplification, final_key_length)
from bb84.message import (text_to_bits, bits_to_text, encript_decript)
from bb84.compensation import (compensation_angles)

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results" / HERE.name


def main():
    cfg = yaml.safe_load((HERE / "config.yaml").read_text())
    rng = np.random.default_rng(cfg["seed"])
    sim = AerSimulator(method=cfg["sim_method"])
    n = cfg["n_bits"]

    a_bits, a_bases = random_arr(n, rng), random_arr(n, rng)
    b_bases = random_arr(n, rng)

    e_basis = random_arr(n, rng)
    e_inter = rng.random(n) < cfg["eve_fraction"]

    alphas = drift_angles(n, rng, cfg["offset_deg"], cfg["jitter_deg"], cfg["walk_deg"])
    betas = drift_angles(n, rng, cfg["offset_deg"], cfg["jitter_deg"], cfg["walk_deg"])

    qc = encode(a_bits, a_bases)
    qc = eavesdropping(qc, e_basis, e_inter)
    qc = apply_rotation(qc, alphas, betas)
    if cfg["compensate"]:
        a_hat, b_hat = compensation_angles(alphas, betas, cfg["block_size"], cfg["n_ref"], sim, rng)
        qc = apply_rotation(qc, a_hat, b_hat, inverse=True)
    qc = measure(qc, b_bases)
    b_bits, eve_bits = run_circuit(qc, sim, rng)

    a_sift, b_sift, bases = sift(a_bits, b_bits, a_bases, b_bases)
    eve_bits = eve_bits[bases]
    qber, qber_z, qber_x, a_key, b_key, mask = estimate_qber(a_sift, b_sift, bases, cfg["sample_frac"], rng)
    detected = qber >= cfg["qber_threshold"]
    abandon = bool(detected)

    b_corr, leaked = cascade_error_correction(a_key, b_key, cfg["cascade_runs"], rng, int(0.73//cfg["qber_threshold"]))
    m = final_key_length(len(b_corr), qber, leaked)
    if m > 0:
        a_key, b_key, Toep = privacy_amplification(a_key, b_corr, m, rng)
    else:
        abandon = True

    eve_error = 1
    if len(eve_bits) > 0 and not abandon:
        eve_bits = (Toep @ eve_bits[mask]) % 2
        eve_error = np.sum(eve_bits != b_key) / len(eve_bits)

    a_msg_bits = text_to_bits(cfg["message"])
    b_msg = ""
    e_msg = ""
    if not abandon:
        if len(a_msg_bits) <= len(a_key):
            cipher = encript_decript(a_msg_bits, a_key)
            if len(cipher) <= len(b_key): 
                b_msg = bits_to_text(encript_decript(cipher, b_key))
            if len(cipher) <= len(eve_bits):
                e_msg = bits_to_text(encript_decript(cipher, eve_bits))
        else:
            print("Keys are too short.")

    summary = {
        "n_bits": n,
        "sifted": len(b_sift),
        "qber": float(qber),
        "qber_z": float(qber_z),
        "qber_x": float(qber_x),
        "eve_detected": bool(detected),
        "eve_error": eve_error,
        "keys_match": bool(np.array_equal(a_key, b_key)),
        "received_message": b_msg,
        "messages_match": cfg["message"] == b_msg,
        "eve_message": e_msg,
        "abandon": abandon
    }
    print(json.dumps(summary, indent=2))

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()