"""Численное моделирование и теоретическая оценка вероятности битовой ошибки."""
import math
import numpy as np
from .modulation import bits_per_symbol, modulate, demodulate, SUPPORTED
from .channel import add_awgn


def theoretical_ber(modulation: str, ebn0_db: float) -> float:
    """Теоретическая BER в AWGN; для квадратной Gray-QAM используется приближение."""
    gamma = 10.0 ** (float(ebn0_db) / 10.0)
    q = lambda x: 0.5 * math.erfc(x / math.sqrt(2.0))
    if modulation in ("BPSK", "QPSK"):
        return 0.5 * math.erfc(math.sqrt(gamma))
    m = 16 if modulation == "16-QAM" else 64
    k = int(math.log2(m))
    return (4.0 / k) * (1.0 - 1.0 / math.sqrt(m)) * q(
        math.sqrt(3.0 * k / (m - 1.0) * gamma)
    )


def simulate_point(modulation: str, ebn0_db: float, n_bits: int = 120_000,
                   seed: int | None = None):
    k = bits_per_symbol(modulation)
    requested_bits = int(n_bits)
    n_bits = (requested_bits // k) * k
    if n_bits < k:
        raise ValueError(f"Число битов должно быть не меньше {k}.")
    rng = np.random.default_rng(seed)
    tx_bits = rng.integers(0, 2, n_bits, dtype=np.uint8)
    tx_symbols = modulate(tx_bits, modulation)
    rx_symbols = add_awgn(tx_symbols, ebn0_db, k, rng)
    rx_bits = demodulate(rx_symbols, modulation)
    errors = int(np.count_nonzero(tx_bits != rx_bits))
    ber = errors / n_bits
    return {"ber": ber, "errors": errors, "n_bits": n_bits,
            "tx_symbols": tx_symbols, "rx_symbols": rx_symbols}


def simulate_ber_curve(modulation: str, ebn0_values, n_bits: int = 120_000,
                       seed: int = 12345, progress_callback=None):
    results = []
    values = list(ebn0_values)
    for index, ebn0 in enumerate(values):
        # Разные, но детерминированные последовательности для разных точек.
        result = simulate_point(modulation, float(ebn0), n_bits, seed=seed + index)
        theory = theoretical_ber(modulation, float(ebn0))
        results.append((float(ebn0), result["ber"], result["errors"],
                        result["n_bits"], theory))
        if progress_callback:
            progress_callback(index + 1, len(values))
    return results


def simulate_all_curves(ebn0_values, n_bits=120_000, seed=12345, progress_callback=None):
    all_results = {}
    values = list(ebn0_values)
    total = len(SUPPORTED) * len(values)
    done = 0
    for mod_index, modulation in enumerate(SUPPORTED):
        rows = []
        for point_index, ebn0 in enumerate(values):
            point_seed = seed + mod_index * 100_000 + point_index
            result = simulate_point(modulation, float(ebn0), n_bits, seed=point_seed)
            rows.append((float(ebn0), result["ber"], result["errors"],
                         result["n_bits"], theoretical_ber(modulation, float(ebn0))))
            done += 1
            if progress_callback:
                progress_callback(done, total)
        all_results[modulation] = rows
    return all_results
