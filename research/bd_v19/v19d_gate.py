"""Gate of docs/prereg/research_v19_inject.md part E: lost trailing, injected failures, RESTORE and RESTORE_LOOSE per run.
Usage: py -3.12 research/bd_v19/v19d_gate.py FILES_DIR PREFIX..."""
import sys
import pandas as pd

d = sys.argv[1]
for p in sys.argv[2:]:
    E = pd.read_csv(f"{d}/{p}_events.csv", usecols=range(7), on_bad_lines="skip")
    E = E[E.side.isin(["buy", "sell"])]
    n = 0
    for side, g in E.groupby("side", sort=False):
        trail = False
        for k, det in zip(g.kind, g.detail.astype(str)):
            if k == "OPEN":
                trail = False
            elif k == "TRAIL_ON":
                trail = True
            elif k == "ADD" and trail:
                n += 1; trail = False
            elif k == "CLOSE_SIDE" and det.endswith("left 0"):
                trail = False
    inj = int(E.detail.astype(str).str.contains("injected").sum())
    C = pd.read_csv(f"{d}/{p}_chains.csv")
    print(f"{p}: lost trailing {n}, injected logged {inj}, RESTORE {(E.kind == 'RESTORE').sum()}, "
          f"RESTORE_LOOSE {(E.kind == 'RESTORE_LOOSE').sum()}, chains {len(C)}, result {C.result.sum():,.0f}")
