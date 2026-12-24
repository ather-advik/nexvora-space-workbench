import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"engine"))
import numpy as np
from nexvora_space.orbit import period,hohmann,MU_EARTH
from nexvora_space.transit import inject,search
from nexvora_space.adcs import identify
from nexvora_space.mission import monte_carlo_transfer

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
