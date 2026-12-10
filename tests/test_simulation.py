"""Автоматические проверки математического ядра симулятора версии 3.2."""
import unittest
import numpy as np

from src.modulation import SUPPORTED, bits_per_symbol, modulate, demodulate
from src.channel import add_awgn
from src.simulation import (
    simulate_point, simulate_ber_curve, simulate_all_curves,
    theoretical_ber, zero_error_upper_bound,
)


class ModulationTests(unittest.TestCase):
    def test_round_trip_without_noise(self):
        rng = np.random.default_rng(2026)
        for modulation in SUPPORTED:
            with self.subTest(modulation=modulation):
                k = bits_per_symbol(modulation)
                bits = rng.integers(0, 2, 6000 // k * k, dtype=np.uint8)
                recovered = demodulate(modulate(bits, modulation), modulation)
                np.testing.assert_array_equal(recovered, bits)

    def test_invalid_bit_count(self):
        with self.assertRaises(ValueError):
            modulate(np.array([0, 1, 0], dtype=np.uint8), "QPSK")


class ChannelTests(unittest.TestCase):
    def test_awgn_reproducibility(self):
        symbols = np.ones(1000, dtype=complex)
        a = add_awgn(symbols, 8.0, 2, np.random.default_rng(17))
        b = add_awgn(symbols, 8.0, 2, np.random.default_rng(17))
        np.testing.assert_array_equal(a, b)

    def test_awgn_quadrature_variance(self):
        # При Es=1, QPSK (k=2), Eb/N0=0 дБ: N0=1/2,
        # дисперсия каждой квадратуры равна N0/2=1/4.
        rng = np.random.default_rng(123)
        noise = add_awgn(np.zeros(400_000, dtype=complex), 0.0, 2, rng)
        self.assertAlmostEqual(float(np.var(noise.real)), 0.25, delta=0.004)
        self.assertAlmostEqual(float(np.var(noise.imag)), 0.25, delta=0.004)


class SimulationTests(unittest.TestCase):
    def test_same_seed_same_single_result(self):
        for modulation in SUPPORTED:
            with self.subTest(modulation=modulation):
                a = simulate_point(modulation, 7.0, 12_000, seed=12345)
                b = simulate_point(modulation, 7.0, 12_000, seed=12345)
                self.assertEqual(a["errors"], b["errors"])
                np.testing.assert_array_equal(a["tx_symbols"], b["tx_symbols"])
                np.testing.assert_array_equal(a["rx_symbols"], b["rx_symbols"])

    def test_single_and_curve_use_same_seed_mapping(self):
        for modulation in SUPPORTED:
            point = simulate_point(modulation, 6.0, 12_000, seed=99)
            curve = simulate_ber_curve(modulation, [6.0], 12_000, seed=99)
            self.assertEqual(point["errors"], curve[0][2])
            self.assertEqual(point["n_bits"], curve[0][3])

    def test_single_and_comparison_use_same_seed_mapping(self):
        for modulation in SUPPORTED:
            point = simulate_point(modulation, 6.0, 12_000, seed=99)
            comparison = simulate_all_curves([6.0], 12_000, seed=99)
            self.assertEqual(point["errors"], comparison[modulation][0][2])

    def test_zero_error_upper_bound(self):
        bound = zero_error_upper_bound(1000, 0.95)
        self.assertGreater(bound, 0.0)
        self.assertLess(bound, 0.003)
        self.assertAlmostEqual(bound, 1.0 - 0.05 ** (1.0 / 1000), places=14)

    def test_invalid_confidence_and_sample_size(self):
        with self.assertRaises(ValueError):
            zero_error_upper_bound(0)
        with self.assertRaises(ValueError):
            zero_error_upper_bound(100, 1.0)

    def test_theoretical_ber_is_finite_and_bounded(self):
        for modulation in SUPPORTED:
            value = theoretical_ber(modulation, 5.0)
            self.assertTrue(np.isfinite(value))
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 0.5)


if __name__ == "__main__":
    unittest.main()
