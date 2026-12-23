"""Yearly result of an MT5 tester report: balance at the last deal of each year (deals parser of research/bd_v19/deal_diff.py).
Usage: py -3.12 research/stable/c1d_years.py REPORT.htm DEPOSIT"""
import html
import re
import sys
import pandas as pd

t = open(sys.argv[1], encoding="utf-16", errors="ignore").read()
out = []
for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
    c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
    if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[11]:
        out.append((c[0], c[11]))
D = pd.DataFrame(out, columns=["time", "balance"])
D["balance"] = pd.to_numeric(D.balance.str.replace(" ", "").str.replace(",", ""), errors="coerce")
D = D.dropna(); D["y"] = D.time.str[:4]
prev = float(sys.argv[2])
for y, g in D.groupby("y"):
    e = g.balance.iloc[-1]; print(f"{y}: {100 * (e / prev - 1):+.1f}%  balance {e:,.0f}"); prev = e
