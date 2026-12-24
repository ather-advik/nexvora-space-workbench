"""Kepler light curves and a weighted box least-squares search."""
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares
from scipy.ndimage import median_filter


DURATIONS = np.array([0.065, 0.105, 0.165])
PERIODS = 1 / np.arange(1 / 7.5, 1 / 0.65, 0.0013)[::-1]


def read_curve(path: Path):
    with fits.open(path, memmap=False) as hdus:
        table = hdus[1].data
        t, y, dy = [np.asarray(table[key], dtype=float)
                    for key in ("TIME", "PDCSAP_FLUX", "PDCSAP_FLUX_ERR")]
        use = (table["SAP_QUALITY"] == 0) & np.isfinite(t) & np.isfinite(y)
        use &= np.isfinite(dy) & (dy > 0)
    t, y, dy = t[use], y[use], dy[use]
    if len(t) < 300:
        raise ValueError("at least 300 quality-zero cadences are required")
    order = np.argsort(t)
    t, y, dy = t[order], y[order], dy[order]
    if np.any(np.diff(t) <= 0):
        raise ValueError("cadence times must be distinct")
    return t - t[0], y / np.median(y), dy / np.median(y)


def flatten(time, flux):
    """Divide by a running median separately on either side of each gap."""
    if len(time) != len(flux) or len(time) < 20:
        raise ValueError("need at least 20 paired time and flux samples")
    cut = np.flatnonzero(np.diff(time) > 0.25) + 1
    trend = np.concatenate([median_filter(segment, size=73, mode="nearest")
                            for segment in np.split(flux, cut)])
    if np.any(trend <= 0):
        raise ValueError("median trend must be positive")
    return flux / trend


def phase(time, period, epoch):
    return (time - epoch + period / 2) % period - period / 2


def simulate(base, rng, white_ppm, injection):
    t, raw, err = base
    white = white_ppm * 1e-6
    y = raw + rng.normal(0, white, len(t))
    if injection:
        p, epoch, dur, depth = injection
        distance = np.abs(phase(t, p, epoch))
        # Trapezoid with 20% ingress and egress on each side.
        y = y - depth * np.clip((dur / 2 - distance) / (0.2 * dur), 0, 1)
    return flatten(t, y), np.hypot(err, white)


def search(time, flux, sigma):
    model = BoxLeastSquares(time, flux, dy=sigma)
    trial = model.power(PERIODS, DURATIONS, oversample=8, objective="likelihood")
    i = int(np.argmax(trial.power))
    p, duration, epoch = trial.period[i], trial.duration[i], trial.transit_time[i]
    stats = model.compute_stats(p, duration, epoch)
    inside = np.abs(phase(time, p, epoch)) < duration / 2
    odd, odd_err = stats["depth_odd"]
    even, even_err = stats["depth_even"]
    denom = np.hypot(odd_err, even_err)
    contrast = abs(odd - even) / denom if np.isfinite(denom) and denom > 0 else 0.0
    non_alias = abs(1 / trial.period - 1 / p) > 2 / np.ptp(time)
    second = float(np.max(trial.power[non_alias], initial=0))
    result = {
        "period_d": float(p), "epoch_d": float(epoch), "duration_d": float(duration),
        "depth_ppm": float(trial.depth[i] * 1e6),
        "depth_se_ppm": float(trial.depth_err[i] * 1e6),
        "score": float(trial.depth_snr[i]),
        "odd_even_sigma": float(contrast),
        "transits": int(np.count_nonzero(stats["per_transit_count"])),
        "in_transit_count": int(inside.sum()),
        "distinct_peak_ratio": float(trial.power[i] / max(second, 1e-12)),
    }
    return result, trial
