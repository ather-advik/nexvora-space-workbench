import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"engine"))
import numpy as np
from nexvora_space.orbit import period,hohmann,MU_EARTH
from nexvora_space.transit import inject,search
from nexvora_space.adcs import identify,simulate_attitude,pid_robustness_monte_carlo,_qmul
from nexvora_space.mission import monte_carlo_transfer,simulate_power_budget,circular_eclipse_fraction,simulate_geometric_power_budget,propagate_orbit_j2
from nexvora_space.telemetry import encode_packet,decode_packet,inspect_stream,compress_lossless
from nexvora_space.studies import attitude_reference_sweep,actuator_identification_sweep,transit_gap_noise_sweep

def test_kepler_period_earth_radius(): assert abs(period(6_378_137+400_000)-5553.624271252228)<1e-8
def test_hohmann_symmetric_positive():
 r=hohmann(6_778_137,7_178_137); assert r["total_dv_m_s"]>0 and r["transfer_time_s"]>0
def test_transit_seed_reproducible_and_recovers():
 t=np.arange(0,30,.02); a=inject(t,seed=12); b=inject(t,seed=12); assert np.array_equal(a[1],b[1]); assert abs(search(*a)["period_d"]-3)<.1
def test_adcs_exact_arx():
 t=np.arange(20)*.1; u=np.sin(t)*20; y=np.zeros_like(t)
 for k in range(1,len(t)): y[k]=.8*y[k-1]+.2*u[k-1]+1
 assert identify(t,u,y)["r2"]>.999
def test_mc_reproducible(): assert monte_carlo_transfer(200)==monte_carlo_transfer(200)
def test_rigid_body_constant_torque_matches_analytic_single_axis():
    r=simulate_attitude(duration_s=10,dt=.005,inertia_kg_m2=(.01,.02,.03),disturbance_nm=(1e-4,0,0),kp_nm_rad=0,ki_nm_rad_s=0,kd_nm_s_rad=0)
    assert abs(r['omega_rad_s'][-1,0]-.1)<1e-9
    assert abs(r['attitude_angle_deg'][-1]-np.rad2deg(.5*10*10*.01))<.01
    assert abs(r['final_error_deg']-np.rad2deg(.5*10*10*.01))<.01
def test_wheel_torque_and_momentum_saturation():
    r=simulate_attitude(duration_s=8,dt=.01,desired_quaternion=(.70710678,.70710678,0,0),max_wheel_torque_nm=1e-4,max_wheel_momentum_nms=3e-4)
    assert np.max(np.abs(r['wheel_torque_nm']))<=1e-4+1e-12
    assert np.max(np.abs(r['wheel_momentum_nms']))<=3e-4+1e-12
    assert r['final_error_deg']<90
def test_eclipse_power_ledger_tracks_battery_bounds():
    r=simulate_power_budget(6_778_137,20,5,.35,40,15,duration_s=10000,step_s=10)
    assert np.all((r['battery_wh']>=0)&(r['battery_wh']<=40))
    assert np.any(~r['sunlit']) and np.any(r['sunlit'])
def test_packet_crc_sequence_and_lossless_compression():
    p0=encode_packet(1,1.0,[.1,.2]); p1=encode_packet(3,2.0,[.3,.4]); assert decode_packet(p0)['sequence']==1
    assert inspect_stream([p0,p1])['sequence_gaps']==1
    bad=bytearray(p0); bad[4]^=1
    try: decode_packet(bad)
    except ValueError as e: assert 'CRC32' in str(e)
    else: assert False,'corrupt packet unexpectedly passed CRC'
    c=compress_lossless(np.sin(np.arange(100))); assert np.array_equal(c['restored'],np.sin(np.arange(100)))
def test_numpy_bls_fallback_recovers_seeded_transit():
    t=np.arange(0,20,.03); tt,yy=inject(t,seed=91,noise_ppm=250); fit=search(tt,yy,min_period_d=2.5,max_period_d=3.5,samples=150,backend='numpy')
    assert fit['backend']=='numpy_binned_fallback' and abs(fit['period_d']-3)<.12
