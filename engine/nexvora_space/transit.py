"""Deterministic synthetic transit generation and Astropy BLS search."""
import numpy as np
try:
    from astropy.timeseries import BoxLeastSquares
except ImportError:  # Browser Pyodide can use the NumPy-only fallback below.
    BoxLeastSquares = None

def inject(time_d, period_d=3.0, duration_d=.12, depth_ppm=800, noise_ppm=500, seed=42, dropout=0., downlink_period_d=None, downlink_duration_d=0.):
    t=np.asarray(time_d,dtype=float); rng=np.random.default_rng(seed)
    phase=((t+.37)%period_d)
    y=np.ones_like(t); y[np.minimum(phase,period_d-phase)<duration_d/2]-=depth_ppm*1e-6
    y += rng.normal(0,noise_ppm*1e-6,len(t)); keep=rng.random(len(t))>=dropout
    if downlink_period_d and downlink_duration_d>0: keep &= ((t%downlink_period_d)>=downlink_duration_d)
    return t[keep], y[keep]

def search(time_d, flux, min_period_d=.8, max_period_d=8., samples=2500, durations_d=(.06,.12,.2), backend="auto"):
    t=np.asarray(time_d,dtype=float); y=np.asarray(flux,dtype=float)
    if len(t)<30 or len(t)!=len(y) or np.any(np.diff(t)<=0): raise ValueError("need >=30 paired samples with strictly increasing times")
    periods=np.linspace(min_period_d,max_period_d,samples)
    if backend not in ("auto","astropy","numpy"): raise ValueError("backend must be auto, astropy or numpy")
    if backend=="astropy" and BoxLeastSquares is None: raise RuntimeError("Astropy BLS unavailable in this runtime")
    if BoxLeastSquares is not None and backend!="numpy":
        result=BoxLeastSquares(t,y).power(periods,np.asarray(durations_d),objective="likelihood")
        i=int(np.argmax(result.power))
        return {"period_d":float(result.period[i]),"epoch_d":float(result.transit_time[i]),"duration_d":float(result.duration[i]),"depth_ppm":float(result.depth[i]*1e6),"snr":float(result.depth_snr[i]),"power":float(result.power[i]),"backend":"astropy","periodogram":{"period_d":np.asarray(result.period).tolist(),"power":np.asarray(result.power).tolist()}}
    # Binned, uniform-weight box search: a portable fallback for Pyodide. For
    # each trial, circular moving-window sums find the strongest phase box.
    best=None; bins=max(64,min(512,int(np.sqrt(len(t))*3))); period_power=[]
    for p in periods:
        ph=((t-t[0]+p/2)%p)/p
        ids=np.minimum((ph*bins).astype(int),bins-1)
        count=np.bincount(ids,minlength=bins); sums=np.bincount(ids,weights=y,minlength=bins)
        local_best=0.
        for dur in durations_d:
            width=max(1,min(bins-1,int(round(float(dur)/p*bins))))
            cs=np.r_[0,np.cumsum(np.tile(count,2))]; sy=np.r_[0,np.cumsum(np.tile(sums,2))]
            nn=cs[width:width+bins]-cs[:bins]; yy=sy[width:width+bins]-sy[:bins]
            valid=nn>0; mean=np.divide(yy,nn,out=np.zeros_like(yy),where=valid)
            depth=float(np.mean(y)-mean[valid].min()) if np.any(valid) else 0.
            start=int(np.argmin(np.where(valid,mean,np.inf))) if np.any(valid) else 0
            snr=depth*np.sqrt(float(nn[start]))/(float(np.std(y))+1e-15)
            score=depth*depth*float(nn[start])
            local_best=max(local_best,score)
            if best is None or score>best[0]: best=(score,float(p),float(dur),start,depth,snr)
        period_power.append(local_best)
    _,p,dur,start,depth,snr=best
    return {"period_d":p,"epoch_d":float(t[0]+p*(start+0.5)/bins),"duration_d":dur,"depth_ppm":depth*1e6,"snr":snr,"power":float(best[0]),"backend":"numpy_binned_fallback","periodogram":{"period_d":periods.tolist(),"power":period_power}}
