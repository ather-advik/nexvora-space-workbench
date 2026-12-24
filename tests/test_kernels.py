import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"engine"))
import numpy as np
from nexvora_space.orbit import period,hohmann,MU_EARTH
from nexvora_space.transit import inject,search
from nexvora_space.adcs import identify,simulate_attitude
from nexvora_space.mission import monte_carlo_transfer,simulate_power_budget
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
def test_actuator_arx_uses_contiguous_independent_holdout():
    study=actuator_identification_sweep(seed_count=3)
    assert len(study['rows'])==9 and all(x['holdout_samples']==420 for x in study['rows'])
    assert min(x['holdout_r2'] for x in study['rows'])>.85
def test_gap_noise_study_is_seed_reproducible():
    kw=dict(seeds_per_cell=2,seed_base=901,noise_levels=(500,),period_samples=100)
    a=transit_gap_noise_sweep(**kw); b=transit_gap_noise_sweep(**kw)
    assert a['rows']==b['rows'] and a['trial_count']==6
    assert all(0<=r['cell_recovery_wilson95_low']<=r['cell_recovery_wilson95_high']<=1 for r in a['rows'])