def test_mu_matches_astropy_and_rk4_converges():
    from astropy.constants import GM_earth
    assert np.isclose(MU_EARTH,GM_earth.value,rtol=2e-7)
    rows=attitude_reference_sweep(duration_s=10,seed_count=2)['rows']
    coarsest=np.mean([x['angle_abs_error_rad'] for x in rows if x['dt_s']==.2])
    finest=np.mean([x['angle_abs_error_rad'] for x in rows if x['dt_s']==.025])
    assert finest < coarsest/100

def test_attitude_error_is_expressed_in_current_body_frame():
    from math import sqrt
    q0=np.array([sqrt(.5),sqrt(.5),0,0]); qd=np.array([sqrt(.5),0,sqrt(.5),0]); kp=1e-5
    relative=_qmul(np.array([q0[0],-q0[1],-q0[2],-q0[3]]),qd)
    expected=-kp*2*relative[1:]
    out=simulate_attitude(duration_s=.04,dt=.02,initial_quaternion=q0,desired_quaternion=qd,
                          kp_nm_rad=kp,ki_nm_rad_s=0,kd_nm_s_rad=0,gravity_gradient_enabled=False)
    assert np.allclose(out['wheel_torque_nm'][0],expected,atol=1e-12)
    assert np.max(np.abs(np.linalg.norm(out['quaternion_body_to_inertial'],axis=1)-1))<1e-12

def test_wheel_friction_dissipates_energy_and_preserves_total_momentum():
    inertia=np.array([.012,.010,.008]); jw=2e-5; h0=np.array([.001,0,0])
    out=simulate_attitude(duration_s=10,dt=.01,wheel_inertia_kg_m2=jw,initial_wheel_momentum_nms=h0,
        wheel_viscous_nm_per_rad_s=1e-6,kp_nm_rad=0,ki_nm_rad_s=0,kd_nm_s_rad=0,
        gravity_gradient_enabled=False)
    total=out['omega_rad_s']*inertia+out['wheel_momentum_nms']
    energy=.5*np.sum(out['omega_rad_s']**2*inertia,axis=1)+.5*np.sum(out['wheel_momentum_nms']**2/jw,axis=1)
    assert np.max(np.abs(total-total[0]))<1e-8
    assert energy[-1]<energy[0]
    assert np.any(out['wheel_friction_nm']>0)

def test_gyro_bias_and_noise_are_deterministic_and_separate_from_truth():
    kw=dict(duration_s=.2,dt=.02,initial_rate_rad_s=(.1,0,0),gravity_gradient_enabled=False,
            kp_nm_rad=0,ki_nm_rad_s=0,kd_nm_s_rad=0,gyro_bias_rad_s=(.02,0,0),gyro_noise_std_rad_s=.001,sensor_seed=88)
    a=simulate_attitude(**kw); b=simulate_attitude(**kw)
    assert np.array_equal(a['gyro_measured_rad_s'],b['gyro_measured_rad_s'])
    assert np.allclose(a['gyro_measured_rad_s'][:,0]-a['omega_rad_s'][:,0],.02,atol=.005)

def test_reaction_wheel_actuator_effectiveness_fault_is_explicit():
    out=simulate_attitude(duration_s=.2,dt=.02,desired_quaternion=(.98,.1,.1,.1),gravity_gradient_enabled=False,
        kp_nm_rad=.004,ki_nm_rad_s=0,kd_nm_s_rad=0,actuator_effectiveness=(0,1,.5))
    assert np.all(out['wheel_torque_nm'][:,0]==0)
    assert np.any(np.abs(out['wheel_torque_nm'][:,1])>0)
    assert np.any(np.abs(out['wheel_torque_nm'][:,2])>0)
    assert out['actuator_fault_axes']==[0,2]
    with np.testing.assert_raises(ValueError): simulate_attitude(actuator_effectiveness=(1.,-0.1,1.))

