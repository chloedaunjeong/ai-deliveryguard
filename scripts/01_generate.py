"""Step 1: generate the simulated project records, validate them, write CSVs.

    python scripts/01_generate.py            # writes data/simulated/*.csv
    python scripts/01_generate.py --check    # only validate the existing CSVs
"""
import argparse

import _path  # noqa: F401
from deliveryguard import config
from deliveryguard.generate import build_tables, read_tables, write_tables
from deliveryguard.schema import assert_valid

p = argparse.ArgumentParser()
p.add_argument("--check", action="store_true", help="validate existing CSVs without regenerating")
p.add_argument("--seed", type=int, default=config.SEED)
args = p.parse_args()

tables = read_tables() if args.check else build_tables(args.seed)
assert_valid(tables)  # stops with a list of problems if anything is wrong
if not args.check:
    for path in write_tables(tables):
        print("wrote", path.relative_to(config.ROOT))
n = sum(len(df) for df in tables.values())
print(f"valid: {n} records across {len(tables)} record types, all marked simulated")
