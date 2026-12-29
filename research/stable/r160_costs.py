"""Descriptive only, not a gate (Muse 29.12 13:30): cost sensitivity of Grok's R160 and of the C1+I2 + R160 x0.5 overlay.
R160's curve is already net of 5bp per side + 6%/yr long swap (Grok). Commission for stock CFDs on the demo server is UNKNOWN
(not readable via API; public reviews range from 0 to ~0.02$/share, R StocksTrader markup "never above 0.3%").
Scenarios: all-in cost per side (spread/2 + commission + slippage) of 5 (as booked), 15, 30, 50 bp; the extra cost above 5bp
is charged on every entry and every exit day of the basket (in_market 0->1 and 1->0).
Not modelled: dividends (broker bars are unadjusted, so R160 omits long dividend adjustments: conservative), corporate events.
Minimum size on the demo server: 0.01 lot = 1 share for all 49 (contract 100).
Usage: py -3.12 research/stable/r160_costs.py"""
import os, sys
import numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, "research/stable")
import r160_portfolio as rp   # prints its correlations on import; we reuse F (full calendar), base, rep

e = pd.read_csv("docs/agents/grok_data/t17_review/r160_daily_equity.csv", index_col=0, parse_dates=True)
flip = e.in_market.diff().abs().fillna(0).reindex(rp.F.index).fillna(0)   # 1 on entry and exit days
yrs = (rp.F.index[-1] - rp.F.index[0]).days / 365.25
print(f"\n=== cost sensitivity: {int(flip.sum())} entry+exit days over {yrs:.1f}y ({flip.sum() / yrs:.1f}/yr)")
for c in (5, 15, 30, 50):
    r = rp.F.r160 - flip * (c - 5) / 1e4
    print(f"--- all-in {c} bp per side")
    for a, b, tag in (("2020", "2026-10-30", "2020-10.2026"), ("2022", "2026-10-30", "holdout 2022+")):
        rp.rep(r, f"R160 {tag}", a, b)
        rp.rep(rp.base + 0.5 * r, f"C1+I2 +0.5 R160 {tag}", a, b)
