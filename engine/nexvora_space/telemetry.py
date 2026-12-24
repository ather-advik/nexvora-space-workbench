"""Small, lossless telemetry tools and transparent threshold anomaly flags."""
import zlib
import numpy as np

def compress_lossless(values):
    a=np.asarray(values,dtype='<f8'); raw=a.tobytes(); packed=zlib.compress(raw,level=9)
    restored=np.frombuffer(zlib.decompress(packed),dtype='<f8').copy()
    if not np.array_equal(a,restored): raise RuntimeError("lossless round-trip failed")
    return {"raw_bytes":len(raw),"compressed_bytes":len(packed),"ratio":len(raw)/max(1,len(packed)),"restored":restored}

def robust_anomalies(values, threshold=6.0):
    x=np.asarray(values,float); med=np.median(x); mad=np.median(np.abs(x-med)); scale=1.4826*mad
    if scale==0: return np.flatnonzero(x!=med)
    return np.flatnonzero(np.abs(x-med)/scale>threshold)

def simulate_sensor_actuator(n=1000,seed=9,noise_std=.02,fault_at=None):
    rng=np.random.default_rng(seed); command=np.sin(np.arange(n)*.025); measured=command+rng.normal(0,noise_std,n)
    if fault_at is not None and 0<=fault_at<n: measured[fault_at:]+=0.5
    return command,measured
