"""Quantize float weights to integers."""

import numpy as np


def quantize_weights(weights, n):
    return np.round(weights * (1 << int(n))).astype(np.int32)
