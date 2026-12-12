import numpy as np
from scipy.linalg import toeplitz

def cascade_error_correction(a_bits, b_bits, runs, rng, k):
    b_new = b_bits.copy()
    leaked = 0
    for p in range(runs):
        perm = rng.permutation(len(a_bits))
        for start in range(0, len(perm), k):
            idx = perm[start:start + k]
            leaked += 1
            if a_bits[idx].sum() % 2 != b_new[idx].sum() % 2:
                pos, l = find_error(a_bits, b_new, idx)
                b_new[pos] ^= 1
                leaked += l
        k *= 2
    return b_new, leaked

def find_error(a_bits, b_bits, idx):
    leaked = 0
    while len(idx) > 1:
        half = len(idx) // 2
        left = idx[:half]
        leaked += 1
        if a_bits[left].sum() % 2 != b_bits[left].sum() % 2:
            idx = left
        else:
            idx = idx[half:]
    return idx[0], leaked

def privacy_amplification(a_key, b_key, m, rng):
    n = len(a_key)
    bits = rng.integers(0, 2, size=n + m - 1)
    T = toeplitz(bits[:m], bits[m - 1:])
    return (T @ a_key) % 2, (T @ b_key) % 2, T

def binary_entropy(q):
    if q <= 0 or q >= 1:
        return 0.0
    return -q * np.log2(q) - (1 - q) * np.log2(1 - q)

def final_key_length(n, qber, leaked, margin=20):
    m = int(np.floor(n * (1 - binary_entropy(qber)) - leaked - margin))
    return max(m, 0)