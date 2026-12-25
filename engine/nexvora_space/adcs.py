"""Rigid-body/reaction-wheel simulation and first-order telemetry identification.

Units are SI internally: kg m^2, rad, rad/s, N m, seconds. The wheel model
assumes three orthogonal wheels, constant wheel inertia, rigid body and ideal
torque actuation until explicit torque/momentum saturation.
"""
import numpy as np

def identify(time_s, command_deg, measured_deg):
    t=np.asarray(time_s,float); u=np.asarray(command_deg,float); y=np.asarray(measured_deg,float)
    if len(t)<8 or len(t)!=len(u) or len(t)!=len(y) or np.any(~np.isfinite(t+u+y)) or np.any(np.diff(t)<=0): raise ValueError("need >=8 finite aligned samples with increasing time")
    X=np.column_stack((y[:-1],u[:-1],np.ones(len(y)-1))); coef=np.linalg.lstsq(X,y[1:],rcond=None)[0]
    pred=X@coef; obs=y[1:]; ss=np.sum((obs-pred)**2); denom=np.sum((obs-obs.mean())**2)
    vel=np.gradient(y,t); vel_pred=np.gradient(np.r_[y[0],pred],t)
    return {"a":float(coef[0]),"b":float(coef[1]),"bias":float(coef[2]),"r2":float(1-ss/denom if denom else 0),"velocity_rmse_deg_s":float(np.sqrt(np.mean((vel[1:]-vel_pred[1:])**2))),"samples":len(t),"classification":"simulated_or_user_supplied"}

def _qmul(a,b):
    aw,av=a[0],a[1:]; bw,bv=b[0],b[1:]
    return np.r_[aw*bw-np.dot(av,bv),aw*bv+bw*av+np.cross(av,bv)]

def _qnorm(q):
    q=np.asarray(q,float); n=np.linalg.norm(q)
    if q.shape!=(4,) or n==0: raise ValueError("attitude quaternion must be four nonzero values")
    return q/n

