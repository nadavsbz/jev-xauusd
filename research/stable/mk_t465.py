"""Queue of docs/prereg/research_t465.md: robustness of the frozen official C1 (c1_ecn_x15 inputs), RF ECN real ticks,
120,000, 1:100. Base = c1_rt_2020_2025 (already run). One change per run.
Usage: py -3.12 research/stable/mk_t465.py -> research/stable/q_t465.json"""
import json
BASE = {"Symbols": "BTCUSD,ETHUSD", "RebalPct": "0.30", "AssetVol": "0.075", "DelayBars": "0", "LongShare": "0.5"}
RUNS = [("n_av060", {"AssetVol": "0.06"}, "2020.01.01", 0), ("n_av090", {"AssetVol": "0.09"}, "2020.01.01", 0),
        ("n_rb020", {"RebalPct": "0.20"}, "2020.01.01", 0), ("n_rb040", {"RebalPct": "0.40"}, "2020.01.01", 0),
        ("n_h1200", {"History": "1200"}, "2020.01.01", 0), ("n_h2000", {"History": "2000"}, "2020.01.01", 0),
        ("e_ms3000", {}, "2020.01.01", 3000), ("e_bar1", {"DelayBars": "1"}, "2020.01.01", 0),
        ("s_2004", {}, "2020.04.01", 0), ("s_2010", {}, "2020.10.01", 0)]
J = []
for name, ov, start, delay in RUNS:
    j = {"name": "Robo ECN demo", "symbol": "BTCUSD", "period": "H1", "deposit": 120000, "leverage": 100, "base_set": "c1.set",
         "from": start, "to": "2025.12.31", "expert": "Jev\\CryptoTrend_C1.ex5", "report": f"t465_{name}", "model": 4,
         "overrides": dict(BASE, **ov)}
    if delay:
        j["delay"] = delay
    J.append(j)
json.dump(J, open("research/stable/q_t465.json", "w"), indent=1)
print(len(J), "jobs")
