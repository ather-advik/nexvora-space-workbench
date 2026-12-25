"""Reproducible validation and broad transit-sensitivity experiments."""
import csv,json,time
from pathlib import Path
import numpy as np
from .transit import inject,search
from .orbit import MU_EARTH,R_EARTH
from .mission import simulate_power_budget,monte_carlo_transfer,propagate_orbit_j2,EARTH_J2
from .adcs import simulate_attitude,step_excitation,chirp_excitation,prbs_excitation

def _wilson(k,n,z=1.959963984540054):
    p=k/n; den=1+z*z/n; center=(p+z*z/(2*n))/den; half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [float(center-half),float(center+half)]

def transit_gap_noise_sweep(seeds_per_cell=20,seed_base=42000,period_d=3.0,depth_ppm=800.,noise_levels=(250,500,1000),
                            random_dropout=.20,downlink_period_d=1.,downlink_duration_d=.12,period_tolerance_d=.1,period_samples=600):
    if seeds_per_cell<1 or period_samples<50: raise ValueError("seeds_per_cell >= 1 and period_samples >= 50 required")
    rows=[]; t=np.arange(0.,27.,.0204); start=time.perf_counter(); cell=0
    for noise in noise_levels:
      for pattern in ("random","periodic_downlink","combined"):
        fit_success=0; err=[]; depth_err=[]
        for j in range(seeds_per_cell):
          seed=seed_base+cell*seeds_per_cell+j; cell_drop=random_dropout if pattern in ("random","combined") else 0.
          dl_period=downlink_period_d if pattern in ("periodic_downlink","combined") else None
          dl_dur=downlink_duration_d if dl_period else 0.
          tt,yy=inject(t,period_d=period_d,duration_d=.12,depth_ppm=depth_ppm,noise_ppm=noise,seed=seed,dropout=cell_drop,downlink_period_d=dl_period,downlink_duration_d=dl_dur)
          fit=search(tt,yy,min_period_d=.7,max_period_d=6.,samples=period_samples,durations_d=(.06,.12,.2),backend="astropy")
          pe=abs(fit["period_d"]-period_d); de=fit["depth_ppm"]-depth_ppm; ok=pe<period_tolerance_d
          fit_success+=int(ok);err.append(pe);depth_err.append(de)
          rows.append({"noise_ppm":int(noise),"gap_pattern":pattern,"seed":seed,"retained_cadences":len(tt),"recovered_period_d":fit["period_d"],"period_abs_error_d":pe,"recovered_depth_ppm":fit["depth_ppm"],"depth_error_ppm":de,"snr":fit["snr"],"recovered":ok})
        row_subset=rows[-seeds_per_cell:]
        for r in row_subset:
          r["cell_recovery_fraction"]=fit_success/seeds_per_cell
          r["cell_recovery_wilson95_low"],r["cell_recovery_wilson95_high"]=_wilson(fit_success,seeds_per_cell)
          r["cell_mean_abs_period_error_d"]=float(np.mean(err));r["cell_sd_abs_period_error_d"]=float(np.std(err,ddof=1)) if seeds_per_cell>1 else 0.
          r["cell_mean_depth_bias_ppm"]=float(np.mean(depth_err))
        cell+=1
    return {"protocol":"synthetic box transit; white Gaussian noise; Astropy BLS likelihood grid","seed_base":seed_base,"seeds_per_cell":seeds_per_cell,"cells":len(noise_levels)*3,"trial_count":len(rows),"period_d":period_d,"depth_ppm":depth_ppm,"noise_levels_ppm":list(noise_levels),"random_dropout":random_dropout,"downlink_period_d":downlink_period_d,"downlink_duration_d":downlink_duration_d,"period_samples":period_samples,"period_tolerance_d":period_tolerance_d,"elapsed_s":time.perf_counter()-start,"rows":rows}

