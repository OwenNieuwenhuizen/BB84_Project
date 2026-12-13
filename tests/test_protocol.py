import numpy as np
import pytest
from qiskit_aer import AerSimulator
from bb84.protocol import (random_arr, encode, measure,
                           run_circuit, sift, estimate_qber)
from bb84.eavesdrop import eavesdropping
from bb84.channel import(drift_angles, apply_rotation)
from bb84.error_correction import(cascade_error_correction, final_key_length, privacy_amplification)
from bb84.compensation import(compensation_angles)
from bb84.message import(text_to_bits, bits_to_text, encript_decript)

SIM_STAB = AerSimulator(method="stabilizer")
SIM_MPS = AerSimulator(method="matrix_product_state")
RNG = np.random.default_rng(2)

def run_protocol(n, sim, eve_fraction=0.0, offset_deg=0.0, walk_deg=0.0, compensation=False, block_size=0, n_ref=0):
    a_bits, a_bases, b_bases = (random_arr(n, RNG) for _ in range(3))
    qc = encode(a_bits, a_bases)
    if eve_fraction > 0:
        intercept = RNG.random(n) < eve_fraction
        qc = eavesdropping(qc, random_arr(n, RNG), intercept)
    if offset_deg > 0 or walk_deg > 0:
        alphas = drift_angles(n, RNG, offset_deg=offset_deg, walk_deg=walk_deg)
        betas = drift_angles(n, RNG, offset_deg=offset_deg, walk_deg=walk_deg)
        qc = apply_rotation(qc, alphas, betas)
    if compensation:
        a_hat, b_hat = compensation_angles(alphas, betas, block_size, n_ref, sim, RNG)
        qc = apply_rotation(qc, a_hat, b_hat, inverse=True)
    qc = measure(qc, b_bases)
    b_bits, eve_bits = run_circuit(qc, sim, RNG)
    a_bits, b_bits, bases = sift(a_bits, b_bits, a_bases, b_bases)
    return a_bits, b_bits, bases, eve_bits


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
    qber, qber_z, qber_x, a_rest, _, _ = estimate_qber(a, b, c, 1.0)
    assert qber == 0.1
    assert qber_z == 0
    assert qber_x == 0.2
    assert len(a_rest) == 0


def test_ideal_channel_has_zero_errors():
    a_key, b_key, _, _ = run_protocol(2000, sim=SIM_STAB)
    assert len(a_key) == pytest.approx(1000, rel=0.1)
    assert np.array_equal(a_key, b_key)


def test_full_intercept_gives_quarter_qber():
    a_key, b_key, _, _ = run_protocol(2000, sim=SIM_STAB, eve_fraction=1.0)
    assert np.mean(a_key != b_key) == pytest.approx(0.25, abs=0.05)

def test_polarization_drift_gives_sinsqrd_qber():
    a_key, b_key, bases, _ = run_protocol(2000, sim=SIM_MPS, offset_deg=15)
    _, qber_z, qber_x,  _, _, _ = estimate_qber(a_key, b_key, bases, 1)
    assert qber_z == pytest.approx(0.067, abs=0.0335)
    assert qber_x == pytest.approx(0.125, abs=0.0625)

def test_error_correction_gives_matched():
    a_key, b_key, bases, eve_bits = run_protocol(2000, sim=SIM_MPS, eve_fraction=0.12, offset_deg=8)
    eve_bits = eve_bits[bases]
    qber, _, _,  _, _, mask = estimate_qber(a_key, b_key, bases, 1)
    qber_threshold = 0.11
    assert qber <= qber_threshold
    eve_bits = eve_bits[mask]
    b_corr, leaked = cascade_error_correction(a_key, b_key, 4, RNG, int(0.73//qber_threshold))
    m = final_key_length(len(b_corr), qber, leaked)
    assert m > 0
    if m > 0:
        a_key, b_key, Toep = privacy_amplification(a_key, b_corr, m, RNG)
    else:
        abandon = True
    eve_error = 1
    if len(eve_bits) > 0 and not abandon:
        eve_bits = (Toep @ eve_bits[mask]) % 2
        eve_error = np.sum(eve_bits != b_key) / len(eve_bits)
    assert eve_error > 0.45
    assert np.sum(a_key == b_key) == len(a_key)


def test_compensation_with_message():
    a_key, b_key, bases, _ = run_protocol(50000, sim=SIM_MPS, eve_fraction=0.2, offset_deg=8, walk_deg=0.1, compensation=True, block_size=200, n_ref=150)
    qber, _, _,  _, _, mask = estimate_qber(a_key, b_key, bases, 1)
    qber_threshold = 0.11
    assert qber <= qber_threshold
    b_corr, leaked = cascade_error_correction(a_key, b_key, 4, RNG, int(0.73//qber_threshold))
    m = final_key_length(len(b_corr), qber, leaked)
    assert m > 0
    if m > 0:
        a_key, b_key, Toep = privacy_amplification(a_key, b_corr, m, RNG)
        assert np.sum(a_key == b_key) == len(a_key)
        msg = "The quick brown fox jumps over the lazy dog. This is a test message for one time pad using the BB84 protocol for QKD."
        a_msg_bits = text_to_bits(msg)
        b_msg = ""
        if len(a_msg_bits) <= len(a_key):
            cipher = encript_decript(a_msg_bits, a_key)
            if len(cipher) <= len(b_key): 
                b_msg = bits_to_text(encript_decript(cipher, b_key))
        assert msg == b_msg