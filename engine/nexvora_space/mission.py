"""Lightweight mission studies with explicit idealizations."""
import numpy as np
from .orbit import MU_EARTH, R_EARTH

def power_eclipse(orbit_radius_m, panel_w, load_w, eclipse_fraction, duration_s=86400., step_s=30.):
    if orbit_radius_m<=0 or panel_w<0 or load_w<0 or not 0<=eclipse_fraction<=1 or step_s<=0: raise ValueError("invalid physical parameter")
    t=np.arange(0,duration_s,step_s); orbital_period=2*np.pi*np.sqrt(orbit_radius_m**3/MU_EARTH); phase=t%orbital_period
    sun=phase>=eclipse_fraction*orbital_period; energy=np.cumsum((panel_w*sun-load_w)*step_s)/3600
    return {"time_s":t,"sunlit":sun,"battery_wh":energy,"minimum_wh":float(energy.min()),"idealized":True}

def simulate_power_budget(orbit_radius_m,panel_peak_w,load_w,eclipse_fraction,battery_capacity_wh,initial_battery_wh,
                          panel_efficiency=.28,incidence_cosine=1.,duration_s=86400.,step_s=10.,
                          charge_efficiency=.95,discharge_efficiency=.95,max_charge_w=float("inf"),
                          max_discharge_w=float("inf")):
    """Circular-orbit bus energy ledger with conversion, rate and SOC limits.

    Panel power is generated only in sunlight. ``incidence_cosine`` is a fixed
    panel pointing projection. Battery charge/discharge losses and power limits
    are explicit; unmet load and curtailed generation are returned separately.
    """
    if min(orbit_radius_m,battery_capacity_wh,duration_s,step_s)<=0 or panel_peak_w<0 or load_w<0 or not 0<=eclipse_fraction<1 or not 0<panel_efficiency<=1 or not 0<=incidence_cosine<=1: raise ValueError("invalid power budget parameter")
    if not 0<charge_efficiency<=1 or not 0<discharge_efficiency<=1 or max_charge_w<=0 or max_discharge_w<=0: raise ValueError("battery efficiencies and charge/discharge power limits must be positive")
    if not 0<=initial_battery_wh<=battery_capacity_wh: raise ValueError("initial charge must be within battery capacity")
    t=np.arange(0,duration_s+step_s/2,step_s); orb=2*np.pi*np.sqrt(orbit_radius_m**3/MU_EARTH); phase=t%orb
    sun=(phase>=eclipse_fraction*orb).astype(float); generated=panel_peak_w*panel_efficiency*incidence_cosine*sun
    charge=np.empty(len(t)); unmet=np.zeros(len(t)); curtailed=np.zeros(len(t)); charge[0]=initial_battery_wh
    for k in range(1,len(t)):
        net=generated[k-1]-load_w
        if net>=0:
            energy_room=max(0.,battery_capacity_wh-charge[k-1])*3600/step_s
            accepted=min(net,max_charge_w,energy_room/charge_efficiency)
            charge[k]=charge[k-1]+accepted*charge_efficiency*step_s/3600
            curtailed[k]=net-accepted
        else:
            requested=-net
            energy_available=charge[k-1]*3600/step_s*discharge_efficiency
            served=min(requested,max_discharge_w,energy_available)
            charge[k]=charge[k-1]-served/discharge_efficiency*step_s/3600
            unmet[k]=requested-served
    return {"time_s":t,"sunlit":sun.astype(bool),"generated_w":generated,"load_w":np.full(len(t),load_w),"battery_wh":charge,"unmet_load_w":unmet,"curtailed_w":curtailed,"minimum_battery_wh":float(charge.min()),"energy_neutral":bool(np.sum((generated-load_w)*step_s)>=0),"classification":"simulated","assumptions":["circular orbit","fixed panel incidence","bounded charge/discharge power","charge/discharge efficiencies specified","constant bus load"]}


