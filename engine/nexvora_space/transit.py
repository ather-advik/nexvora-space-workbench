"""Deterministic synthetic transit generation and Astropy BLS search."""
import numpy as np
from astropy.timeseries import BoxLeastSquares

def inject(time_d, period_d=3.0, duration_d=.12, depth_ppm=800, noise_ppm=500, seed=42, dropout=0., downlink_period_d=None, downlink_duration_d=0.):
    t=np.asarray(time_d,dtype=float); rng=np.random.default_rng(seed)
    phase=((t+.37)%period_d)
    y=np.ones_like(t); y[np.minimum(phase,period_d-phase)<duration_d/2]-=depth_ppm*1e-6
    y += rng.normal(0,noise_ppm*1e-6,len(t)); keep=rng.random(len(t))>=dropout
    if downlink_period_d and downlink_duration_d>0: keep &= ((t%downlink_period_d)>=downlink_duration_d)
    return t[keep], y[keep]

def search(time_d, flux, min_period_d=.8, max_period_d=8., samples=2500, durations_d=(.06,.12,.2)):
    t=np.asarray(time_d,dtype=float); y=np.asarray(flux,dtype=float)
    if len(t)<30 or len(t)!=len(y) or np.any(np.diff(t)<=0): raise ValueError("need >=30 paired samples with strictly increasing times")
    periods=np.linspace(min_period_d,max_period_d,samples)
    result=BoxLeastSquares(t,y).power(periods,np.asarray(durations_d),objective="likelihood")
    i=int(np.argmax(result.power))
    return {"period_d":float(result.period[i]),"epoch_d":float(result.transit_time[i]),"duration_d":float(result.duration[i]),"depth_ppm":float(result.depth[i]*1e6),"snr":float(result.depth_snr[i]),"power":float(result.power[i])}
