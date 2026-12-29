"""Descriptive only, not a gate: does Grok's t17-R160 (US new home sales timer, long/cash on a 49-stock basket) add to C1+I2?
Inputs (no re-run, no tuning):
  R160: docs/agents/grok_data/t17_review/r160_daily_equity.csv (Grok export 29.12, sha256 b18794fe...; net of 5bp fee + 6%/yr swap)
  C1  : data/derived/c1_equity/c1_ecn_av15_full_equity.csv (AssetVol 0.15, ECN, continuous tester run)
  I2  : C:/MT5_JEV_TEST/in2dst_t_YYYY.htm (I2 base, RF-ECN real ticks, one run a year from 120K; flat every night)
Portfolio base = 0.5 C1 + 0.5 I2 rebalanced daily (as portfolio_x15.py). Adds R160 as a third sleeve at fixed weights.
Usage: py -3.12 research/stable/r160_portfolio.py"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, "research/btc"); from guardian_sim import deals

os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

def i2_daily():
    out = []
    for y in range(2020, 2027):
        x = deals(f"C:/MT5_JEV_TEST/in2dst_t_{y}.htm"); x = x[x.symbol == ".USTECHCash"]
        x["day"] = pd.to_datetime(x.t, unit="s").dt.normalize()
        pnl = (x.profit + x.swap + x.commission).groupby(x.day).sum()
        eq = 120000 + pnl.cumsum(); out.append(pnl / eq.shift(1).fillna(120000))
    return pd.concat(out)

def rep(x, nm, a, b):
    x = x.loc[a:b]; eq = (1 + x).cumprod(); yrs = (x.index[-1] - x.index[0]).days / 365.25
    y = x.groupby(x.index.year).apply(lambda z: (1 + z).prod() - 1) * 100
    m = (1 + x).resample("ME").prod() - 1
    print(f"{nm:26s} CAGR {(eq.iloc[-1] ** (1 / yrs) - 1) * 100:6.1f}% mo {((eq.iloc[-1]) ** (1 / (yrs * 12)) - 1) * 100:5.2f}% "
          f"Sh {x.mean() / x.std() * np.sqrt(252):5.2f} MDD {(eq / eq.cummax() - 1).min() * 100:6.1f}% neg-mo {(m < 0).mean() * 100:3.0f}% |",
          " ".join(f"{int(k) % 100:02d}:{v:+.0f}" for k, v in y.items()))

r = pd.read_csv("docs/agents/grok_data/t17_review/r160_daily_equity.csv", index_col=0, parse_dates=True).equity_net.pct_change().dropna()
c = pd.read_csv("data/derived/c1_equity/c1_ecn_av15_full_equity.csv", index_col=0, parse_dates=True).equity.pct_change().dropna()
c = c.groupby(c.index.normalize()).apply(lambda z: (1 + z).prod() - 1)
i = i2_daily()
idx = r.index                                    # R160 trading days (US); C1 weekend returns folded into the next R160 day
c = (1 + c).cumprod().reindex(idx.union(c.index)).ffill().reindex(idx).pct_change()
i = i.groupby(i.index).sum().reindex(idx).fillna(0)
D = pd.DataFrame(dict(r160=r, c1=c, i2=i)).dropna().loc["2020-01-02":"2026-10-30"]
base = 0.5 * D.c1 + 0.5 * D.i2
M = (1 + pd.concat([D, base.rename("base")], axis=1)).resample("ME").prod() - 1
print(f"overlap {D.index[0]:%Y-%m-%d} .. {D.index[-1]:%Y-%m-%d}, {len(D)} days")
print("daily corr:\n", D.assign(base=base).corr().round(2).to_string())
print("monthly corr R160 vs base:", round(M.r160.corr(M.base), 2), " vs C1:", round(M.r160.corr(M.c1), 2), " vs I2:", round(M.r160.corr(M.i2), 2))
for a, b, tag in (("2020", "2026-10-30", "2020-10.2026"), ("2022", "2026-10-30", "R160 holdout 2022+")):
    print(f"--- {tag}")
    rep(D.r160, "R160 alone", a, b); rep(base, "C1+I2 50/50", a, b)
    for w in (0.2, 1 / 3, 0.5):
        rep((1 - w) * base + w * D.r160, f"C1+I2 + R160 w={w:.2f}", a, b)
    rep(base + 0.5 * D.r160, "C1+I2 + R160 overlay 0.5", a, b)
