"""python run.py --customers 20 --couriers 4"""
import argparse
import json

from eats.simulation import simulate

ap = argparse.ArgumentParser()
for k, d in dict(customers=12, couriers=3, restaurants=3, ticks=300, seed=0).items():
    ap.add_argument(f"--{k}", type=int, default=d)
print(json.dumps(simulate(**vars(ap.parse_args())), indent=2))
