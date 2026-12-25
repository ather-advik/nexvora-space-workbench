"""Retrievable, cached Kepler LLC injection-recovery campaign.

The official STScI/MAST static archive is used directly. Raw FITS are retained
under research/data/kepler; results always distinguish archive observations
from injected signals and never fall back to synthetic light curves.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html.parser
import json
import math
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares
from scipy.ndimage import median_filter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from nexvora_space.transit import search as numpy_bls
CATALOG = ROOT / "research/data/q1_q17_dr25_confirmed_koi.csv"
CONTROL_CATALOG = ROOT / "research/data/q1_q17_dr25_false_positive_koi.csv"
ARCHIVE = "https://archive.stsci.edu/pub/kepler/lightcurves"
DATA = ROOT / "research/data/kepler"
RESULTS = ROOT / "REAL_DATA_RESULTS.csv"
SUMMARY = ROOT / "research/results/real_kepler_summary.json"
FAILURES = ROOT / "research/results/real_kepler_failures.csv"
PATTERNS = ("random", "periodic", "combined")


class _Links(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href.endswith("_llc.fits") and "/" not in href: self.links.append(href)


def _get(url: str, destination: Path | None = None, retries: int = 4) -> bytes | Path:
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "NEXVORA-Research/0.3 (public archive reproducibility)"})
            with urllib.request.urlopen(req, timeout=45) as response:
                if destination is None: return response.read()
                destination.parent.mkdir(parents=True, exist_ok=True)
                temp = destination.with_suffix(destination.suffix + ".part")
                with temp.open("wb") as out:
                    while chunk := response.read(1024 * 1024): out.write(chunk)
                temp.replace(destination)
                return destination
        except (OSError, urllib.error.URLError) as exc:
            last = exc
            if attempt + 1 < retries: time.sleep(min(2 ** attempt, 8))
    raise RuntimeError(f"download failed after {retries} attempts: {url}: {last}")


def _target_name(kepid: str) -> str:
    return f"{int(kepid):09d}"


def _list_files(kepid: str) -> tuple[str, list[str]]:
    padded = _target_name(kepid)
    url = f"{ARCHIVE}/{padded[:4]}/{padded}/"
    parser = _Links(); parser.feed(_get(url).decode("utf-8", "replace"))
    return url, sorted(parser.links)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""): digest.update(block)
    return digest.hexdigest()


def _fetch_segments(row: dict, minimum_span_d: float) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    base, names = _list_files(row["kepid"])
    if not names: raise RuntimeError(f"no public long-cadence LLC products for KIC {row['kepid']}")
    folder = DATA / _target_name(row["kepid"])
    segments: list[tuple[np.ndarray, np.ndarray]] = []; files = []
    for name in names:
        path = folder / name
        if not path.exists(): _get(base + name, path)
        try:
            with fits.open(path, memmap=True) as hdus:
                tab = hdus[1].data
                t = np.asarray(tab["TIME"], float)
                flux = np.asarray(tab["PDCSAP_FLUX"], float)
                quality = np.asarray(tab["SAP_QUALITY"], int)
                valid = np.isfinite(t) & np.isfinite(flux) & (flux > 0) & (quality == 0)
                t, flux = t[valid], flux[valid]
                if len(t) < 100: continue
                win = max(11, int(round(1.5 / np.median(np.diff(t)))))
                if win % 2 == 0: win += 1
                trend = median_filter(flux, size=min(win, len(flux) // 2 * 2 - 1), mode="nearest")
                y = flux / trend
                segments.append((t, y))
                files.append({"filename": name, "url": base + name, "sha256": _sha256(path),
                              "bytes": path.stat().st_size, "quarter": hdus[0].header.get("QUARTER"),
                              "valid_cadences": len(t), "time_start_bjd_minus_2454833": float(t.min()),
                              "time_stop_bjd_minus_2454833": float(t.max()), "classification": "archived_observation"})
        except (OSError, ValueError, KeyError) as exc:
            raise RuntimeError(f"invalid FITS {path}: {exc}") from exc
        if segments and segments[-1][0].max() - segments[0][0].min() >= minimum_span_d:
            break
    if not segments: raise RuntimeError(f"no usable quality-filtered PDCSAP cadences for KIC {row['kepid']}")
    t = np.concatenate([x[0] for x in segments]); y = np.concatenate([x[1] for x in segments])
    order = np.argsort(t); t, y = t[order], y[order]
    keep = np.r_[True, np.diff(t) > 0.001]
    t, y = t[keep], y[keep]
    if t[-1] - t[0] < minimum_span_d:
        raise RuntimeError(f"coverage {t[-1]-t[0]:.3f} d is below required {minimum_span_d:.3f} d")
    return t, y - 1.0, files


def _remove_catalog_transits(t: np.ndarray, y: np.ndarray, period: float, epoch: float, duration_h: float) -> np.ndarray:
    duration_d = duration_h / 24.0
    phase = np.abs((t - epoch + period / 2.0) % period - period / 2.0)
    mask = phase <= max(duration_d * 1.5, 0.04)
    if mask.sum() < 2: return y.copy()
    good = ~mask
    return np.interp(t, t[good], y[good])


def _apply_gap(t: np.ndarray, y: np.ndarray, pattern: str, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    random_keep = rng.random(len(t)) >= 0.10
    # Monthly 1.5 d windows approximate a structured downlink gap for this
    # sensitivity experiment; this is an imposed mask, not asserted flight log.
    periodic_keep = (t % 30.0) >= 1.5
    keep = {"random": random_keep, "periodic": periodic_keep,
            "combined": random_keep & periodic_keep}[pattern]
    return t[keep], y[keep]


def _bls(t: np.ndarray, y: np.ndarray, p_ref: float, duration_d: float, broad: bool = False) -> dict:
    if broad:
        pmin, pmax = 0.8, min(20.0, (t[-1] - t[0]) / 3.0)
    else:
        pmin, pmax = max(0.8, p_ref * 0.8), min(20.0, p_ref * 1.2)
    if pmax <= pmin: raise ValueError("insufficient baseline for prescribed period search")
    # Constant fractional period spacing avoids grossly different relative
    # resolution at short and long periods. At >=3.1 observed cycles, this
    # 2500-point grid is finer than the preregistered 1% recovery tolerance.
    periods = np.geomspace(pmin, pmax, 2500)
    durations = np.unique(np.clip(np.array([0.7, 1.0, 1.3]) * duration_d, 0.025, 0.3))
    result = BoxLeastSquares(t, y).power(periods, durations, objective="likelihood")
    i = int(np.argmax(result.power))
    period = float(result.period[i]); dur = float(result.duration[i]); depth = float(result.depth[i])
    epoch = float(result.transit_time[i])
    phase = np.abs((t - epoch + period / 2.0) % period - period / 2.0)
    n_in = max(1, int(np.count_nonzero(phase <= dur / 2.0)))
    sigma = 1.4826 * np.median(np.abs(y - np.median(y)))
    snr = float(abs(depth) * math.sqrt(n_in) / max(sigma, 1e-12))
    return {"period_d": period, "duration_d": dur, "depth_ppm": depth * 1e6, "snr_mad": snr,
            "power": float(result.power[i]), "epoch_d": epoch}


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if not n: return [float("nan"), float("nan")]
    p = k / n; den = 1 + z*z/n; center = (p + z*z/(2*n))/den
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return [center-half, center+half]


def _cluster_ci(rows: list[dict], key: str, seed: int) -> list[float]:
    groups: dict[str, list[float]] = {}
    for r in rows: groups.setdefault(str(r["kepid"]), []).append(float(r[key]))
    rates = np.array([np.mean(v) for v in groups.values()])
    rng = np.random.default_rng(seed)
    boot = np.mean(rng.choice(rates, size=(3000, len(rates)), replace=True), axis=1)
    return [float(np.quantile(boot, .025)), float(np.quantile(boot, .975))]


def _trial_plan(trial_i: int, target_count: int) -> tuple[int, str, float]:
    target_i=(trial_i//len(PATTERNS)) % target_count
    pattern=PATTERNS[trial_i % len(PATTERNS)]
    depth=float((500,1000,2000)[(trial_i//(len(PATTERNS)*target_count))%3])
    return target_i,pattern,depth


def _select_rows() -> tuple[list[dict], list[dict]]:
    with CATALOG.open(newline="", encoding="utf-8-sig") as f: confirmed = list(csv.DictReader(f))
    with CONTROL_CATALOG.open(newline="", encoding="utf-8-sig") as f: false_positive = list(csv.DictReader(f))
    positives=[]; controls=[]; pos_ids=set(); seen=set()
    for r in confirmed:
        try: p=float(r["koi_period"]); epoch=float(r["koi_time0bk"]); dur=float(r["koi_duration"])
        except (TypeError, ValueError): continue
        kid=r["kepid"]
        if not kid or kid in seen or not (0.8 <= p <= 20) or not (dur > 0): continue
        if r["koi_disposition"] == "CONFIRMED":
            seen.add(kid); pos_ids.add(kid); positives.append(r)
    seen.clear()
    for r in false_positive:
        try: p=float(r["koi_period"]); dur=float(r["koi_duration"])
        except (TypeError, ValueError): continue
        kid=r["kepid"]
        if not kid or kid in seen or kid in pos_ids or not (0.8 <= p <= 20) or not (dur > 0): continue
        seen.add(kid); controls.append(r)
    controls=[r for r in controls if r["kepid"] not in pos_ids]
    return positives, controls


def run(target_count: int = 30, trials: int = 1000, controls_count: int = 30) -> dict:
    if not 1 <= target_count <= 30 or trials < 1: raise ValueError("target_count must be 1..30 and trials positive")
    positives, controls = _select_rows()
    if len(positives) < target_count or len(controls) < controls_count:
        raise RuntimeError(f"catalog has {len(positives)} eligible positives and {len(controls)} eligible controls")
    cache: dict[str, dict] = {}; source_manifest=[]; failures=[]
    # Use one common query with deterministic catalog order; each selected target
    # must have at least three predicted events before it enters final scoring.
    for group, source in (("positive", positives[:target_count]), ("control", controls[:controls_count])):
        for source_i, r in enumerate(source):
            p=float(r["koi_period"]); duration=float(r["koi_duration"])/24.0
            try:
                t,y,files=_fetch_segments(r, 3.1*p)
                epoch=float(r["koi_time0bk"])
                baseline=_bls(t,y,p,duration,broad=True)
                numpy_baseline=numpy_bls(t,y,min_period_d=0.8,max_period_d=min(20.0,(t[-1]-t[0])/3.0),
                                         samples=600,durations_d=(max(.025,.7*duration),duration,min(.3,1.3*duration)),backend="numpy")
                numpy_baseline.pop("periodogram",None)
                clean=_remove_catalog_transits(t,y,p,epoch,float(r["koi_duration"])) if group == "positive" else y.copy()
                size = target_count if group=="positive" else controls_count
                development_count = min(10, max(1, size // 3))
                split="development" if source_i < development_count else "held_out"
                cache[r["kepid"]]={"row":r,"t":t,"y":clean,"baseline":baseline,"numpy_baseline":numpy_baseline,
                                    "group":group,"split":split,"files":files}
                source_manifest.append({"group":group,"kepid":r["kepid"],"koi_name":r["kepoi_name"],"reference_period_d":p,
                                        "astropy_baseline_bls":baseline,"numpy_binned_baseline_bls":numpy_baseline,
                                        "split":split,"files":files,"observed_time_span_d":float(t[-1]-t[0]),
                                        "valid_cadences":len(t),"catalog_transits_masked":group=="positive"})
            except Exception as exc:
                failures.append({"group":group,"kepid":r["kepid"],"error":str(exc)})
    FAILURES.parent.mkdir(parents=True,exist_ok=True)
    with FAILURES.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["group","kepid","error"]); w.writeheader(); w.writerows(failures)
    if len([x for x in cache.values() if x["group"]=="positive"]) < target_count:
        raise RuntimeError(f"only {len([x for x in cache.values() if x['group']=='positive'])}/{target_count} positive targets passed coverage; see failure log")
    if len([x for x in cache.values() if x["group"]=="control"]) < controls_count:
        raise RuntimeError(f"only {len([x for x in cache.values() if x['group']=='control'])}/{controls_count} controls passed coverage; see failure log")
    pos=[v for v in cache.values() if v["group"]=="positive"]
    ctl=[v for v in cache.values() if v["group"]=="control"]
    output=[]
    for trial_i in range(trials):
        target_i,pattern,depth=_trial_plan(trial_i,target_count)
        obj=pos[target_i]; r=obj["row"]
        seed=int.from_bytes(hashlib.sha256(f"{r['kepid']}|{pattern}|{trial_i}".encode()).digest()[:8],"big")
        p=float(r["koi_period"]); dur=float(r["koi_duration"])/24.0
        t,y=_apply_gap(obj["t"],obj["y"],pattern,seed)
        native_epoch=float(r["koi_time0bk"])
        phase_rng=np.random.default_rng(seed ^ 0x5A17)
        for _ in range(100):
            epoch=float(t[0]+phase_rng.uniform(0.0,p))
            phase_sep=abs((epoch-native_epoch+p/2.0)%p-p/2.0)
            if phase_sep >= 2.0*dur: break
        phase=(t-epoch+p/2)%p-p/2
        injected=y.copy(); injected[np.abs(phase)<dur/2] -= depth*1e-6
        # Blind full-band search: the published period is used only as the
        # reference label and transit duration prior, not to restrict the grid.
        found=_bls(t,injected,p,dur,broad=True)
        error=abs(found["period_d"]-p)/p
        recovered=error <= 0.01
        output.append({"record_type":"injection","group":"confirmed_target","split":obj["split"],"kepid":r["kepid"],"koi_name":r["kepoi_name"],
                       "reference_period_d":p,"injected_period_d":p,"injected_epoch_bjd_minus_2454833":epoch,
                       "injected_depth_ppm":depth,"duration_d":dur,
                       "noise_mad_ppm":float(1.4826*np.median(np.abs(y-np.median(y)))*1e6),"gap_pattern":pattern,
                       "seed":seed,"recovered":int(recovered),"period_error_fraction":error,"missed_or_wrong_period":int(not recovered),"false_positive":"",
                       "recovered_period_d":found["period_d"],"recovered_depth_ppm":found["depth_ppm"],"candidate_snr_mad":found["snr_mad"],
                       "backend":"astropy.timeseries.BoxLeastSquares","baseline_period_d":obj["baseline"]["period_d"],
                       "source_sha256":";".join(x["sha256"] for x in obj["files"]),"classification":"archived_observation_plus_injected_signal"})
    # Null controls are catalog false-positive targets with no injected transit.
    # A >=7 robust-MAD candidate threshold is fixed here before result aggregation.
    for i,obj in enumerate(ctl):
        r=obj["row"]; p=float(r["koi_period"]); dur=float(r["koi_duration"])/24.0
        for pattern in PATTERNS:
            seed=int.from_bytes(hashlib.sha256(f"control|{r['kepid']}|{pattern}".encode()).digest()[:8],"big")
            t,y=_apply_gap(obj["t"],obj["y"],pattern,seed)
            found=_bls(t,y,p,dur,broad=True)
            output.append({"record_type":"null_control","group":"false_positive_catalog_control","split":obj["split"],"kepid":r["kepid"],"koi_name":r["kepoi_name"],
                           "reference_period_d":p,"injected_period_d":"","injected_epoch_bjd_minus_2454833":"",
                           "injected_depth_ppm":0,"duration_d":dur,
                           "noise_mad_ppm":float(1.4826*np.median(np.abs(y-np.median(y)))*1e6),"gap_pattern":pattern,
                           "seed":seed,"recovered":"","period_error_fraction":"","missed_or_wrong_period":"","false_positive":int(found["snr_mad"]>=7.0),
                           "recovered_period_d":found["period_d"],"recovered_depth_ppm":found["depth_ppm"],"candidate_snr_mad":found["snr_mad"],
                           "backend":"astropy.timeseries.BoxLeastSquares","baseline_period_d":obj["baseline"]["period_d"],
                           "source_sha256":";".join(x["sha256"] for x in obj["files"]),"classification":"archived_negative_control_no_injection"})
    fields=list(output[0])
    with RESULTS.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(output)
    with FAILURES.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["group","kepid","error"]); w.writeheader(); w.writerows(failures)
    summary={"classification":"archived Kepler observations with controlled injected signals; controls are archived DR25 false-positive targets",
             "target_count":target_count,"unique_positive_targets":len(pos),"unique_control_targets":len(ctl),"injection_trials":trials,
             "null_control_runs":len(ctl)*len(PATTERNS),"recovery_tolerance_fraction":0.01,"control_candidate_snr_mad_threshold":7.0,
             "gap_definitions":{"random":"10% independent cadence removal","periodic":"remove t mod 30 d < 1.5 d","combined":"both masks"},
             "noise_model":"archived PDCSAP noise after per-file median detrending and catalog-transit masking; no Gaussian noise added",
             "period_method":"Blind Astropy BLS over 0.8-20 d constrained by at least three observed cycles, 2500 geometrically spaced trial periods; catalog period is not used to narrow injection searches",
             "baseline_comparison":"One raw-light-curve baseline per target compared against the existing NumPy binned BLS implementation; results are in source_manifest.",
             "catalog_source_sha256":hashlib.sha256(CATALOG.read_bytes()).hexdigest(),
             "control_catalog_source_sha256":hashlib.sha256(CONTROL_CATALOG.read_bytes()).hexdigest(),"source_manifest":source_manifest,
             "failures":failures,"trials_by_pattern":{},"false_positive_control_detection_by_pattern":{},"primary_held_out":{}}
    injections=[x for x in output if x["record_type"]=="injection"]
    summary["overall_recovery"]={"n":len(injections),"recovered":sum(x["recovered"] for x in injections),
                                 "fraction":sum(x["recovered"] for x in injections)/len(injections),
                                 "wilson95_trial_level":_wilson(sum(x["recovered"] for x in injections),len(injections))}
    summary["recovery_by_injected_depth_ppm"]={}
    for depth in (500.0,1000.0,2000.0):
        group=[x for x in injections if x["injected_depth_ppm"]==depth]
        recovered=sum(x["recovered"] for x in group)
        summary["recovery_by_injected_depth_ppm"][str(int(depth))]={"n":len(group),"recovered":recovered,
            "fraction":recovered/len(group),"wilson95_trial_level":_wilson(recovered,len(group)),
            "target_cluster_bootstrap95":_cluster_ci(group,"recovered",510+int(depth))}
    for pattern in PATTERNS:
        ir=[x for x in injections if x["gap_pattern"]==pattern]
        nr=[x for x in output if x["record_type"]=="null_control" and x["gap_pattern"]==pattern]
        k=sum(x["recovered"] for x in ir)
        summary["trials_by_pattern"][pattern]={"n":len(ir),"recovered":k,"recovery_fraction":k/len(ir),
                                                  "wilson95_trial_level":_wilson(k,len(ir)),
                                                  "target_cluster_bootstrap95":_cluster_ci(ir,"recovered",13+len(pattern))}
        alarms=sum(x["false_positive"] for x in nr)
        summary["false_positive_control_detection_by_pattern"][pattern]={"n":len(nr),"detections":alarms,"fraction":alarms/len(nr),
                                                       "wilson95":_wilson(alarms,len(nr)),
                                                       "target_cluster_bootstrap95":_cluster_ci(nr,"false_positive",31+len(pattern))}
        hold=[x for x in ir if x["split"]=="held_out"]
        hnull=[x for x in nr if x["split"]=="held_out"]
        hk=sum(x["recovered"] for x in hold); hn=sum(x["false_positive"] for x in hnull)
        summary["primary_held_out"][pattern]={"injection_trials":len(hold),"targets":len({x["kepid"] for x in hold}),
            "recovered":hk,"recovery_fraction":hk/len(hold) if hold else None,
            "target_cluster_bootstrap95":_cluster_ci(hold,"recovered",130+len(pattern)) if hold else None,
            "false_positive_controls":len(hnull),"control_detections":hn,"control_detection_fraction":hn/len(hnull) if hnull else None,
            "control_target_cluster_bootstrap95":_cluster_ci(hnull,"false_positive",230+len(pattern)) if hnull else None}
    SUMMARY.write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--targets",type=int,default=30,help="1, then 5, 10 or 30 targets")
    parser.add_argument("--trials",type=int,default=1000)
    parser.add_argument("--controls",type=int,default=30)
    parser.add_argument("--quiet",action="store_true",help="print only compact aggregate results")
    args=parser.parse_args()
    summary=run(args.targets,args.trials,args.controls)
    if args.quiet:
        print(json.dumps({k:summary[k] for k in ("target_count","unique_positive_targets","unique_control_targets","injection_trials","null_control_runs","trials_by_pattern","false_positive_control_detection_by_pattern","primary_held_out","failures")},indent=2))
    else: print(json.dumps(summary,indent=2))


if __name__ == "__main__": main()
