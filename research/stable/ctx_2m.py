"""Descriptive (K=0): where does the demo's 1.11-28.12.2026 result (C1+I2 on one 40,000 account, +10.9%) sit among all
58-day windows of 2020-2025 in the tester with the demo's own .set files? Daily closed balance (no floating).
Combined = sum of the two P&L paths on 40,000 (both bots share one account in the demo).
Usage: py -3.12 research/stable/ctx_2m.py"""
import html, re
import numpy as np, pandas as pd

DEMO, DAYS, DEP = 0.109, 58, 40000


def bal(rep):
    t = open(f"C:/MT5_JEV_TEST/{rep}.htm", encoding="utf-16", errors="ignore").read(); out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[11]:
            out.append((pd.Timestamp(c[0][:10].replace(".", "-")), float(c[11].replace(" ", "").replace(",", ""))))
    b = pd.DataFrame(out, columns=["d", "b"]).groupby("d").b.last()
    return b.reindex(pd.date_range("2020-01-01", "2025-12-31"), method="ffill").fillna(DEP)


C, I = bal("ctx_c1_x15_2020_2025"), bal("ctx_i2_x15_2020_2025")
for name, b in (("C1", C), ("I2", I), ("C1+I2", C + I - DEP)):
    w = (b / b.shift(DAYS) - 1).dropna()
    yr = b.groupby(b.index.year).last() / b.groupby(b.index.year).first() - 1
    print(f"{name}: 6y {b.iloc[-1] / DEP - 1:+.1%}, CAGR {(b.iloc[-1] / DEP) ** (1 / 6) - 1:.1%}, maxDD(bal) {(1 - b / b.cummax()).max():.1%}; "
          f"{DAYS}-day windows: median {w.median():+.1%}, p10 {w.quantile(.1):+.1%}, p90 {w.quantile(.9):+.1%}, "
          f"negative {(w < 0).mean():.0%}")
    if name == "C1+I2":
        print(f"  demo {DEMO:+.1%} is at percentile {(w < DEMO).mean():.0%} of {len(w)} windows")
        print("  by year: " + ", ".join(f"{y} {v:+.1%}" for y, v in yr.items()))

# Muse task 1 (28.12): max drawdown inside each 58-day window (daily closed balance), combined C1+I2
b = C + I - DEP
wdd = pd.Series([(1 - b.iloc[i:i + DAYS + 1] / b.iloc[i:i + DAYS + 1].cummax()).max() for i in range(len(b) - DAYS)])
print(f"C1+I2 max DD inside a {DAYS}-day window: median {wdd.median():.1%}, p90 {wdd.quantile(.9):.1%}, max {wdd.max():.1%}")
print("note: overlapping windows are not independent (2,134 windows ~ 37 independent 58-day blocks); 2020-2025 was seen when the"
      " candidates were chosen -> context for the demo's result, not independent evidence and not a basis for leverage")
