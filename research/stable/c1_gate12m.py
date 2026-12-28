"""Descriptive (K=0): how often would C1 pass the 21.12 paper-demo gate (12 months: net > 0, Sharpe >= 0.8, max DD <= 25%)
if 2020-2025 were the truth? Rolling 365-day windows (daily step) on the c1_rt daily closed balance (no floating: DD understated).
Usage: py -3.12 research/stable/c1_gate12m.py"""
import html, re
import numpy as np, pandas as pd
t = open("C:/MT5_JEV_TEST/c1_rt_2020_2025.htm", encoding="utf-16", errors="ignore").read(); out = []
for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
    c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
    if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[11]:
        out.append((pd.Timestamp(c[0][:10].replace(".", "-")), float(c[11].replace(" ", "").replace(",", ""))))
b = pd.DataFrame(out, columns=["d", "b"]).groupby("d").b.last()
b = b.reindex(pd.date_range(b.index[0], b.index[-1]), method="ffill")
r = b.pct_change().dropna()
print(f"full period: Sharpe {r.mean() / r.std() * np.sqrt(365):.2f}  CAGR {(b.iloc[-1] / b.iloc[0]) ** (365 / len(r)) - 1:.1%}")
res = []
for i in range(0, len(b) - 365):
    w = b.iloc[i:i + 366]; rr = w.pct_change().dropna()
    sh = rr.mean() / rr.std() * np.sqrt(365) if rr.std() > 0 else 0
    dd = (1 - w / w.cummax()).max(); ret = w.iloc[-1] / w.iloc[0] - 1
    res.append((ret > 0, sh >= 0.8, dd <= 0.25, sh, ret))
R = pd.DataFrame(res, columns=["pos", "sh", "dd", "sharpe", "ret"])
R["all"] = R.pos & R.sh & R.dd
print(f"windows {len(R)}: positive {R.pos.mean():.0%}  Sharpe>=0.8 {R.sh.mean():.0%}  DD<=25% {R.dd.mean():.0%}  ALL {R['all'].mean():.0%}")
print(f"12m Sharpe quantiles 10/50/90%: {R.sharpe.quantile([.1, .5, .9]).round(2).tolist()}  12m return 10/50/90%: {R.ret.quantile([.1, .5, .9]).round(3).tolist()}")
