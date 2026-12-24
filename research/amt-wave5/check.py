"""住所写像論 第2巻。二つの地理タイルを合算すると候補漏れの集中を見落とす合成試験。
候補外への強制選択は誤り。タイルごとの誤り率が変わらず、構成比だけが変わる場合を扱う。
"""
from fractions import Fraction
from itertools import product


def test():
    # Each tile has four cases. W is wrong inside the candidates, M is missing.
    rows = ["H" * (4 - w - m) + "W" * w + "M" * m
            for w in range(5) for m in range(5 - w)]
    checked = missed = 0
    for a, b in product(rows, repeat=2):
        def risk(row):
            inside = 4 - row.count("M")
            omission = Fraction(4 - inside, 4)
            wrong = Fraction(row.count("W"), inside) if inside else 0
            return 1 - (1 - omission) * (1 - wrong)

        # Tile A's deployment share lies in [1/4, 3/4]. Compare the endpoint
        # bound with direct replay of all nine mixes on the 1/16 grid.
        ra, rb = risk(a), risk(b)
        worst = max((3 * ra + rb) / 4, (ra + 3 * rb) / 4)
        actual = [Fraction(sum(c != "H" for c in a * n + b * (16 - n)), 64)
                  for n in range(4, 13)]
        assert max(actual) == worst
        if actual[4] <= Fraction(1, 4) < worst:
            missed += 1
        if (a, b) == ("HHHH", "HHMM"):
            assert actual[4] == Fraction(1, 4) and worst == Fraction(3, 8)
        checked += 1
    assert checked == 225 and missed == 6
    return {"tile_pairs": checked, "mixes_checked": 9 * checked,
            "pooled_pass_shift_fail": missed}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    print("PASS", test())
