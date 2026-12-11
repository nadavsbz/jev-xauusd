"""t458: BD-Lars (magic 5555) chains on live RF accounts by root hour; frozen gate in docs/prereg/research_t458.md.
Usage: py -3.12 research/crash/t458_hours.py"""
import glob
import pandas as pd

rows = []
for a in (2, 5, 6):
    d = sorted(glob.glob(f"data/raw/black_dragon_{a}/20261211T*Z"))[-1]
    D = pd.read_csv(f"{d}/deals.csv")
    D = D[D.type.isin([0, 1])].copy()
    D["t"] = pd.to_datetime(D.time_msc if "time_msc" in D else D.time * 1000, unit="ms")
    pos_magic = D[D.entry == 0].groupby("position_id").magic.first()
    D = D[D.position_id.map(pos_magic) == 5555].sort_values(["t", "ticket"])
    D["pl"] = (D.profit + D.swap + D.commission + D.fee) / 100
    # signed exposure change: entry adds, exit removes; buy=+1 sell=-1 for the position direction
    sign = D.type.map({0: 1, 1: -1})
    D["dv"] = D.volume * sign            # buy deal +vol, sell deal -vol: entry and exit of a position cancel
    net, cid, ids = 0.0, 0, []
    for dv in D.dv:
        if abs(net) < 1e-3:
            cid += 1
        ids.append(cid)
        net += dv
    D["chain"] = ids
    for c, g in D.groupby("chain"):
        root = g.t.iloc[0]
        rows.append(dict(acc=f"BD{a}", root=root, inwin=11 <= root.hour < 19, pl=g.pl.sum(), n=len(g),
                         maxlot=g[g.entry == 0].volume.max()))
C = pd.DataFrame(rows)
pd.set_option("display.width", 200)
out = C[~C.inwin]
print("chains", len(C), "out-of-window", len(out))
print(C.groupby(["acc", "inwin"]).pl.agg(["count", "sum"]).round(1).to_string())
g1 = {a: out[out.acc == a].pl.sum() for a in ("BD2", "BD5", "BD6")}
h1 = out[out.root < "2026-09-01"].pl.sum(); h2 = out[out.root >= "2026-09-01"].pl.sum()
worst = out.pl.idxmin(); g3 = out.drop(worst).pl.sum()
print("\n1) out-of-window per account:", {k: round(v, 1) for k, v in g1.items()}, "->", all(v < 0 for v in g1.values()))
print("2) halves:", round(h1, 1), round(h2, 1), "->", h1 < 0 and h2 < 0)
print("3) without worst chain", out.loc[worst, ["acc", "root", "pl"]].to_dict(), "->", round(g3, 1), g3 < 0)
print("GATE:", "PASS" if all(v < 0 for v in g1.values()) and h1 < 0 and h2 < 0 and g3 < 0 else "FAIL")
print("\nworst 8 chains overall:\n", C.nsmallest(8, "pl").round(1).to_string(index=False))
print("\nby root hour (all accounts):\n", C.groupby(C.root.dt.hour).pl.agg(["count", "sum"]).round(0).T.to_string())
