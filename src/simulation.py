"""Численное моделирование и теоретическая оценка вероятности битовой ошибки."""
import math
import numpy as np
from .modulation import bits_per_symbol, modulate, demodulate, SUPPORTED
from .channel import add_awgn


def _derive_point_seed(seed: int | None, modulation: str, ebn0_db: float):
    """Формирует стабильный Seed отдельной точки, общий для всех режимов запуска.

    Один и тот же базовый Seed, вид модуляции и Eb/N0 всегда дают одну
    последовательность битов и шума независимо от способа запуска расчёта.
    """
    if seed is None:
        return None
    seed = int(seed)
    if seed < 0:
        raise ValueError("Seed не может быть отрицательным.")
    if modulation not in SUPPORTED:
        raise ValueError(f"Неподдерживаемая модуляция: {modulation}")
    # Квантование Eb/N0 до 1e-6 дБ исключает нестабильность от float-представления.
    ebn0_key = int(round(float(ebn0_db) * 1_000_000))
    mod_index = SUPPORTED.index(modulation)
    return int(np.random.SeedSequence(
        [seed, mod_index, ebn0_key & 0xFFFFFFFF, (ebn0_key >> 32) & 0xFFFFFFFF]
    ).generate_state(1, dtype=np.uint32)[0])


def zero_error_upper_bound(n_bits: int, confidence: float = 0.95) -> float:
    """Точная односторонняя биномиальная верхняя граница BER при 0 ошибках."""
    n_bits = int(n_bits)
    confidence = float(confidence)
    if n_bits <= 0:
        raise ValueError("Количество битов должно быть положительным.")
    if not 0.0 < confidence < 1.0:
        raise ValueError("Уровень доверия должен находиться между 0 и 1.")
    return 1.0 - (1.0 - confidence) ** (1.0 / n_bits)


def theoretical_ber(modulation: str, ebn0_db: float) -> float:
    """Теоретическая BER в AWGN; для квадратной Gray-QAM используется приближение."""
    if modulation not in SUPPORTED:
        raise ValueError(f"Неподдерживаемая модуляция: {modulation}")
    if not math.isfinite(float(ebn0_db)):
        raise ValueError("Eb/N0 должно быть конечным числом.")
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
    if modulation not in SUPPORTED:
        raise ValueError(f"Неподдерживаемая модуляция: {modulation}")
    if not math.isfinite(float(ebn0_db)):
        raise ValueError("Eb/N0 должно быть конечным числом.")
    k = bits_per_symbol(modulation)
    requested_bits = int(n_bits)
    if requested_bits <= 0:
        raise ValueError("Количество битов должно быть положительным.")
    n_bits = (requested_bits // k) * k
    if n_bits < k:
        raise ValueError(f"Число битов должно быть не меньше {k}.")
    point_seed = _derive_point_seed(seed, modulation, ebn0_db)
    rng = np.random.default_rng(point_seed)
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
        # Seed выводится из базового Seed, модуляции и Eb/N0 внутри simulate_point.
        result = simulate_point(modulation, float(ebn0), n_bits, seed=seed)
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
    for modulation in SUPPORTED:
        rows = []
        for ebn0 in values:
            # Те же аргументы дают тот же результат, что и одиночный/одномодуляционный запуск.
            result = simulate_point(modulation, float(ebn0), n_bits, seed=seed)
            rows.append((float(ebn0), result["ber"], result["errors"],
                         result["n_bits"], theoretical_ber(modulation, float(ebn0))))
            done += 1
            if progress_callback:
                progress_callback(done, total)
        all_results[modulation] = rows
    return all_results