def export_transit_sweep(manifest,csv_path,json_path):
    Path(json_path).write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    rows=manifest["rows"]
    with open(csv_path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def attitude_reference_sweep(duration_s=20.,seed_count=30):
    """Compare the RK4 single-axis response with the analytical constant-torque solution."""
    rows=[]; tau=1e-4; I=.012
    for dt in (.2,.1,.05,.025):
      for seed in range(seed_count):
        phase=(seed+1)*.017; actual_tau=tau*(1+.05*np.sin(phase)); out=simulate_attitude(duration_s,dt,(I,.01,.008),initial_rate_rad_s=(0,0,0),kp_nm_rad=0,ki_nm_rad_s=0,kd_nm_s_rad=0,disturbance_nm=(actual_tau,0,0),gravity_gradient_enabled=False)
        exact_rate=actual_tau/I*duration_s; exact_angle=.5*actual_tau/I*duration_s**2
        err_rate=abs(out["omega_rad_s"][-1,0]-exact_rate); err_angle=abs(np.deg2rad(out["attitude_angle_deg"][-1])-exact_angle)
        rows.append({"dt_s":dt,"seed":seed,"torque_nm":actual_tau,"rate_abs_error_rad_s":float(err_rate),"angle_abs_error_rad":float(err_angle),"final_error_deg":out["final_error_deg"],"classification":"simulated numerical reference"})
    return {"protocol":"single-axis constant torque; exact rigid-body angular acceleration and rotation compared with RK4; varied dt and deterministic torque levels","duration_s":duration_s,"seed_count":seed_count,"rows":rows}

def actuator_identification_sweep(seed_count=30,seed_base=81000,noise_std=.03):
    """Known discrete first-order plant with independent holdout telemetry."""
    rows=[];dt=.05;n=1200;t=np.arange(n)*dt;split=int(.65*n);a0=.92;b0=.08
    for typ in ("step","chirp","prbs"):
      for j in range(seed_count):
        seed=seed_base+seed_count*({"step":0,"chirp":1,"prbs":2}[typ])+j
        if typ=="step":
            u=np.zeros(n)
            for start in (0.,12.,24.,36.): u[(t>=start+1)&(t<start+8)]=1.
        elif typ=="chirp": u=chirp_excitation(t,amplitude_deg=1.,f0_hz=.02,f1_hz=1.5)
        else: u=prbs_excitation(n,amplitude_deg=1.,seed=seed)
        rng=np.random.default_rng(seed);state=np.zeros(n)
        for k in range(1,n): state[k]=a0*state[k-1]+b0*u[k-1]
        y=state+rng.normal(0,noise_std,n)
        X=np.column_stack((y[:split-1],u[:split-1],np.ones(split-1)));coef=np.linalg.lstsq(X,y[1:split],rcond=None)[0]
        yp=coef[0]*y[split-1:-1]+coef[1]*u[split-1:-1]+coef[2];obs=y[split:]
        den=np.sum((obs-obs.mean())**2);r2=1-np.sum((obs-yp)**2)/den if den else 0
        rmse=float(np.sqrt(np.mean((np.diff(obs)/dt-np.diff(yp)/dt)**2)))
        rows.append({"excitation":typ,"seed":seed,"noise_std":noise_std,"identified_a":float(coef[0]),"identified_b":float(coef[1]),"bias":float(coef[2]),"holdout_r2":float(r2),"holdout_velocity_rmse_units_s":rmse,"training_samples":split,"holdout_samples":n-split,"true_a":a0,"true_b":b0,"classification":"synthetic actuator-identification dataset"})
    return {"protocol":"known first-order discrete actuator; step/chirp/PRBS inputs; first 65% train and final 35% contiguous holdout; seeded sensor noise","seed_base":seed_base,"seed_count_per_excitation":seed_count,"noise_std":noise_std,"dt_s":dt,"true_a":a0,"true_b":b0,"rows":rows}

def closed_loop_pid_sweep(seed_count=10,seed_base=83000,duration_s=20.):
    rows=[]; gains=((.002,.006),(.004,.012),(.008,.020))
    for kp,kd in gains:
      for j in range(seed_count):
        seed=seed_base+len(rows); rng=np.random.default_rng(seed)
        amp=rng.uniform(2e-5,1e-4);freq=rng.uniform(.03,.2)
        angle=float(rng.uniform(8.,25.)); q=(np.cos(np.deg2rad(angle)/2),np.sin(np.deg2rad(angle)/2),0,0)
        out=simulate_attitude(duration_s=duration_s,dt=.05,desired_quaternion=q,kp_nm_rad=kp,kd_nm_s_rad=kd,
                              disturbance_amplitude_nm=(amp,.6*amp,.35*amp),disturbance_frequency_hz=freq)
        m=out['closed_loop_metrics']; rows.append({'gain_kp_nm_rad':kp,'gain_kd_nms_rad':kd,'seed':seed,'initial_command_deg':angle,
          'disturbance_amplitude_nm':amp,'disturbance_frequency_hz':freq,'final_error_deg':out['final_error_deg'],
          'settling_time_2pct_s':m['settling_time_2pct_s'],'overshoot_pct':m['overshoot_pct'],
          'control_effort_n2m2_s':m['control_effort_n2m2_s'],'classification':'simulated closed-loop response'})
    return {'protocol':'ideal three-axis reaction-wheel rigid body; gravity-gradient and seeded sinusoidal external torques; fixed-step RK4; bounded wheel torque/momentum; gains compared on deterministic uncertainty draws',
      'seed_base':seed_base,'seed_count_per_gain':seed_count,'duration_s':duration_s,'gains':gains,'rows':rows}

def mission_numerical_sweep(seed=71000,monte_carlo_samples=50000):
    mc=monte_carlo_transfer(monte_carlo_samples,seed=seed,altitude_sigma_m=1000.)
    radius=R_EARTH+500e3; panel=30.; eff=.28; cosine=.9; eclipse=.36; load=7.; day=86400.
    reference=simulate_power_budget(radius,panel,load,eclipse,1e9,500.,panel_efficiency=eff,incidence_cosine=cosine,duration_s=day,step_s=1.)
    ref_delta=float(reference["battery_wh"][-1]-reference["battery_wh"][0]); rows=[]
    for dt in (120.,60.,30.,15.):
        out=simulate_power_budget(radius,panel,load,eclipse,1e9,500.,panel_efficiency=eff,incidence_cosine=cosine,duration_s=day,step_s=dt)
        delta=float(out["battery_wh"][-1]-out["battery_wh"][0]); rows.append({"step_s":dt,"net_energy_wh":delta,"reference_1s_wh":ref_delta,"abs_error_wh":abs(delta-ref_delta),"minimum_energy_wh":out["minimum_battery_wh"],"classification":"simulated numerical convergence"})
    # Independent orbital integration cross-check: RK4 Cowell/J2 against
    # SciPy DOP853 on the same SI state equations and tolerances.
    from scipy.integrate import solve_ivp
    r0=R_EARTH+400e3; v0=np.sqrt(MU_EARTH/r0); duration=2*np.pi*np.sqrt(r0**3/MU_EARTH)
    initial=np.array([r0,0.,0.,0.,v0,0.]); re=R_EARTH; mu=MU_EARTH
    def rhs(_t,s):
        pos=s[:3]; vel=s[3:]; rn=np.linalg.norm(pos); z2r2=(pos[2]/rn)**2
        factor=1.5*EARTH_J2*mu*re**2/rn**5
        acc=-mu*pos/rn**3+factor*np.array([pos[0]*(5*z2r2-1),pos[1]*(5*z2r2-1),pos[2]*(5*z2r2-3)])
        return np.r_[vel,acc]
    reference=solve_ivp(rhs,(0.,duration),initial,method="DOP853",rtol=2.3e-14,atol=1e-9,t_eval=[duration])
    cross=[]
    for dt in (60.,30.,15.):
        out=propagate_orbit_j2(initial[:3],initial[3:],duration,dt)
        error=np.r_[out["position_m"][-1],out["velocity_m_s"][-1]]-reference.y[:,-1]
        cross.append({"step_s":dt,"endpoint_position_error_m":float(np.linalg.norm(error[:3])),
                      "endpoint_velocity_error_m_s":float(np.linalg.norm(error[3:])),
                      "reference":"scipy.integrate.solve_ivp DOP853; rtol=2.3e-14; atol=1e-9",
                      "classification":"simulated numerical cross-validation"})
    return {"protocol":"seeded altitude Monte Carlo; eclipse power-ledger timestep convergence; Cowell J2 RK4 compared with independent SciPy DOP853","monte_carlo":mc,"power_inputs":{"orbit_radius_m":radius,"panel_peak_w":panel,"panel_efficiency":eff,"incidence_cosine":cosine,"eclipse_fraction":eclipse,"load_w":load,"duration_s":day},"power_reference_net_energy_wh":ref_delta,"power_step_results":rows,"j2_crosscheck":{"duration_s":duration,"initial_altitude_m":400e3,"j2":EARTH_J2,"rows":cross}}
