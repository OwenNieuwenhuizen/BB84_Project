"""Draw small example circuits for the README. Run from the repo root."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import numpy as np
from qiskit import QuantumCircuit

from bb84.protocol import encode, measure
from bb84.eavesdrop import eavesdropping
from bb84.channel import apply_rotation

OUT = Path(__file__).resolve().parents[1] / "images"
OUT.mkdir(exist_ok=True)

BITS = [0, 1, 0, 1]        # one qubit per row of the encoding table
A_BASES = [0, 0, 1, 1]     # Z, Z, X, X
B_BASES = [0, 1, 1, 0]     # Z, X, X, Z


def save(qc, name):
    qc.draw("mpl").savefig(OUT / name, dpi=200, bbox_inches="tight")
    print(f"Saved images/{name}")


# 1. Ideal BB84: Alice encodes, Bob measures
qc = encode(BITS, A_BASES)
save(measure(qc, B_BASES), "circuit_bb84.png")

# 2. Intercept-resend: Eve measures every qubit in her own basis
qc = encode(BITS, A_BASES)
qc = eavesdropping(qc, [0, 1, 0, 1], [True] * 4)
save(measure(qc, B_BASES), "circuit_eve.png")

# 3. Polarization drift: fiber rotation between Alice and Bob (15° each axis)
angle = np.deg2rad([15, 15])
qc = encode([0, 0], [0, 1])
qc = apply_rotation(qc, angle, angle)
save(measure(qc, [0, 1]), "circuit_drift.png")

# 4. Compensation reference photons: |0> read in X, |+> read in Y
est = np.deg2rad([12, 12])                    # Bob's current estimate
qc = QuantumCircuit(2, 2)
qc.h(1)                                       # second reference is |+>
qc.barrier()
apply_rotation(qc, angle, angle)              # fiber
apply_rotation(qc, est, est, inverse=True)    # Bob's correction
qc.h(0)                                       # X-basis measurement
qc.sdg(1)
qc.h(1)                                       # Y-basis measurement
qc.measure([0, 1], [0, 1])
save(qc, "circuit_compensation.png")