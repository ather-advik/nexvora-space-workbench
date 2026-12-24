import argparse,csv,json
from pathlib import Path
import numpy as np
from .transit import inject,search
from .studies import transit_gap_noise_sweep,export_transit_sweep

def main():
 p=argparse.ArgumentParser(description="Reproducible synthetic transit-recovery benchmark"); p.add_argument("--trials",type=int,default=12); p.add_argument("--seed",type=int,default=2026); p.add_argument("--csv",default="benchmark.csv"); p.add_argument("--json",default="benchmark.json"); a=p.parse_args()
 if a.trials<1: p.error("--trials must be positive")
 rows=[]; t=np.arange(0,27,.0204)
 for i in range(a.trials):
  drop=(i%4)*.10; tt,yy=inject(t,dropout=drop,downlink_period_d=1.0,downlink_duration_d=.08,seed=a.seed+i); fit=search(tt,yy); rows.append({"trial":i,"seed":a.seed+i,"random_dropout":drop,"recovered_period_d":fit["period_d"],"true_period_d":3.0,"abs_error_d":abs(fit["period_d"]-3.0),"depth_ppm":fit["depth_ppm"]})
 with open(a.csv,"w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
 manifest={"method":"Astropy BoxLeastSquares, synthetic Gaussian noise 500 ppm","seed":a.seed,"trials":a.trials,"recovery_within_0.1d":sum(r["abs_error_d"]<.1 for r in rows)/len(rows),"rows":rows}
 Path(a.json).write_text(json.dumps(manifest,indent=2),encoding="utf-8"); print(json.dumps({k:v for k,v in manifest.items() if k!="rows"},indent=2))
if __name__=="__main__": main()

def sweep_main():
 p=argparse.ArgumentParser(description="Transit gap/noise/seeds sensitivity study with Astropy BLS")
 p.add_argument("--seeds-per-cell",type=int,default=20);p.add_argument("--seed-base",type=int,default=42000)
 p.add_argument("--csv",default="transit-sweep.csv");p.add_argument("--json",default="transit-sweep.json");a=p.parse_args()
 m=transit_gap_noise_sweep(a.seeds_per_cell,a.seed_base);export_transit_sweep(m,a.csv,a.json)
 print(json.dumps({k:v for k,v in m.items() if k!="rows"},indent=2))
