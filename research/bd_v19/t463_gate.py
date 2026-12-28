"""Gate of docs/prereg/research_t463.md: drawdown, net ratio, net ratio without each arm's worst day (daily balance change).
Usage: py -3.12 research/bd_v19/t463_gate.py"""
import html
import json
import re
import pandas as pd


def daily(p):
    t = open(p, encoding="utf-16", errors="ignore").read(); out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[11]:
            out.append((c[0][:10], float(c[11].replace(" ", "").replace(",", ""))))
    d = pd.DataFrame(out, columns=["d", "b"]).groupby("d").b.last()
    ch = d.diff(); ch.iloc[0] = d.iloc[0] - 120000
    return d.iloc[-1] - 120000, ch


S = {}
for l in open("research/bd_v19/equiv_results.jsonl", encoding="utf-8"):
    x = json.loads(l)
    if x["report"] in ("v19e_base", "v19e_h1119") and "summary" in x:
        S[x["report"]] = float(list(x["summary"].values())[3].split(" ")[0].replace(",", ""))
(nb, cb), (nh, chh) = daily("C:/MT5_JEV_TEST/v19e_base.htm"), daily("C:/MT5_JEV_TEST/v19e_h1119.htm")
c1 = S["v19e_h1119"] <= S["v19e_base"] * 2 / 3
c2 = nh >= 0.7 * nb
c3 = (nh - chh.min()) >= 0.7 * (nb - cb.min())
print(f"equity DD: 2/21 {S['v19e_base']:,.0f}  11/19 {S['v19e_h1119']:,.0f}  -> cond1 {c1}")
print(f"net: 2/21 {nb:,.0f}  11/19 {nh:,.0f}  ratio {nh / nb:.3f} -> cond2 {c2}")
print(f"worst day: 2/21 {cb.idxmin()} {cb.min():,.0f}  11/19 {chh.idxmin()} {chh.min():,.0f}; ratio without it {(nh - chh.min()) / (nb - cb.min()):.3f} -> cond3 {c3}")
print("GATE:", "PASS" if c1 and c2 and c3 else "FAIL")
