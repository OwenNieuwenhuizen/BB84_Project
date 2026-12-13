import numpy as np
from qiskit import QuantumCircuit
from bb84.channel import apply_rotation
from bb84.protocol import run_circuit

def measure_residual(alpha, beta, a_hat, b_hat, n_ref, sim, rng):
    qc = QuantumCircuit(2 * n_ref, 2 * n_ref)
    for i in range(n_ref, 2 * n_ref):
        qc.h(i)
    full = lambda v: np.full(2 * n_ref, v)
    apply_rotation(qc, full(alpha), full(beta))
    apply_rotation(qc, full(a_hat), full(b_hat), inverse=True)
    for i in range(n_ref):
        qc.h(i)
    for i in range(n_ref, 2 * n_ref):
        qc.sdg(i)
        qc.h(i)
    qc.measure(range(2 * n_ref), range(2 * n_ref))
    bits, _ = run_circuit(qc, sim, rng)
    p_plus = 1 - bits[:n_ref].mean()
    p_plus_i = 1 - bits[n_ref:].mean()
    d_alpha = 0.5 * np.arcsin(np.clip(2 * p_plus - 1, -1, 1))
    d_beta = 0.5 * np.arcsin(np.clip(2 * p_plus_i - 1, -1, 1))
    return d_alpha, d_beta

def compensation_angles(alphas, betas, block_size, n_ref, sim, rng):
    n = len(alphas)
    a_hat = np.zeros(n)
    b_hat = np.zeros(n)
    est_a = 0.0
    est_b = 0.0
    for start in range(0, n, block_size):
        da, db = measure_residual(alphas[start], betas[start], est_a, est_b, n_ref, sim, rng)
        est_a += da
        est_b += db
        a_hat[start:start + block_size] = est_a
        b_hat[start:start + block_size] = est_b
    return a_hat, b_hat