import numpy as np
import pytest
from qiskit_aer import AerSimulator
from bb84.protocol import (random_arr, encode, measure,
                           run_circuit, sift, estimate_qber)
from bb84.eavesdrop import eavesdropping
from bb84.channel import(drift_angles, apply_rotation)

SIM_STAB = AerSimulator(method="stabilizer")
SIM_MPS = AerSimulator(method="matrix_product_state")
RNG = np.random.default_rng(2)

def run_protocol(n, sim, eve_fraction=0.0, offset_deg=0.0):
    """Full pipeline up to sifting; returns sifted keys."""
    a_bits, a_bases, b_bases = (random_arr(n, RNG) for _ in range(3))
    qc = encode(a_bits, a_bases)
    if eve_fraction > 0:
        intercept = RNG.random(n) < eve_fraction
        qc = eavesdropping(qc, random_arr(n, RNG), intercept)
    if offset_deg > 0:
        alphas = drift_angles(n, RNG, offset_deg=offset_deg)
        betas = drift_angles(n, RNG, offset_deg=offset_deg)
        qc = apply_rotation(qc, alphas, betas)
    qc = measure(qc, b_bases)
    b_bits, _ = run_circuit(qc, sim, RNG)
    return sift(a_bits, b_bits, a_bases, b_bases)


@pytest.mark.parametrize("bit, basis", [(0, 0), (1, 0), (0, 1), (1, 1)])
def test_encode_measure_same_basis(bit, basis):
    qc = measure(encode([bit], [basis]), [basis])
    b_bits, _ = run_circuit(qc, SIM_STAB, RNG)
    assert b_bits[0] == bit


def test_sift_keeps_only_matching_bases():
    a, b, _ = sift(np.array([1, 0, 1, 1]), np.array([1, 1, 1, 0]),
                np.array([0, 1, 1, 0]), np.array([0, 0, 1, 1]))
    assert list(a) == [1, 1] and list(b) == [1, 1]


def test_qber_counts_sample_only():
    a = np.zeros(100, dtype=int)
    b = a.copy()
    b[:10] = 1
    c = np.zeros(100, dtype=int)
    c[:50] = 1
    qber, qber_z, qber_x, a_rest, _ = estimate_qber(a, b, c, 1.0)
    assert qber == 0.1
    assert qber_z == 0
    assert qber_x == 0.2
    assert len(a_rest) == 0


def test_ideal_channel_has_zero_errors():
    a_key, b_key, _ = run_protocol(2000, sim=SIM_STAB)
    assert len(a_key) == pytest.approx(1000, rel=0.1)
    assert np.array_equal(a_key, b_key)


def test_full_intercept_gives_quarter_qber():
    a_key, b_key, _ = run_protocol(2000, sim=SIM_STAB, eve_fraction=1.0)
    assert np.mean(a_key != b_key) == pytest.approx(0.25, abs=0.05)

def test_polarization_drift_gives_sinsqrd_qber():
    a_key, b_key, bases = run_protocol(2000, sim=SIM_MPS, offset_deg=15)
    _, qber_z, qber_x,  _, _ = estimate_qber(a_key, b_key, bases, 1)
    assert qber_z == pytest.approx(0.067, abs=0.0335)
    assert qber_x == pytest.approx(0.125, abs=0.0625)