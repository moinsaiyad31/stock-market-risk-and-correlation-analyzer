"""
dsa_rolling.py
Data Structures & Algorithms module:
Implements O(1)-per-step sliding-window rolling mean, rolling variance/volatility,
and rolling covariance/correlation using collections.deque, and benchmarks
time complexity against naive O(n * k) window recomputation.
"""

from collections import deque
import time
import numpy as np
import pandas as pd


def rolling_volatility_deque(returns: np.ndarray, window: int = 21) -> np.ndarray:
    """
    Compute rolling sample standard deviation (annualized) in O(n) total time
    using a fixed-size deque and running sum / sum-of-squares.
    """
    n = len(returns)
    out = np.full(n, np.nan)
    q = deque()
    s = 0.0
    s2 = 0.0

    for i, x in enumerate(returns):
        q.append(x)
        s += x
        s2 += x * x
        if len(q) > window:
            old = q.popleft()
            s -= old
            s2 -= old * old
        if len(q) == window:
            mean = s / window
            var = max((s2 - window * mean * mean) / (window - 1), 0.0)
            out[i] = np.sqrt(var) * np.sqrt(252.0)
    return out


def rolling_correlation_deque(x: np.ndarray, y: np.ndarray, window: int = 63) -> np.ndarray:
    """
    Compute rolling Pearson correlation between two return series in O(n) total time
    using deques and five running sufficient statistics.
    """
    n = len(x)
    out = np.full(n, np.nan)
    qx, qy = deque(), deque()
    sx = sy = sxx = syy = sxy = 0.0

    for i in range(n):
        xi, yi = float(x[i]), float(y[i])
        qx.append(xi)
        qy.append(yi)
        sx += xi
        sy += yi
        sxx += xi * xi
        syy += yi * yi
        sxy += xi * yi

        if len(qx) > window:
            ox = qx.popleft()
            oy = qy.popleft()
            sx -= ox
            sy -= oy
            sxx -= ox * ox
            syy -= oy * oy
            sxy -= ox * oy

        if len(qx) == window:
            num = window * sxy - sx * sy
            den_x = max(window * sxx - sx * sx, 0.0)
            den_y = max(window * syy - sy * sy, 0.0)
            den = np.sqrt(den_x * den_y)
            out[i] = num / den if den > 1e-12 else 0.0
    return out


def rolling_volatility_naive(returns: np.ndarray, window: int = 21) -> np.ndarray:
    """Naive O(n * window) recomputation for complexity benchmarking."""
    n = len(returns)
    out = np.full(n, np.nan)
    for i in range(window - 1, n):
        slice_arr = returns[i - window + 1 : i + 1]
        mean = sum(slice_arr) / window
        var = sum((v - mean) ** 2 for v in slice_arr) / (window - 1)
        out[i] = np.sqrt(var) * np.sqrt(252.0)
    return out


def benchmark_dsa(n: int = 50000, window: int = 126) -> dict:
    rng = np.random.default_rng(42)
    arr = rng.normal(0.0005, 0.015, size=n)

    t0 = time.perf_counter()
    res_deque = rolling_volatility_deque(arr, window=window)
    t_deque = time.perf_counter() - t0

    t0 = time.perf_counter()
    res_naive = rolling_volatility_naive(arr, window=window)
    t_naive = time.perf_counter() - t0

    max_diff = float(np.nanmax(np.abs(res_deque - res_naive)))
    return {
        "n_points": n,
        "window": window,
        "deque_seconds": round(t_deque, 5),
        "naive_seconds": round(t_naive, 5),
        "speedup": round(t_naive / max(t_deque, 1e-9), 2),
        "max_abs_diff": max_diff,
    }


if __name__ == "__main__":
    bench = benchmark_dsa()
    print("DSA Rolling-Window Benchmark:", bench)
