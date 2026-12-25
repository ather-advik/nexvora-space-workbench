"""Cross-check the NEXVORA BLS backends on checksum-pinned Kepler Q1 data.

Raw FITS files are cached under the ignored ``work/`` directory and are never
committed. Results are period estimates against catalog values, not discoveries.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from nexvora_space.transit import search  # noqa: E402

MANIFEST = ROOT / "research" / "real_kepler_q1_targets.json"
CACHE = ROOT / "work" / "kepler_q1"
OUTPUT = ROOT / "research" / "results" / "real_kepler_q1_validation.csv"


def download_verified(target: dict[str, object]) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    name = Path(str(target["url"])).name
    path = CACHE / name
    if not path.exists():
        request = urllib.request.Request(
            str(target["url"]),
            headers={"User-Agent": "NEXVORA reproducibility run/0.3"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            path.write_bytes(response.read())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != target["sha256"]:
        path.unlink(missing_ok=True)
        raise ValueError(f"SHA-256 mismatch for {name}: {digest}")
    return path


def clean_cadences(time: np.ndarray, flux: np.ndarray, quality: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Keep finite positive PDCSAP samples with the pipeline quality flag clear."""
    t = np.asarray(time, dtype=np.float64)
    f = np.asarray(flux, dtype=np.float64)
    q = np.asarray(quality)
    if t.ndim != 1 or f.shape != t.shape or q.shape != t.shape:
        raise ValueError("time, flux, and quality must be aligned one-dimensional arrays")
    keep = (q == 0) & np.isfinite(t) & np.isfinite(f) & (f > 0)
    t, f = t[keep], f[keep]
    order = np.argsort(t, kind="stable")
    t, f = t[order], f[order]
    if len(t) < 30 or np.any(np.diff(t) <= 0):
        raise ValueError("at least 30 distinct, increasing good cadences are required")
    return t - t[0], f


def normalize_flux(flux: np.ndarray, treatment: str) -> np.ndarray:
    """Normalize PDCSAP flux, optionally dividing by a 301-cadence median trend."""
    values = np.asarray(flux, dtype=np.float64)
    if values.ndim != 1 or len(values) < 31 or not np.isfinite(values).all() or np.any(values <= 0):
        raise ValueError("flux must be a finite positive one-dimensional series")
    values = values / np.median(values)
    if treatment == "median_normalized":
        return values
    if treatment != "rolling_median_301":
        raise ValueError(f"unsupported treatment: {treatment}")
    width = min(301, len(values) if len(values) % 2 else len(values) - 1)
    trend = median_filter(values, size=width, mode="nearest")
    detrended = values / trend
    return detrended / np.median(detrended)


def observe_target(target: dict[str, object]) -> list[dict[str, object]]:
    path = download_verified(target)
    with fits.open(path, memmap=False) as hdus:
        if int(hdus[0].header["KEPLERID"]) != int(target["kic"]):
            raise ValueError(f"target ID mismatch in {path.name}")
        table = hdus[1].data
        time, flux = clean_cadences(table["TIME"], table["PDCSAP_FLUX"], table["SAP_QUALITY"])
    rows: list[dict[str, object]] = []
    for treatment in ("median_normalized", "rolling_median_301"):
        normalized = normalize_flux(flux, treatment)
        for samples in (2500, 5000):
            for backend in ("astropy", "numpy"):
                result = search(
                    time,
                    normalized,
                    min_period_d=0.8,
                    max_period_d=8.0,
                    samples=samples,
                    durations_d=(0.06, 0.12, 0.2),
                    backend=backend,
                )
                catalog_period = float(target["catalog_period_d"])
                rows.append({
                    "kic": target["kic"],
                    "koi": target["koi"],
                    "catalog_disposition": target["disposition"],
                    "catalog_period_d": catalog_period,
                    "source_sha256": target["sha256"],
                    "good_cadences": len(time),
                    "baseline_d": float(time[-1]),
                    "flux_treatment": treatment,
                    "backend": backend,
                    "search_min_period_d": 0.8,
                    "search_max_period_d": 8.0,
                    "period_grid_samples": samples,
                    "recovered_period_d": result["period_d"],
                    "relative_catalog_period_error": abs(result["period_d"] / catalog_period - 1.0),
                    "depth_ppm": result["depth_ppm"],
                })
    return rows


def run() -> list[dict[str, object]]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows = [row for target in manifest["targets"] for row in observe_target(target)]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    for result in run():
        print(json.dumps(result, sort_keys=True))