def circular_eclipse_fraction(orbit_radius_m,planet_radius_m=R_EARTH,beta_angle_rad=0.):
    """Fraction of a circular orbit in cylindrical-body eclipse (spherical body).

    ``beta_angle_rad`` is the signed angle between Sun direction and orbital
    plane; eclipse is absent when the projected shadow misses the body.
    Atmospheric penumbra, solar angular size and spacecraft dimensions are not
    modelled. Returns a fraction in [0, 1/2].
    """
    if orbit_radius_m<=planet_radius_m or planet_radius_m<=0 or abs(beta_angle_rad)>np.pi/2: raise ValueError("orbit must lie outside body and |beta| <= pi/2")
    ratio=planet_radius_m/orbit_radius_m
    if abs(np.sin(beta_angle_rad))>=ratio: return 0.0
    arg=np.sqrt(1-ratio*ratio)/np.cos(beta_angle_rad)
    return float(np.arccos(np.clip(arg,-1.,1.))/np.pi)


def simulate_geometric_power_budget(orbit_radius_m,panel_peak_w,load_w,battery_capacity_wh,initial_battery_wh,
                                    beta_angle_rad=0.,planet_radius_m=R_EARTH,**kwargs):
    """Power simulation using a geometric spherical-body eclipse fraction."""
    fraction=circular_eclipse_fraction(orbit_radius_m,planet_radius_m,beta_angle_rad)
    out=simulate_power_budget(orbit_radius_m,panel_peak_w,load_w,fraction,battery_capacity_wh,initial_battery_wh,**kwargs)
    out["eclipse_fraction"]=fraction; out["beta_angle_rad"]=float(beta_angle_rad)
    out["eclipse_model"]="spherical-body cylindrical shadow for circular orbit"
    return out


EARTH_J2=1.08262668e-3


def propagate_orbit_j2(initial_position_m,initial_velocity_m_s,duration_s,dt_s,mu=MU_EARTH,
                       body_radius_m=R_EARTH,j2=EARTH_J2):
    """RK4 Cowell propagation with central gravity and optional zonal J2.

    State and outputs are SI; axes are inertial with z along the body's spin
    axis. This first-order perturbation omits drag, third bodies, SRP and tides.
    """
    r0=np.asarray(initial_position_m,float); v0=np.asarray(initial_velocity_m_s,float)
    if r0.shape!=(3,) or v0.shape!=(3,) or np.any(~np.isfinite(r0)) or np.any(~np.isfinite(v0)): raise ValueError("position and velocity must be finite 3-vectors")
    if np.linalg.norm(r0)<=body_radius_m or min(duration_s,dt_s,mu,body_radius_m)<=0 or j2<0: raise ValueError("invalid orbit propagation parameters")
    times=np.arange(0.,duration_s,dt_s)
    if len(times)==0 or times[-1] < duration_s: times=np.r_[times,duration_s]
    state=np.r_[r0,v0]; states=np.empty((len(times),6)); states[0]=state
    def deriv(s):
        r=s[:3]; v=s[3:]; rn=np.linalg.norm(r); central=-mu*r/rn**3
        z2r2=(r[2]/rn)**2
        factor=1.5*j2*mu*body_radius_m**2/rn**5
        perturb=factor*np.array([r[0]*(5*z2r2-1),r[1]*(5*z2r2-1),r[2]*(5*z2r2-3)])
        return np.r_[v,central+perturb]
    for i in range(1,len(times)):
        h=times[i]-times[i-1]; k1=deriv(state); k2=deriv(state+h*k1/2); k3=deriv(state+h*k2/2); k4=deriv(state+h*k3)
        state=state+h*(k1+2*k2+2*k3+k4)/6; states[i]=state
    return {"time_s":times,"position_m":states[:,:3],"velocity_m_s":states[:,3:],"j2":j2,
            "classification":"simulated","model":"Cowell RK4 point-mass gravity plus first-order axisymmetric J2"}

def monte_carlo_transfer(n=10000, seed=7, altitude_sigma_m=1000.):
    rng=np.random.default_rng(seed); h1=rng.normal(400e3,altitude_sigma_m,n); h2=rng.normal(800e3,altitude_sigma_m,n)
    r1=6_378_137+np.maximum(h1,1); r2=6_378_137+np.maximum(h2,1); a=(r1+r2)/2
    dv=np.abs(np.sqrt(MU_EARTH*(2/r1-1/a))-np.sqrt(MU_EARTH/r1))+np.abs(np.sqrt(MU_EARTH/r2)-np.sqrt(MU_EARTH*(2/r2-1/a)))
    return {"n":n,"seed":seed,"mean_dv_m_s":float(dv.mean()),"std_dv_m_s":float(dv.std(ddof=1)),"p05_m_s":float(np.quantile(dv,.05)),"p95_m_s":float(np.quantile(dv,.95))}