def simulate_attitude(duration_s=20.,dt=.02,inertia_kg_m2=(.012,.010,.008),wheel_inertia_kg_m2=2e-5,
                      max_wheel_torque_nm=.002,max_wheel_momentum_nms=.02,initial_rate_rad_s=(0.,0.,0.),
                      initial_quaternion=(1.,0.,0.,0.),desired_quaternion=(1.,0.,0.,0.),
                      kp_nm_rad=.004,ki_nm_rad_s=.0002,kd_nm_s_rad=.012,disturbance_nm=(0.,0.,0.),
                      disturbance_amplitude_nm=(0.,0.,0.),disturbance_frequency_hz=.1,
                      gravity_gradient_enabled=True,gravity_gradient_radius_m=6_778_137.,gravity_mu_m3_s2=3.986004418e14,
                      gravity_direction_inertial=(1.,0.,0.),initial_wheel_momentum_nms=(0.,0.,0.),
                      wheel_viscous_nm_per_rad_s=0.,wheel_coulomb_nm=0.,gyro_bias_rad_s=(0.,0.,0.),
                      gyro_noise_std_rad_s=0.,sensor_seed=17,actuator_effectiveness=(1.,1.,1.)):
    """Integrate quaternion attitude and orthogonal wheel momentum with RK4.

    PID output requests body torque, realized by equal/opposite wheel torque.
    Anti-windup freezes each integral axis while its actuator is saturated and
    the error would drive farther into saturation. Returned arrays are radians,
    rad/s, wheel N m and body disturbance N m.
    """
    if duration_s<=0 or dt<=0 or wheel_inertia_kg_m2<=0 or max_wheel_torque_nm<=0 or max_wheel_momentum_nms<=0: raise ValueError("duration, step, wheel inertia and limits must be positive")
    if wheel_viscous_nm_per_rad_s<0 or wheel_coulomb_nm<0 or gyro_noise_std_rad_s<0: raise ValueError("friction and sensor noise parameters must be nonnegative")
    I=np.asarray(inertia_kg_m2,float); w0=np.asarray(initial_rate_rad_s,float); d0=np.asarray(disturbance_nm,float); da=np.asarray(disturbance_amplitude_nm,float)
    if I.shape!=(3,) or np.any(I<=0) or w0.shape!=(3,) or d0.shape!=(3,) or da.shape!=(3,): raise ValueError("inertia and vector inputs must have 3 components; inertia positive")
    if disturbance_frequency_hz<0: raise ValueError("disturbance frequency cannot be negative")
    if gravity_gradient_enabled and (gravity_gradient_radius_m<=0 or gravity_mu_m3_s2<=0): raise ValueError("gravity-gradient radius and mu must be positive")
    rg=np.asarray(gravity_direction_inertial,float)
    if rg.shape!=(3,) or np.linalg.norm(rg)==0: raise ValueError("gravity direction must be a nonzero inertial 3-vector")
    rg=rg/np.linalg.norm(rg)
    hb=np.asarray(initial_wheel_momentum_nms,float); bias=np.asarray(gyro_bias_rad_s,float)
    if hb.shape!=(3,) or np.any(np.abs(hb)>max_wheel_momentum_nms) or bias.shape!=(3,): raise ValueError("initial wheel momentum and gyro bias must be 3-vectors; momentum within limits")
    effectiveness=np.asarray(actuator_effectiveness,float)
    if effectiveness.shape!=(3,) or np.any(~np.isfinite(effectiveness)) or np.any((effectiveness<0)|(effectiveness>1)): raise ValueError("actuator effectiveness must be a 3-vector in [0, 1]")
    axes=np.eye(3); qd=_qnorm(desired_quaternion); q0=_qnorm(initial_quaternion)
    rng=np.random.default_rng(sensor_seed)
    t=np.arange(0.,duration_s+dt/2,dt); n=len(t); state=np.r_[w0,hb,q0]; integ=np.zeros(3)
    rates=np.empty((n,3)); measured_rates=np.empty((n,3)); quats=np.empty((n,4)); wheel_torque=np.zeros((n,3)); wheel_friction=np.zeros((n,3));
    torque_saturated=np.zeros((n,3),dtype=bool); momentum_limited=np.zeros((n,3),dtype=bool); wheel_h=np.empty((n,3)); dist=np.empty((n,3));
    for k,tk in enumerate(t):
        w=state[:3]; q=_qnorm(state[6:10]); state[6:10]=q
        # q maps body coordinates to inertial; conj(q)*qd is the desired
        # attitude error expressed in the current body frame.
        qe=_qmul(np.r_[q[0],-q[1:]],qd)
        if qe[0]<0: qe=-qe
        err=2*qe[1:]
        w_meas=w+bias+rng.normal(0.,gyro_noise_std_rad_s,3)
        requested=kp_nm_rad*err+ki_nm_rad_s*integ-kd_nm_s_rad*w_meas
        # A motor torque u applies body torque -A*u.
        motor=np.clip(-requested,-max_wheel_torque_nm,max_wheel_torque_nm)*effectiveness
        desired_motor=-requested
        saturated=np.abs(motor-desired_motor)>1e-12
        integ += np.where(saturated & (err*requested>0),0.,err*dt)
        external=d0+da*np.sin(2*np.pi*disturbance_frequency_hz*tk)
        if gravity_gradient_enabled:
            rbody=_qmul(_qmul(np.r_[q[0],-q[1:]],np.r_[0.,rg]),q)[1:]
            external=external+3*gravity_mu_m3_s2/gravity_gradient_radius_m**3*np.cross(rbody,I*rbody)
        h=state[3:6]; wheel_speed=h/wheel_inertia_kg_m2
        friction=wheel_viscous_nm_per_rad_s*wheel_speed+wheel_coulomb_nm*np.tanh(wheel_speed/1e-3)
        raw_hdot=motor-friction
        hdot=raw_hdot.copy()
        hdot=np.clip(hdot,(-max_wheel_momentum_nms-h)/dt,(max_wheel_momentum_nms-h)/dt)
        rates[k]=w; measured_rates[k]=w_meas; quats[k]=q; wheel_h[k]=h; wheel_torque[k]=motor; wheel_friction[k]=friction; dist[k]=external
        torque_saturated[k]=np.abs(motor-desired_motor)>1e-12; momentum_limited[k]=np.abs(raw_hdot-hdot)>1e-15
        if k==n-1: break
        def f(s, ts, step_s):
            ww=s[:3]; hh=s[3:6]; ee=d0+da*np.sin(2*np.pi*disturbance_frequency_hz*ts)
            if gravity_gradient_enabled:
                qq=_qnorm(s[6:10]); rb=_qmul(_qmul(np.r_[qq[0],-qq[1:]],np.r_[0.,rg]),qq)[1:]
                ee=ee+3*gravity_mu_m3_s2/gravity_gradient_radius_m**3*np.cross(rb,I*rb)
            ws=hh/wheel_inertia_kg_m2
            ff=wheel_viscous_nm_per_rad_s*ws+wheel_coulomb_nm*np.tanh(ws/1e-3)
            hd=motor-ff
            hd=np.clip(hd,(-max_wheel_momentum_nms-hh)/step_s,(max_wheel_momentum_nms-hh)/step_s)
            body_momentum=I*ww+axes@hh
            wdot=(ee-np.cross(ww,body_momentum)-axes@hd)/I
            return np.r_[wdot,hd,.5*_qmul(s[6:10],np.r_[0.,ww])]
        step=min(dt,duration_s-tk); k1=f(state,tk,step); k2=f(state+step*k1/2,tk+step/2,step); k3=f(state+step*k2/2,tk+step/2,step); k4=f(state+step*k3,tk+step,step)
        state=state+step*(k1+2*k2+2*k3+k4)/6; state[6:10]=_qnorm(state[6:10])
    attitude=np.rad2deg(2*np.arctan2(quats[:,1],quats[:,0])); signed=np.empty(n); angle=np.empty(n)
    for j,q in enumerate(quats):
        qe=_qmul(np.r_[q[0],-q[1:]],qd)
        if qe[0]<0: qe=-qe
        signed[j]=np.rad2deg(2*np.arctan2(qe[1],qe[0])); angle[j]=np.rad2deg(2*np.arccos(np.clip(qe[0],0,1)))
    initial=max(angle[0],1e-12); within=angle<=max(.02*initial,.02)
    violations=np.flatnonzero(~within); settle_index=int(violations[-1]+1) if len(violations) and violations[-1]+1<n else (0 if not len(violations) else None)
    settling=float(t[settle_index]) if settle_index is not None else None
    crossing=np.flatnonzero(angle<=.1*initial); rise=float(t[crossing[0]]) if len(crossing) else None
    overshoot=float(max(0.,-np.min(np.sign(signed[0])*signed)/initial*100))
    metrics={"rise_time_90_s":rise,"settling_time_2pct_s":settling,"overshoot_pct":overshoot,"steady_state_error_deg":float(np.mean(angle[max(0,int(.9*n)):])) ,"control_effort_n2m2_s":float(np.sum(wheel_torque**2)*dt)}
    return {"time_s":t,"omega_rad_s":rates,"gyro_measured_rad_s":measured_rates,"quaternion_body_to_inertial":quats,
            "wheel_momentum_nms":wheel_h,"wheel_torque_nm":wheel_torque,"wheel_friction_nm":wheel_friction,
            "torque_saturated":torque_saturated,"momentum_limited":momentum_limited,
            "wheel_speed_rad_s":wheel_h/wheel_inertia_kg_m2,"disturbance_nm":dist,"attitude_angle_deg":attitude,
            "attitude_error_deg":signed,"attitude_error_magnitude_deg":angle,"closed_loop_metrics":metrics,
            "max_rate_rad_s":float(np.max(np.linalg.norm(rates,axis=1))),"final_error_deg":float(angle[-1]),
            "actuator_effectiveness":effectiveness,"actuator_fault_axes":np.flatnonzero(effectiveness<1.).tolist(),
            "classification":"simulated","model":"rigid-body Euler equation with orthogonal reaction wheels; RK4; wheel torque/momentum saturation, viscous/Coulomb friction, actuator effectiveness faults, gyro bias/noise, gravity-gradient and sinusoidal external torque"}


