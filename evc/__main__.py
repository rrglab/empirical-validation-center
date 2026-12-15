import argparse
import json
from .core import run

p = argparse.ArgumentParser(description='Empirical Validation Center')
p.add_argument('protocol')
p.add_argument('evidence')
p.add_argument('--out', default='result.json')
a = p.parse_args()
print(json.dumps(run(a.protocol, a.evidence, a.out), indent=2))
