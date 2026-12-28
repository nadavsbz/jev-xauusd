"""docs/prereg/research_t467.md (frozen gate). XAUUSD M5 (RF, server time). Entry/exit at M5 bar opens, same day, no overnight.
M1 long 01:00->09:00, M2 short 15:30->22:00, M3 sign(close 16:55 bar ... ) : fade the 16:30->17:00 move, hold 17:00->17:30.
Usage: py -3.12 research/scan/t467_gold_sessions.py [holdout]"""
import sys
import numpy as np, pandas as pd
from scipy import stats

X = pd.read_csv("data/derived/scan/m5/XAUUSD.csv")
X["t"] = pd.to_datetime(X.time, unit="s")
X = X.set_index("t")
O = X.open
days = O.index.normalize().unique()
HOLD = len(sys.argv) > 1 and sys.argv[1] == "holdout"
P = ("2022-01-01", "2025-12-31") if HOLD else ("2016-01-01", "2021-12-31")
COST, STRESS = 0.31, 0.51


def at(d, hh, mm):
    return O.get(d + pd.Timedelta(hours=int(hh), minutes=int(mm)))


rows = []
for d in days:
    if not (pd.Timestamp(P[0]) <= d <= pd.Timestamp(P[1])) or d.weekday() >= 5:
        continue
    a, b = at(d, 1, 0), at(d, 9, 0)
    if a is not None and b is not None:
        rows.append(("M1", d, b - a, a))
    a, b = at(d, 15, 30), at(d, 22, 0)
    if a is not None and b is not None:
        rows.append(("M2", d, -(b - a), a))
    p0, p1, p2 = at(d, 16, 30), at(d, 17, 0), at(d, 17, 30)
    if p0 is not None and p1 is not None and p2 is not None and p1 != p0:
        rows.append(("M3", d, -np.sign(p1 - p0) * (p2 - p1), p1))
R = pd.DataFrame(rows, columns=["m", "d", "pts", "px"])
R["gross"] = 1e4 * R.pts / R.px
R["net"] = 1e4 * (R.pts - COST) / R.px
R["stress"] = 1e4 * (R.pts - STRESS) / R.px
for m, g in R.groupby("m"):
    sh = g.net.mean() / g.net.std() * np.sqrt(252)
    yrs = g.groupby(g.d.dt.year).net.sum()
    t, p2 = stats.ttest_1samp(g.net, 0); p = p2 / 2 if t > 0 else 1 - p2 / 2
    if HOLD:
        ok = sh >= 0.5 and g.net.mean() > 0 and (yrs > 0).sum() >= 3
    else:
        ok = g.stress.mean() >= 2 and sh >= 0.8 and (yrs > 0).sum() >= 4 and p < 0.05 / 3
    print(f"{m}: n {len(g)} ({len(g) / len(yrs) / 12:.1f}/mo)  gross {g.gross.mean():+.2f}bp  net {g.net.mean():+.2f}bp  stress {g.stress.mean():+.2f}bp  "
          f"Sharpe {sh:+.2f}  p {p:.3f}  years+ {(yrs > 0).sum()}/{len(yrs)} " + " ".join(f"{y}:{v:+.0f}" for y, v in yrs.items()) + f"  -> {'PASS' if ok else 'FAIL'}")
