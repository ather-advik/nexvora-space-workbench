"""Lightweight mission studies with explicit idealizations."""
import numpy as np
from .orbit import MU_EARTH

def power_eclipse(orbit_radius_m, panel_w, load_w, eclipse_fraction, duration_s=86400., step_s=30.):
    if orbit_radius_m<=0 or panel_w<0 or load_w<0 or not 0<=eclipse_fraction<=1 or step_s<=0: raise ValueError("invalid physical parameter")
    t=np.arange(0,duration_s,step_s); orbital_period=2*np.pi*np.sqrt(orbit_radius_m**3/MU_EARTH); phase=t%orbital_period
    sun=phase>=eclipse_fraction*orbital_period; energy=np.cumsum((panel_w*sun-load_w)*step_s)/3600
    return {"time_s":t,"sunlit":sun,"battery_wh":energy,"minimum_wh":float(energy.min()),"idealized":True}

def monte_carlo_transfer(n=10000, seed=7, altitude_sigma_m=1000.):
    rng=np.random.default_rng(seed); h1=rng.normal(400e3,altitude_sigma_m,n); h2=rng.normal(800e3,altitude_sigma_m,n)
    r1=6_378_137+np.maximum(h1,1); r2=6_378_137+np.maximum(h2,1); a=(r1+r2)/2
    dv=np.abs(np.sqrt(MU_EARTH*(2/r1-1/a))-np.sqrt(MU_EARTH/r1))+np.abs(np.sqrt(MU_EARTH/r2)-np.sqrt(MU_EARTH*(2/r2-1/a)))
    return {"n":n,"seed":seed,"mean_dv_m_s":float(dv.mean()),"std_dv_m_s":float(dv.std(ddof=1)),"p05_m_s":float(np.quantile(dv,.05)),"p95_m_s":float(np.quantile(dv,.95))}
