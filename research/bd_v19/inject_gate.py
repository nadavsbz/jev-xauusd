"""Gate of docs/prereg/research_v19_inject.md: count 'lost trailing' (TRAIL_ON then ADD on the same side before the chain ends).
Usage: py -3.12 research/bd_v19/inject_gate.py FILES_DIR"""
import sys
import pandas as pd

d = sys.argv[1]


def lost(prefix):
    E = pd.read_csv(f"{d}/{prefix}_events.csv", usecols=range(7), on_bad_lines="skip")
    E = E[E.side.isin(["buy", "sell"])]
    n, inj = 0, int(E.detail.astype(str).str.contains("injected").sum())
    for side, g in E.groupby("side", sort=False):
        trail = False
        for k, det in zip(g.kind, g.detail.astype(str)):
            if k == "OPEN":
                trail = False                      # a new chain on this side
            elif k == "TRAIL_ON":
                trail = True
            elif k == "ADD" and trail:
                n += 1; trail = False              # count each lost trailing once
            elif k == "CLOSE_SIDE" and det.endswith("left 0"):
                trail = False
    C = pd.read_csv(f"{d}/{prefix}_chains.csv")
    return n, inj, len(C), C.result.sum(), C.close_reason.value_counts().to_dict()


fx, cp = lost("injfix"), lost("injcmp")
for name, r in (("fix", fx), ("compat", cp)):
    print(f"{name}: lost trailing {r[0]}, injected failures logged {r[1]}, chains {r[2]}, result {r[3]:,.0f}, reasons {r[4]}")
g1, g2, g3 = fx[0] == 0, cp[0] > 0, fx[1] > 0
print(f"1) fix lost == 0: {g1}   2) compat lost > 0: {g2}   3) injected logged: {g3}")
print("GATE:", "PASS" if g1 and g2 and g3 else "FAIL")
