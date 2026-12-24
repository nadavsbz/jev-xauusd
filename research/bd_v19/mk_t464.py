"""Queue of docs/prereg/research_t464.md: v19e, RF real ticks, one run per calendar year 2017-2025 (120,000 start, floor from Jan 1),
three arms: A = 2/21 (control), B = 11/19 same lot, C = 11/19 lot x2.5 (Autolotsize 2400) with MaxLotMult 5.3.
Usage: py -3.12 research/bd_v19/mk_t464.py  -> research/bd_v19/q_t464.json"""
import json
ARMS = {"a221": ("2", "21", "6000", "0"), "b1119": ("11", "19", "6000", "0"), "c1119x": ("11", "19", "2400", "5.3")}
J = []
for y in range(2017, 2026):
    for arm, (sh, eh, al, mlm) in ARMS.items():
        J.append({"name": "Black Dragon 3", "symbol": "XAUUSD", "period": "M15", "deposit": 120000, "leverage": 1000,
                  "base_set": "dcv19d_2d.set", "from": f"{y}.01.02", "to": f"{y + 1}.01.01",
                  "expert": "Jev\\DragonClone_v19e.ex5", "report": f"t464_{y}_{arm}",
                  "overrides": {"Autolot_": "true", "Autolotsize_": al, "G_FloorPct": "15", "G_FloorDays": "14", "P_At": "0",
                                "G_FloorFrom": f"{y}0101", "MaxSpred": "20", "LogEvents": "false",
                                "Start_Hour": sh, "End_Hour": eh, "MaxLotMult": mlm}})
json.dump(J, open("research/bd_v19/q_t464.json", "w"), indent=1)
print(len(J), "jobs")
