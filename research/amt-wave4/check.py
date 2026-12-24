"""AGID candidate-set calibration. No API calls or production addresses."""
from fractions import Fraction
from itertools import product


def rates(hits, wrong, missing):
    inside = hits + wrong
    all_cases = inside + missing
    conditional = Fraction(hits, inside) if inside else None
    global_rate = Fraction(hits, all_cases) if all_cases else None
    return conditional, global_rate


def test():
    assert rates(1, 1, 2) == (Fraction(1, 2), Fraction(1, 4))
    assert rates(0, 0, 1) == (None, 0)
    assert rates(0, 0, 0) == (None, None)
    for h, w, m in product(range(11), repeat=3):
        q, r = rates(h, w, m)
        if q is not None:
            assert r == q * Fraction(h + w, h + w + m)
            assert (r == q) == (m == 0 or h == 0)
    return 11**3


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    print("PASS", test())
