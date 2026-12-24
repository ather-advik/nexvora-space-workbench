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
                      gravity_direction_inertial=(1.,0.,0.)):
    """Integrate quaternion attitude and orthogonal wheel momentum with RK4.

    PID output requests body torque, realized by equal/opposite wheel torque.
    Anti-windup freezes each integral axis while its actuator is saturated and
    the error would drive farther into saturation. Returned arrays are radians,
    rad/s, wheel N m and body disturbance N m.
    """
    if duration_s<=0 or dt<=0 or wheel_inertia_kg_m2<=0 or max_wheel_torque_nm<=0 or max_wheel_momentum_nms<=0: raise ValueError("duration, step, wheel inertia and limits must be positive")
    I=np.asarray(inertia_kg_m2,float); w0=np.asarray(initial_rate_rad_s,float); d0=np.asarray(disturbance_nm,float); da=np.asarray(disturbance_amplitude_nm,float)
    if I.shape!=(3,) or np.any(I<=0) or w0.shape!=(3,) or d0.shape!=(3,) or da.shape!=(3,): raise ValueError("inertia and vector inputs must have 3 components; inertia positive")
    if disturbance_frequency_hz<0: raise ValueError("disturbance frequency cannot be negative")
    if gravity_gradient_enabled and (gravity_gradient_radius_m<=0 or gravity_mu_m3_s2<=0): raise ValueError("gravity-gradient radius and mu must be positive")
    rg=np.asarray(gravity_direction_inertial,float)
    if rg.shape!=(3,) or np.linalg.norm(rg)==0: raise ValueError("gravity direction must be a nonzero inertial 3-vector")
    rg=rg/np.linalg.norm(rg)
    axes=np.eye(3); qd=_qnorm(desired_quaternion); q0=_qnorm(initial_quaternion)
    t=np.arange(0.,duration_s+dt/2,dt); n=len(t); state=np.r_[w0,np.zeros(3),q0]; integ=np.zeros(3)
    rates=np.empty((n,3)); quats=np.empty((n,4)); wheel_torque=np.zeros((n,3)); wheel_h=np.empty((n,3)); dist=np.empty((n,3));
    for k,tk in enumerate(t):
        w=state[:3]; q=_qnorm(state[6:10]); state[6:10]=q
        qe=_qmul(qd,np.r_[q[0],-q[1:]])
        if qe[0]<0: qe=-qe
        err=2*qe[1:]
        requested=kp_nm_rad*err+ki_nm_rad_s*integ-kd_nm_s_rad*w
        # A motor torque u applies body torque -A*u.
        motor=np.clip(-requested,-max_wheel_torque_nm,max_wheel_torque_nm)
        h=state[3:6]; motor[((h>=max_wheel_momentum_nms)&(motor>0))|((h<=-max_wheel_momentum_nms)&(motor<0))]=0.
        desired_motor=-requested
        saturated=np.abs(motor-desired_motor)>1e-12
        integ += np.where(saturated & (err*requested>0),0.,err*dt)
        external=d0+da*np.sin(2*np.pi*disturbance_frequency_hz*tk)
        if gravity_gradient_enabled:
            rbody=_qmul(_qmul(np.r_[q[0],-q[1:]],np.r_[0.,rg]),q)[1:]
            external=external+3*gravity_mu_m3_s2/gravity_gradient_radius_m**3*np.cross(rbody,I*rbody)
        rates[k]=w; quats[k]=q; wheel_h[k]=state[3:6]; wheel_torque[k]=motor; dist[k]=external
        if k==n-1: break
        def f(s):
            ww=s[:3]; hh=s[3:6]; ee=d0+da*np.sin(2*np.pi*disturbance_frequency_hz*tk)
            if gravity_gradient_enabled:
                qq=_qnorm(s[6:10]); rb=_qmul(_qmul(np.r_[qq[0],-qq[1:]],np.r_[0.,rg]),qq)[1:]
                ee=ee+3*gravity_mu_m3_s2/gravity_gradient_radius_m**3*np.cross(rb,I*rb)
            body_momentum=I*ww+axes@hh
            wdot=(ee-np.cross(ww,body_momentum)-axes@motor)/I
            return np.r_[wdot,motor,.5*_qmul(s[6:10],np.r_[0.,ww])]
        step=min(dt,duration_s-tk); k1=f(state); k2=f(state+step*k1/2); k3=f(state+step*k2/2); k4=f(state+step*k3)
        state=state+step*(k1+2*k2+2*k3+k4)/6; state[6:10]=_qnorm(state[6:10])
        state[3:6]=np.clip(state[3:6],-max_wheel_momentum_nms,max_wheel_momentum_nms)
    attitude=np.rad2deg(2*np.arctan2(quats[:,1],quats[:,0])); signed=np.empty(n); angle=np.empty(n)
    for j,q in enumerate(quats):
        qe=_qmul(qd,np.r_[q[0],-q[1:]])
        if qe[0]<0: qe=-qe
        signed[j]=np.rad2deg(2*np.arctan2(qe[1],qe[0])); angle[j]=np.rad2deg(2*np.arccos(np.clip(qe[0],0,1)))
    initial=max(angle[0],1e-12); within=angle<=max(.02*initial,.02)
    violations=np.flatnonzero(~within); settle_index=int(violations[-1]+1) if len(violations) and violations[-1]+1<n else (0 if not len(violations) else None)
    settling=float(t[settle_index]) if settle_index is not None else None
    crossing=np.flatnonzero(angle<=.1*initial); rise=float(t[crossing[0]]) if len(crossing) else None
    overshoot=float(max(0.,-np.min(np.sign(signed[0])*signed)/initial*100))
    metrics={"rise_time_90_s":rise,"settling_time_2pct_s":settling,"overshoot_pct":overshoot,"steady_state_error_deg":float(np.mean(angle[max(0,int(.9*n)):])) ,"control_effort_n2m2_s":float(np.sum(wheel_torque**2)*dt)}
    return {"time_s":t,"omega_rad_s":rates,"quaternion_body_to_inertial":quats,"wheel_momentum_nms":wheel_h,"wheel_torque_nm":wheel_torque,"wheel_speed_rad_s":wheel_h/wheel_inertia_kg_m2,"disturbance_nm":dist,"attitude_angle_deg":attitude,"attitude_error_deg":signed,"attitude_error_magnitude_deg":angle,"closed_loop_metrics":metrics,"max_rate_rad_s":float(np.max(np.linalg.norm(rates,axis=1))),"final_error_deg":float(angle[-1]),"classification":"simulated","model":"rigid-body Euler equation with ideal orthogonal reaction wheels; RK4; gravity-gradient + sinusoidal external torque"}

def step_excitation(time_s, amplitude_deg=15.): return np.where(np.asarray(time_s)>=0,amplitude_deg,0.)
def chirp_excitation(time_s,amplitude_deg=15.,f0_hz=.05,f1_hz=1.):
    t=np.asarray(time_s,float); dur=max(float(t[-1]),1e-9); phase=2*np.pi*(f0_hz*t+(f1_hz-f0_hz)*t*t/(2*dur)); return amplitude_deg*np.sin(phase)
def prbs_excitation(n,amplitude_deg=15.,seed=17): return amplitude_deg*np.random.default_rng(seed).choice((-1.,1.),int(n))
