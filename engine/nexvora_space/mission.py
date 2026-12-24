"""Lightweight mission studies with explicit idealizations."""
import numpy as np
from .orbit import MU_EARTH

def power_eclipse(orbit_radius_m, panel_w, load_w, eclipse_fraction, duration_s=86400., step_s=30.):
    if orbit_radius_m<=0 or panel_w<0 or load_w<0 or not 0<=eclipse_fraction<=1 or step_s<=0: raise ValueError("invalid physical parameter")
    t=np.arange(0,duration_s,step_s); orbital_period=2*np.pi*np.sqrt(orbit_radius_m**3/MU_EARTH); phase=t%orbital_period
    sun=phase>=eclipse_fraction*orbital_period; energy=np.cumsum((panel_w*sun-load_w)*step_s)/3600
    return {"time_s":t,"sunlit":sun,"battery_wh":energy,"minimum_wh":float(energy.min()),"idealized":True}

def simulate_power_budget(orbit_radius_m,panel_peak_w,load_w,eclipse_fraction,battery_capacity_wh,initial_battery_wh,
                          panel_efficiency=.28,incidence_cosine=1.,duration_s=86400.,step_s=10.):
    """Circular-orbit bus energy ledger with panel conversion and battery clamps.

    Panel power is generated only in sunlight. Battery charging/discharging is
    lossless here; unmet load and curtailed generation are explicitly returned.
    ``incidence_cosine`` is a fixed array/pointing projection in [0, 1].
    """
    vals=(orbit_radius_m,panel_peak_w,battery_capacity_wh,duration_s,step_s)
    if min(vals)<=0 or load_w<0 or not 0<=eclipse_fraction<1 or not 0<panel_efficiency<=1 or not 0<=incidence_cosine<=1: raise ValueError("invalid power budget parameter")
    if not 0<=initial_battery_wh<=battery_capacity_wh: raise ValueError("initial charge must be within battery capacity")
    t=np.arange(0,duration_s+step_s/2,step_s); orb=2*np.pi*np.sqrt(orbit_radius_m**3/MU_EARTH); phase=t%orb
    sun=(phase>=eclipse_fraction*orb).astype(float); generated=panel_peak_w*panel_efficiency*incidence_cosine*sun
    charge=np.empty(len(t)); unmet=np.zeros(len(t)); curtailed=np.zeros(len(t)); charge[0]=initial_battery_wh
    for k in range(1,len(t)):
        delta=(generated[k-1]-load_w)*step_s/3600
        raw=charge[k-1]+delta; charge[k]=np.clip(raw,0,battery_capacity_wh)
        if raw<0: unmet[k]=-raw*3600/step_s
        elif raw>battery_capacity_wh: curtailed[k]=(raw-battery_capacity_wh)*3600/step_s
    return {"time_s":t,"sunlit":sun.astype(bool),"generated_w":generated,"load_w":np.full(len(t),load_w),"battery_wh":charge,"unmet_load_w":unmet,"curtailed_w":curtailed,"minimum_battery_wh":float(charge.min()),"energy_neutral":bool(np.sum((generated-load_w)*step_s)>=0),"classification":"simulated","assumptions":["circular orbit","fixed panel incidence","lossless battery","constant bus load"]}

def monte_carlo_transfer(n=10000, seed=7, altitude_sigma_m=1000.):
    rng=np.random.default_rng(seed); h1=rng.normal(400e3,altitude_sigma_m,n); h2=rng.normal(800e3,altitude_sigma_m,n)
    r1=6_378_137+np.maximum(h1,1); r2=6_378_137+np.maximum(h2,1); a=(r1+r2)/2
    dv=np.abs(np.sqrt(MU_EARTH*(2/r1-1/a))-np.sqrt(MU_EARTH/r1))+np.abs(np.sqrt(MU_EARTH/r2)-np.sqrt(MU_EARTH*(2/r2-1/a)))
    return {"n":n,"seed":seed,"mean_dv_m_s":float(dv.mean()),"std_dv_m_s":float(dv.std(ddof=1)),"p05_m_s":float(np.quantile(dv,.05)),"p95_m_s":float(np.quantile(dv,.95))}
