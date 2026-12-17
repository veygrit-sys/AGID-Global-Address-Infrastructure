"""Reproducible 16-way grid experiment using synthetic counters only."""
from itertools import product
from pathlib import Path
import json
import sys

DIGITS = "0123456789abcdef"


def layout(mode, fee, minimum):
    # There are sixteen possible requests per terminal cell.
    units = {a+b: (8 if a == "0" else 0) if mode == "clustered" else
             (int(int(b, 16) < 8) if mode == "spread" else
              (6 if a == "0" else 2 if a == "c" else 0)) for a in DIGITS for b in DIGITS}
    assert sum(units.values()) == 128

    def charge(p):
        cells = [k for k in units if k.startswith(p)]
        n = 16 * len(cells)
        return n * (64 + 32 * sum(units[k] for k in cells)) + fee if n >= minimum else float("inf")

    def solve(p):
        one = (charge(p), [p])
        if len(p) == 2:
            return one
        parts = [solve(p+d) for d in DIGITS]
        split = (sum(c for c, _ in parts), [q for _, group in parts for q in group])
        return min(one, split, key=lambda item: (item[0], len(item[1])))

    cost, frontier = solve("")
    assert all(sum(k.startswith(p) for p in frontier) == 1 for k in units)
    assert min(16**(3-len(p)) for p in frontier) >= minimum
    fixed = [charge(""), sum(charge(d) for d in DIGITS), sum(charge(k) for k in units)]
    choices = [(charge(a), sum(charge(a+b) for b in DIGITS)) for a in DIGITS]
    brute = min(fixed[0], min(sum(config) for config in product(*choices)))
    assert cost == brute and cost <= min(fixed)
    return dict(mode=mode, fee=fee, minimum=minimum, cost=cost, fixed_best=min(fixed),
                groups=len(frontier), gain=min(fixed)-cost)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Remove -O for verification")
    rows = [layout(mode, fee, k) for mode, fee, k in product(
        ("clustered", "spread", "mixed"), (0, 1024, 8192, 65536), (16, 32))]
    if "--check" in sys.argv:
        assert rows == json.loads(Path(__file__).with_name("results.json").read_text())
        print("PASS", len(rows), "cases", 65537*len(rows), "candidate cuts including infeasible ones")
    else:
        print(json.dumps(rows, indent=2))
