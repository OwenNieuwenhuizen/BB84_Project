import numpy as np
import pytest
from qiskit_aer import AerSimulator
from bb84.protocol import (random_arr, encode, measure,
                           run_circuit, sift, estimate_qber)
from bb84.eavesdrop import eavesdropping

SIM = AerSimulator(method="stabilizer")


def run_protocol(n, seed, eve_fraction=0.0):
    """Full pipeline up to sifting; returns sifted keys."""
    rng = np.random.default_rng(seed)
    a_bits, a_bases, b_bases = (random_arr(n, rng) for _ in range(3))
    qc = encode(a_bits, a_bases)
    if eve_fraction > 0:
        intercept = rng.random(n) < eve_fraction
        qc = eavesdropping(qc, random_arr(n, rng), intercept)
    qc = measure(qc, b_bases)
    b_bits, _ = run_circuit(qc, SIM)
    return sift(a_bits, b_bits, a_bases, b_bases)


@pytest.mark.parametrize("bit, basis", [(0, 0), (1, 0), (0, 1), (1, 1)])
def test_encode_measure_same_basis(bit, basis):
    qc = measure(encode([bit], [basis]), [basis])
    b_bits, _ = run_circuit(qc, SIM)
    assert b_bits[0] == bit


def test_sift_keeps_only_matching_bases():
    a, b = sift(np.array([1, 0, 1, 1]), np.array([1, 1, 1, 0]),
                np.array([0, 1, 1, 0]), np.array([0, 0, 1, 1]))
    assert list(a) == [1, 1] and list(b) == [1, 1]


def test_qber_counts_sample_only():
    a = np.zeros(100, dtype=int)
    b = a.copy()
    b[:10] = 1
    rng = np.random.default_rng(0)
    qber, a_rest, _ = estimate_qber(a, b, 1.0, rng)
    assert qber == pytest.approx(0.10)
    assert len(a_rest) == 0


def test_ideal_channel_has_zero_errors():
    a_key, b_key = run_protocol(2000, seed=1)
    assert len(a_key) == pytest.approx(1000, rel=0.1)
    assert np.array_equal(a_key, b_key)


def test_full_intercept_gives_quarter_qber():
    a_key, b_key = run_protocol(2000, seed=2, eve_fraction=1.0)
    assert np.mean(a_key != b_key) == pytest.approx(0.25, abs=0.05)