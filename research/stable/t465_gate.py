"""Gate of docs/prereg/research_t465.md (frozen before the runs). Base: c1_rt_2020_2025 (research/stable/c1_rt_results.jsonl).
Usage: py -3.12 research/stable/t465_gate.py"""
import json, re


def load(p):
    R = {}
    for l in open(p, encoding="utf-8"):
        x = json.loads(l)
        if x.get("rc") == 0 and x.get("inputs_ok") and "summary" in x:
            v = list(x["summary"].values())
            R[x["report"]] = {"net": float(v[0].split(" ")[0].replace(",", "")),
                              "ddp": float(re.search(r"\(([\d.]+)%\)", v[3]).group(1)), "from": x["from"]}
    return R


B = load("research/stable/c1_rt_results.jsonl")["c1_rt_2020_2025"]
R = load("research/stable/t465_results.jsonl")
names = ["n_av060", "n_av090", "n_rb020", "n_rb040", "n_h1200", "n_h2000", "e_ms3000", "e_bar1", "s_2004", "s_2010"]
miss = [n for n in names if f"t465_{n}" not in R]
if miss:
    raise SystemExit(f"NO GATE: missing/invalid {miss}")
yrs = {"2020.01.01": 6.0, "2020.04.01": 5.75, "2020.10.01": 5.25}
cagr = lambda net, f: (1 + net / 120000) ** (1 / yrs[f]) - 1
bc = cagr(B["net"], "2020.01.01")
print(f"base: net {B['net']:,.0f} ({B['net'] / 1200:+.1f}%) CAGR {bc:.1%} DD {B['ddp']}%")
ok = {}
for n in names:
    r = R[f"t465_{n}"]; c = cagr(r["net"], r["from"])
    if n.startswith("n_"):
        ok[n] = r["net"] > 0 and r["net"] >= 0.5 * B["net"] and r["ddp"] <= 1.5 * B["ddp"]
    elif n == "e_ms3000":
        ok[n] = r["net"] >= 0.75 * B["net"] and r["ddp"] <= 1.25 * B["ddp"]
    elif n == "e_bar1":
        ok[n] = r["net"] >= 0.5 * B["net"] and r["ddp"] <= 1.5 * B["ddp"]
    else:
        ok[n] = c >= 0.5 * bc and r["ddp"] <= 1.5 * B["ddp"]
    print(f"{n:9s} net {r['net']:>10,.0f} ({r['net'] / 1200:+6.1f}%) CAGR {c:6.1%} DD {r['ddp']:5.2f}% -> {ok[n]}")
g1 = sum(ok[n] for n in names[:6]) >= 5 and all(R[f"t465_{n}"]["net"] > 0 for n in names[:6])
g2 = ok["e_ms3000"] and ok["e_bar1"]
g3 = ok["s_2004"] and ok["s_2010"]
print(f"G1 neighbours {g1}  G2 execution {g2}  G3 start date {g3} -> {'ROBUST (PASS)' if g1 and g2 and g3 else 'FAIL'}")
