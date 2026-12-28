"""Descriptive part of docs/prereg/research_t464.md: max open lots per side and max single lot, per arm and year (from report deals).
Usage: py -3.12 research/bd_v19/t464_lots.py"""
import html, re
for a in ("a221", "b1119", "c1119x"):
    out = []
    for y in range(2017, 2026):
        t = open(f"C:/MT5_JEV_TEST/t464_{y}_{a}.htm", encoding="utf-16", errors="ignore").read()
        side = {"buy": 0.0, "sell": 0.0}; mx = {"buy": 0.0, "sell": 0.0}; ml = 0.0
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
            c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[3] in ("buy", "sell") and c[4] in ("in", "out"):
                v = float(c[5])
                if c[4] == "in":
                    side[c[3]] += v; mx[c[3]] = max(mx[c[3]], side[c[3]]); ml = max(ml, v)
                else:  # an out deal of type sell closes a buy position and vice versa
                    s = "buy" if c[3] == "sell" else "sell"; side[s] = max(0.0, side[s] - v)
        out.append(f"{y}: buy {mx['buy']:.2f} sell {mx['sell']:.2f} single {ml:.2f}")
    print(a, " | ".join(out))
