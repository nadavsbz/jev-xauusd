"""Gate of docs/prereg/research_t464.md (frozen before the runs). Arms vs control A (2/21), yearly runs 2017-2025, 120,000 each.
Usage: py -3.12 research/bd_v19/t464_gate.py"""
import html, json, re
import pandas as pd

YEARS = range(2017, 2026)
ARMS = ("a221", "b1119", "c1119x")


def daily(p):
    t = open(p, encoding="utf-16", errors="ignore").read(); out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[11]:
            out.append((c[0][:10], float(c[11].replace(" ", "").replace(",", ""))))
    if not out:
        return pd.Series(dtype=float)
    d = pd.DataFrame(out, columns=["d", "b"]).groupby("d").b.last()
    ch = d.diff(); ch.iloc[0] = d.iloc[0] - 120000
    return ch


R = {}
for l in open("research/bd_v19/t464_results.jsonl", encoding="utf-8"):
    x = json.loads(l)
    if x.get("report", "").startswith("t464_") and x.get("rc") == 0 and x.get("inputs_ok") and "summary" in x:
        v = list(x["summary"].values())
        R[x["report"]] = {"net": float(v[0].split(" ")[0].replace(",", "")),
                          "dd": float(v[3].split(" ")[0].replace(",", "")),
                          "ddp": float(re.search(r"\(([\d.]+)%\)", v[3]).group(1))}
miss = [f"t464_{y}_{a}" for y in YEARS for a in ARMS if f"t464_{y}_{a}" not in R]
if miss:
    raise SystemExit(f"NO GATE: {len(miss)} runs missing/invalid: {miss}")

S = {}
for a in ARMS:
    net = {y: R[f"t464_{y}_{a}"]["net"] for y in YEARS}
    ch = pd.concat([daily(f"C:/MT5_JEV_TEST/t464_{y}_{a}.htm") for y in YEARS])
    S[a] = {"net": net, "N": sum(net.values()), "D": sum(R[f"t464_{y}_{a}"]["dd"] for y in YEARS),
            "maxddp": max(R[f"t464_{y}_{a}"]["ddp"] for y in YEARS), "pos": sum(v > 0 for v in net.values()),
            "worst": ch.min(), "worstd": ch.idxmin(), "besty": max(net, key=net.get)}
    S[a]["N_nowd"] = S[a]["N"] - S[a]["worst"]
    S[a]["N_noby"] = S[a]["N"] - net[S[a]["besty"]]

print("year  " + "  ".join(f"{a:>22}" for a in ARMS))
for y in YEARS:
    print(y, "  ".join(f"{R[f't464_{y}_{a}']['net']:>11,.0f} {R[f't464_{y}_{a}']['ddp']:>6.1f}%DD" for a in ARMS))
for a in ARMS:
    s = S[a]
    print(f"{a}: sum net {s['N']:,.0f}  sum eqDD {s['D']:,.0f}  max DD% {s['maxddp']}  pos years {s['pos']}/9  "
          f"worst day {s['worstd']} {s['worst']:,.0f}  best year {s['besty']}")

A = S["a221"]
tol = lambda base: base - 0.3 * abs(base)
B = S["b1119"]
b1 = B["D"] <= A["D"] * 2 / 3
b2 = B["N"] >= tol(A["N"])
b3 = B["N_nowd"] >= tol(A["N_nowd"]) and B["N_noby"] >= tol(A["N_noby"])
b4 = B["pos"] >= A["pos"]
print(f"B: (1) DD {b1}  (2) net {b2}  (3) no-one-event {b3}  (4) years {b4}  -> {'PASS' if b1 and b2 and b3 and b4 else 'FAIL'}")
C = S["c1119x"]
c1 = C["D"] <= A["D"] and C["maxddp"] <= A["maxddp"]
c2 = C["N"] > A["N"]
c3 = C["N_nowd"] > A["N_nowd"] and C["N_noby"] > A["N_noby"]
c4 = C["pos"] >= A["pos"]
print(f"C: (1) DD {c1}  (2) net {c2}  (3) no-one-event {c3}  (4) years {c4}  -> {'PASS' if c1 and c2 and c3 and c4 else 'FAIL'}")
