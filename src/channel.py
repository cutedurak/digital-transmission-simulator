"""Модель канала с аддитивным белым гауссовским шумом (AWGN)."""
import numpy as np


def add_awgn(symbols: np.ndarray, ebn0_db: float, bits_per_sym: int,
             rng: np.random.Generator | None = None) -> np.ndarray:
    """Добавляет комплексный AWGN для заданного Eb/N0.

    Предполагается нормированная средняя энергия символа Es=1.
    Тогда N0=Es/(k*Eb/N0), а дисперсия каждой квадратуры равна N0/2.
    """
    if rng is None:
        rng = np.random.default_rng()
    ebn0_linear = 10.0 ** (ebn0_db / 10.0)
    n0 = 1.0 / (bits_per_sym * ebn0_linear)
    sigma = np.sqrt(n0 / 2.0)
    noise = sigma * (rng.standard_normal(symbols.size) +
                     1j * rng.standard_normal(symbols.size))
    return symbols + noise
