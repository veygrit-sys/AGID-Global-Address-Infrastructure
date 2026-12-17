"""Two-level partition decisions with per-parent migration costs."""
from itertools import product

DIGITS = "0123456789abcdef"


def compare(series, switch):
    # All parents start unsplit. No terminal fee or requirement to merge.
    def cost(bits):
        return sum(row[b] + switch*(a != b)
                   for row, a, b in zip(series, (0,)+bits[:-1], bits, strict=True))

    best = [0, float("inf")]
    for row in series:
        best = [row[b]+min(best[b], best[1-b]+switch) for b in (0, 1)]
    optimum, pattern = min((cost(bits), bits) for bits in product((0, 1), repeat=len(series)))
    assert optimum == min(best)
    fixed = min(cost((bit,)*len(series)) for bit in (0, 1))
    greedy = cost(tuple(int(b<a) for a,b in series))
    stay = 0
    decisions = []
    for row in series:
        if row[1-stay]+switch < row[stay]:
            stay = 1-stay
        decisions.append(stay)
    now = cost(tuple(decisions))
    assert optimum <= min(greedy, fixed, now)
    return dict(offline=optimum, fixed=fixed, greedy=greedy, immediate=now,
                switches=sum(a!=b for a,b in zip((0,)+pattern[:-1], pattern)))


def simulate(table, schedules, fee, switch):
    rows = []
    for name, schedule in schedules.items():
        totals = {}
        for p in DIGITS:
            seq = [(table[s][p]+fee, sum(table[s][p+d]+fee for d in DIGITS)) for s in schedule]
            result = compare(seq, switch)
            for key, n in result.items():
                totals[key] = totals.get(key, 0)+n
        rows.append(dict(schedule=name, fee=fee, switch_cost=switch, **totals))
    return rows


SCHEDULES = {"steady":"aaaaaaaa", "alternating":"abababab",
             "two_runs":"aaaabbbb", "drifting":"abccbaad"}


def study():
    table = {}
    for s in "abcd":
        # Sixteen requests per cell and 128 update units per epoch.
        units = {a+b:(int(int(b,16)<8) if s=="d" else 8*int(a==s))
                 for a in DIGITS for b in DIGITS}
        assert sum(units.values()) == 128
        def charge(p):
            group = [k for k in units if k.startswith(p)]
            return 16*len(group)*(64+32*sum(units[k] for k in group))
        table[s] = {p:charge(p) for p in list(DIGITS)+list(units)}
    rows = [row for fee in (4096, 32768) for switch in (0, 131072, 655360, 1048576)
            for row in simulate(table, SCHEDULES, fee, switch)]
    return {"rows":rows, "periods":8, "paths_checked":len(rows)*16*2**8}


if __name__=="__main__":
    import sys,json
    from pathlib import Path
    if not __debug__:
        raise SystemExit("run without -O")
    data=study()
    if "--check" in sys.argv:
        assert data==json.loads(Path(__file__).with_name("results.json").read_text())
        print("PASS")
    else:
        print(json.dumps(data,indent=2,sort_keys=True))
