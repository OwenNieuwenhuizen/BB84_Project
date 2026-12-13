import numpy as np
from qiskit import QuantumCircuit

def drift_angles(n, rng, offset_deg=0.0, jitter_deg=0.0, walk_deg=0.0):
    walk = np.cumsum(rng.normal(0, np.deg2rad(walk_deg), n))
    jitter = rng.normal(0, np.deg2rad(jitter_deg), n)
    return np.deg2rad(offset_deg) + walk + jitter

def apply_rotation(qc, alphas, betas, inverse=False):
    for n in range(len(alphas)):
        if inverse:
            qc.rz(-2 * betas[n], n)
            qc.ry(-2 * alphas[n], n)
        else:
            qc.ry(2*alphas[n], n)
            qc.rz(2*betas[n], n)
    qc.barrier()
    return qc