def pid_robustness_monte_carlo(samples=100,seed=20261225,duration_s=8.,dt=.02):
    """Seeded gain robustness envelope under inertia, gyro and torque uncertainty.

    These are simulated draws, not measured spacecraft or hardware outcomes.
    A draw is stable when all states remain finite, quaternion norm error stays
    below 1e-10, and terminal attitude error stays below 180 degrees.
    """
    if samples<1: raise ValueError("samples must be positive")
    rng=np.random.default_rng(seed); rows=[]
    for i in range(samples):
        inertia=np.asarray((.012,.010,.008))*rng.uniform(.8,1.2,3)
        bias=rng.normal(0.,.01,3); noise=float(rng.uniform(0.,.003))
        disturbance=rng.uniform(0.,2e-5,3)
        r=simulate_attitude(duration_s=duration_s,dt=dt,inertia_kg_m2=inertia,
            disturbance_amplitude_nm=disturbance,disturbance_frequency_hz=float(rng.uniform(.02,.3)),
            gyro_bias_rad_s=bias,gyro_noise_std_rad_s=noise,sensor_seed=int(rng.integers(0,2**32-1)))
        qnorm=np.linalg.norm(r["quaternion_body_to_inertial"],axis=1)
        stable=bool(np.all(np.isfinite(r["omega_rad_s"])) and np.max(np.abs(qnorm-1))<1e-10 and r["final_error_deg"]<180.)
        rows.append({"sample":i,"inertia_kg_m2":inertia.tolist(),"gyro_bias_rad_s":bias.tolist(),"gyro_noise_std_rad_s":noise,
                     "disturbance_amplitude_nm":disturbance.tolist(),"final_error_deg":r["final_error_deg"],
                     "max_rate_rad_s":r["max_rate_rad_s"],"max_wheel_momentum_nms":float(np.max(np.abs(r["wheel_momentum_nms"]))),
                     "stable":stable})
    errs=np.array([x["final_error_deg"] for x in rows]); stable=sum(x["stable"] for x in rows)
    return {"samples":samples,"seed":seed,"stable_count":stable,"stable_fraction":stable/samples,
            "final_error_deg_p05_p50_p95":[float(x) for x in np.quantile(errs,[.05,.5,.95])],
            "rows":rows,"classification":"simulated_uncertainty_analysis",
            "assumptions":["independent uniform +/-20% body inertia","independent Gaussian gyro bias sigma 0.01 rad/s",
                            "gyro white noise std uniform 0 to 0.003 rad/s","constant-axis disturbance amplitude 0 to 20 microN m",
                            "fixed nominal PID gains; no gain retuning"]}

def step_excitation(time_s, amplitude_deg=15.): return np.where(np.asarray(time_s)>=0,amplitude_deg,0.)
def chirp_excitation(time_s,amplitude_deg=15.,f0_hz=.05,f1_hz=1.):
    t=np.asarray(time_s,float); dur=max(float(t[-1]),1e-9); phase=2*np.pi*(f0_hz*t+(f1_hz-f0_hz)*t*t/(2*dur)); return amplitude_deg*np.sin(phase)
def prbs_excitation(n,amplitude_deg=15.,seed=17): return amplitude_deg*np.random.default_rng(seed).choice((-1.,1.),int(n))
