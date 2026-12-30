"""Descriptive only, not a gate: does Grok's t17-R160 (US new home sales timer, long/cash on a 49-stock basket) add to C1+I2?
Inputs (no re-run, no tuning):
  R160: docs/agents/grok_data/t17_review/r160_daily_equity.csv (Grok export 29.12, sha256 b18794fe...; net of 5bp fee + 6%/yr swap)
  C1  : data/derived/c1_equity/c1_ecn_av15_full_equity.csv (AssetVol 0.15, ECN, continuous tester run)
  I2  : C:/MT5_JEV_TEST/in2dst_t_YYYY.htm (I2 base, RF-ECN real ticks, one run a year from 120K; flat every night)
Portfolio base = 0.5 C1 + 0.5 I2 rebalanced every calendar day (as portfolio_x15.py); Sharpe annualised sqrt(365). Adds R160 as a third sleeve at fixed weights.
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
          f"Sh {x.mean() / x.std() * np.sqrt(365):5.2f} MDD {(eq / eq.cummax() - 1).min() * 100:6.1f}% neg-mo {(m < 0).mean() * 100:3.0f}% |",
          " ".join(f"{int(k) % 100:02d}:{v:+.0f}" for k, v in y.items()))

r = pd.read_csv("docs/agents/grok_data/t17_review/r160_daily_equity.csv", index_col=0, parse_dates=True).equity_net.pct_change().dropna()
c = pd.read_csv("data/derived/c1_equity/c1_ecn_av15_full_equity.csv", index_col=0, parse_dates=True).equity.pct_change().dropna()
c = c.groupby(c.index.normalize()).apply(lambda z: (1 + z).prod() - 1)
i = i2_daily(); i = i.groupby(i.index).sum()
# Codex P2 (#49): weights are applied on the FULL calendar (C1 trades weekends), with 0 return for a sleeve that does not
# trade that day; daily rebalancing therefore happens every calendar day and weekend troughs stay in the drawdown.
cal = pd.date_range("2020-01-02", "2026-10-30", freq="D")
F = pd.DataFrame(dict(r160=r.reindex(cal), c1=c.reindex(cal), i2=i.reindex(cal))).fillna(0)
base = 0.5 * F.c1 + 0.5 * F.i2
# correlations only: everything folded onto R160 trading days AFTER weighting (compounded), so no zero-padding bias
grp = pd.Series(r.index.searchsorted(cal), index=cal)          # each calendar day -> next R160 trading day
fold = lambda x: (1 + x).groupby(grp.values).prod().rename(lambda k: r.index[k] if k < len(r) else pd.NaT) - 1
D = pd.DataFrame(dict(r160=fold(F.r160), c1=fold(F.c1), i2=fold(F.i2), base=fold(base))).dropna()
M = (1 + pd.concat([F, base.rename("base")], axis=1)).resample("ME").prod() - 1
print(f"calendar {cal[0]:%Y-%m-%d} .. {cal[-1]:%Y-%m-%d}, {len(cal)} days; {len(D)} R160 days for daily corr")
print("daily corr (R160 days, folded after weighting):\n", D.corr().round(2).to_string())
print("monthly corr R160 vs base:", round(M.r160.corr(M.base), 2), " vs C1:", round(M.r160.corr(M.c1), 2), " vs I2:", round(M.r160.corr(M.i2), 2))
if __name__ == "__main__":
  for a, b, tag in (("2020", "2026-10-30", "2020-10.2026"), ("2022", "2026-10-30", "R160 holdout 2022+")):
    print(f"--- {tag}")
    rep(F.r160, "R160 alone", a, b); rep(base, "C1+I2 50/50", a, b)
    for w in (0.2, 1 / 3, 0.5):
        rep((1 - w) * base + w * F.r160, f"C1+I2 + R160 w={w:.2f}", a, b)
    rep(base + 0.5 * F.r160, "C1+I2 + R160 overlay 0.5", a, b)
