"""docs/prereg/research_t469.md (frozen gate). Gold as an intraday haven after an extreme first NY hour in US500.
Server time = EET with EU DST (RF); ET via America/New_York. Usage: py -3.12 research/scan/t469_gold_haven.py [holdout]"""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
from scipy import stats

NY, SRV = ZoneInfo("America/New_York"), ZoneInfo("Europe/Athens")
HOLD = len(sys.argv) > 1 and sys.argv[1] == "holdout"
P = ("2022-01-01", "2025-12-31") if HOLD else ("2018-01-01", "2021-12-31")
COST, STRESS = 0.31, 0.51


def load(s):
    X = pd.read_csv(f"data/derived/scan/m5/{s}.csv")
    return pd.Series(X.open.values, index=pd.to_datetime(X.time, unit="s")).groupby(level=0).first()


G, U = load("XAUUSD"), load("US500Cash")


def srv(d, hh, mm):
    t = datetime(d.year, d.month, d.day, hh, mm, tzinfo=NY).astimezone(SRV).replace(tzinfo=None)
    return pd.Timestamp(t)


rows = []
for d in pd.bdate_range("2017-12-01", "2025-12-31"):
    u0, u1 = U.get(srv(d, 9, 30)), U.get(srv(d, 10, 30))
    g0, g1 = G.get(srv(d, 10, 30)), G.get(srv(d, 15, 55))
    if u0 is None or u1 is None:
        continue
    rows.append((d, u1 / u0 - 1, g0, g1))
R = pd.DataFrame(rows, columns=["d", "r", "g0", "g1"]).set_index("d")
R["p20"] = R.r.shift(1).rolling(250, min_periods=120).quantile(0.20)
R["p80"] = R.r.shift(1).rolling(250, min_periods=120).quantile(0.80)
R = R.loc[P[0]:P[1]].dropna(subset=["p20", "p80", "g0", "g1"])

months = (pd.Timestamp(P[1]) - pd.Timestamp(P[0])).days / 30.44
ok_all = True
for name, mask, sgn in (("S1 long after bottom-20%", R.r <= R.p20, 1), ("S2 short after top-20%", R.r >= R.p80, -1)):
    g = R[mask]
    pts = sgn * (g.g1 - g.g0)
    gross, net, stress = 1e4 * pts / g.g0, 1e4 * (pts - COST) / g.g0, 1e4 * (pts - STRESS) / g.g0
    per_year = len(g) / (months / 12)
    sh = net.mean() / net.std() * np.sqrt(per_year)
    p = stats.ttest_1samp(net, 0, alternative="greater").pvalue
    yrs = net.groupby(net.index.year).sum()
    c = [stress.mean() >= 2.0, sh >= 0.8, (yrs > 0).sum() >= 3, p < 0.05 / 2, len(g) / months >= 2.5]
    if HOLD:
        c = [sh >= 0.5, net.mean() > 0, (yrs > 0).sum() >= 3]
    print(f"{name}: n {len(g)} ({len(g) / months:.1f}/mo) gross {gross.mean():+.2f}bp net {net.mean():+.2f}bp "
          f"stress {stress.mean():+.2f}bp Sharpe {sh:+.2f} p {p:.3f} years+ {(yrs > 0).sum()}/{len(yrs)} -> "
          f"{'PASS' if all(c) else 'FAIL'} {c}")
    print("   by year (net bp sum): " + ", ".join(f"{y} {v:+.0f}" for y, v in yrs.items()))
