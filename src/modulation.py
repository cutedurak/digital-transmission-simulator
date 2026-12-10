"""Модуляция и демодуляция BPSK, QPSK, квадратных M-QAM."""
import numpy as np


SUPPORTED = ("BPSK", "QPSK", "16-QAM", "64-QAM")


def bits_per_symbol(modulation: str) -> int:
    return {"BPSK": 1, "QPSK": 2, "16-QAM": 4, "64-QAM": 6}[modulation]


def _gray_to_binary(gray: np.ndarray) -> np.ndarray:
    binary = gray.copy()
    shift = 1
    while True:
        part = gray >> shift
        if not np.any(part):
            break
        binary ^= part
        shift += 1
    return binary


def _binary_to_gray(binary: np.ndarray) -> np.ndarray:
    return binary ^ (binary >> 1)


def modulate(bits: np.ndarray, modulation: str) -> np.ndarray:
    """Преобразует массив битов (0/1) в комплексные символы."""
    bits = np.asarray(bits, dtype=np.uint8)
    k = bits_per_symbol(modulation)
    if bits.size % k:
        raise ValueError(f"Количество битов должно быть кратно {k} для {modulation}.")

    if modulation == "BPSK":
        return (1.0 - 2.0 * bits.astype(float)).astype(complex)

    m_side = 2 if modulation == "QPSK" else (4 if modulation == "16-QAM" else 8)
    axis_bits = int(np.log2(m_side))
    grouped = bits.reshape(-1, 2, axis_bits)

    levels = np.arange(m_side)
    gray = _binary_to_gray(levels)
    # Gray word -> соответствующий натуральный индекс уровня.
    lookup = np.empty(m_side, dtype=int)
    lookup[gray] = levels

    def axis_values(bit_groups):
        weights = 1 << np.arange(axis_bits - 1, -1, -1)
        gray_words = bit_groups @ weights
        indices = lookup[gray_words]
        return 2.0 * indices - (m_side - 1)

    i_values = axis_values(grouped[:, 0, :])
    q_values = axis_values(grouped[:, 1, :])
    norm = np.sqrt(2.0 * (m_side**2 - 1) / 3.0)
    return (i_values + 1j * q_values) / norm


def demodulate(symbols: np.ndarray, modulation: str) -> np.ndarray:
    """Жёсткое решение по ближайшей точке квадратного созвездия."""
    symbols = np.asarray(symbols, dtype=complex)

    if modulation == "BPSK":
        return (symbols.real < 0).astype(np.uint8)

    m_side = 2 if modulation == "QPSK" else (4 if modulation == "16-QAM" else 8)
    axis_bits = int(np.log2(m_side))
    norm = np.sqrt(2.0 * (m_side**2 - 1) / 3.0)
    levels = 2.0 * np.arange(m_side) - (m_side - 1)

    def decode_axis(values):
        scaled = values * norm
        indices = np.argmin(np.abs(scaled[:, None] - levels[None, :]), axis=1)
        gray_words = _binary_to_gray(indices)
        shifts = np.arange(axis_bits - 1, -1, -1)
        return ((gray_words[:, None] >> shifts) & 1).astype(np.uint8)

    i_bits = decode_axis(symbols.real)
    q_bits = decode_axis(symbols.imag)
    return np.stack((i_bits, q_bits), axis=1).reshape(-1)