def test_pid_robustness_monte_carlo_is_seeded():
    a=pid_robustness_monte_carlo(samples=4,seed=9,duration_s=.5,dt=.02)
    b=pid_robustness_monte_carlo(samples=4,seed=9,duration_s=.5,dt=.02)
    assert a==b and a['samples']==4 and 0<=a['stable_fraction']<=1

def test_geometric_eclipse_matches_circular_analytic_limit():
    from math import asin
    r=6_778_137.; exact=asin(6_378_137/r)/np.pi
    assert abs(circular_eclipse_fraction(r)-exact)<1e-12
    assert circular_eclipse_fraction(r,beta_angle_rad=np.deg2rad(75))==0
    result=simulate_geometric_power_budget(r,20,5,40,15,beta_angle_rad=0,duration_s=500,step_s=10)
    assert 0<result['eclipse_fraction']<.5 and np.all((result['battery_wh']>=0)&(result['battery_wh']<=40))

def test_j2_zero_matches_circular_two_body_and_refines():
    from math import sqrt
    from nexvora_space.orbit import period
    r=6_778_137.; p=period(r); v=sqrt(MU_EARTH/r)
    coarse=propagate_orbit_j2((r,0,0),(0,v,0),p,10,j2=0)
    fine=propagate_orbit_j2((r,0,0),(0,v,0),p,5,j2=0)
    assert np.linalg.norm(fine['position_m'][-1]-np.array([r,0,0])) < np.linalg.norm(coarse['position_m'][-1]-np.array([r,0,0]))
    assert np.linalg.norm(fine['position_m'][-1]-np.array([r,0,0]))<1.

def test_j2_propagation_cross_checks_scipy_dop853():
    from scipy.integrate import solve_ivp
    from nexvora_space.mission import EARTH_J2
    from nexvora_space.orbit import R_EARTH
    radius=R_EARTH+400e3; v=np.sqrt(MU_EARTH/radius); duration=period(radius)
    initial=np.array([radius,0.,0.,0.,v,0.])
    def rhs(_t,s):
        pos=s[:3]; rn=np.linalg.norm(pos); z2=(pos[2]/rn)**2
        factor=1.5*EARTH_J2*MU_EARTH*R_EARTH**2/rn**5
        acc=-MU_EARTH*pos/rn**3+factor*np.array([pos[0]*(5*z2-1),pos[1]*(5*z2-1),pos[2]*(5*z2-3)])
        return np.r_[s[3:],acc]
    ref=solve_ivp(rhs,(0,duration),initial,method='DOP853',rtol=2.3e-14,atol=1e-9,t_eval=[duration]).y[:,-1]
    errors=[]
    for dt in (60.,30.,15.):
        out=propagate_orbit_j2(initial[:3],initial[3:],duration,dt)
        final=np.r_[out['position_m'][-1],out['velocity_m_s'][-1]]
        errors.append(np.linalg.norm(final[:3]-ref[:3]))
    assert errors[2]<errors[1]<errors[0]
    assert errors[2]<5.

def test_battery_efficiency_and_rate_limits_create_unmet_load():
    r=simulate_power_budget(6_778_137,0,50,.9,2,.1,duration_s=100,step_s=10,
                            discharge_efficiency=.8,max_discharge_w=20)
    assert np.max(r['unmet_load_w'])>=30
    assert np.all((r['battery_wh']>=0)&(r['battery_wh']<=2))
def test_actuator_arx_uses_contiguous_independent_holdout():
    study=actuator_identification_sweep(seed_count=3)
    assert len(study['rows'])==9 and all(x['holdout_samples']==420 for x in study['rows'])
    assert min(x['holdout_r2'] for x in study['rows'])>.85
def test_gap_noise_study_is_seed_reproducible():
    kw=dict(seeds_per_cell=2,seed_base=901,noise_levels=(500,),period_samples=100)
    a=transit_gap_noise_sweep(**kw); b=transit_gap_noise_sweep(**kw)
    assert a['rows']==b['rows'] and a['trial_count']==6
    assert all(0<=r['cell_recovery_wilson95_low']<=r['cell_recovery_wilson95_high']<=1 for r in a['rows'])

