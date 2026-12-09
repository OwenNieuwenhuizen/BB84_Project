import numpy as np
from qiskit import QuantumCircuit

def random_arr(n_qubits, rng):
    return rng.integers(0, 2, size=n_qubits)

def encode(bits, basis):
    length = len(bits)
    qc = QuantumCircuit(length, length)
    for n in range(length) :
        if bits[n] == 0:
            if basis[n] == 1:
                qc.h(n)
        else:
            qc.x(n)
            if basis[n] == 1:
                qc.h(n)
    qc.barrier()
    return qc

def measure(qc, basis):
    for n in range(len(basis)):
        if basis[n] == 1:
            qc.h(n)
        qc.measure(n, n)
    return qc

def run_circuit(qc, sim):
    parts = sim.run(qc, shots=1, memory=True).result().get_memory()[0].split()
    bob_bits = np.array([int(b) for b in parts[-1][::-1]])
    eve_bits = np.array([int(b) for b in parts[0][::-1]]) if len(parts) > 1 else None
    return bob_bits, eve_bits

# Important Note: While this does take in a_bits, it is just for the purpose of getting the
# sifted Alice bits after the non matching basis bits have been removed for comparison.
def sift(a_bits, b_bits, a_bases, b_bases):
    a_bits, b_bits = np.asarray(a_bits), np.asarray(b_bits)
    mask = np.asarray(a_bases) == np.asarray(b_bases)
    return a_bits[mask], b_bits[mask]

def estimate_qber(a_key, b_key, frac, rng):
    length = len(a_key)
    k = int(length*frac)
    indices = rng.choice(length, size=k, replace=False)
    a_comp = a_key[indices]
    b_comp = b_key[indices]
    mask = np.ones(length, dtype=bool)
    mask[indices] = False
    a_key = a_key[mask]
    b_key = b_key[mask]
    matches = np.sum(a_comp != b_comp)
    qber = matches/k
    return qber, a_key, b_key