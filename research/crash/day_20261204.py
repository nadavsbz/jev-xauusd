"""Crash day 4.12.2026: why did some BD accounts lose and others not? Read-only on the latest fleet snapshots.
Usage: py -3.12 research/crash/day_20261204.py [YYYY-MM-DD]"""
import sys, glob, json, pandas as pd
DAY = pd.Timestamp(sys.argv[1] if len(sys.argv) > 1 else "2026-12-04")
REASON = {0: "client", 1: "mobile", 2: "web", 3: "expert", 4: "SL", 5: "TP", 6: "stopout"}
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
summary = []
for a in (1, 2, 5, 6, 8):
    d = sorted(glob.glob(f"data/raw/black_dragon_{a}/2026*T*Z"))[-1]
    m = json.load(open(f"{d}/manifest.json"))
    D = pd.read_csv(f"{d}/deals.csv"); D["t"] = pd.to_datetime(D.time, unit="s")
    D["pl"] = (D.profit + D.swap + D.commission + D.fee) / 100           # all fleet accounts are cent accounts
    T = D[D.type.isin([0, 1]) & (D.t >= DAY - pd.Timedelta(days=1)) & (D.t < DAY + pd.Timedelta(days=1))].copy()
    T["side"] = T.type.map({0: "buy", 1: "sell"}); T["why"] = T.reason.map(REASON)
    T["io"] = T.entry.map({0: "in", 1: "out", 2: "inout", 3: "out_by"})
    # running open volume by position direction (entry deals open, exit deals close)
    T["dvol"] = T.apply(lambda r: (r.volume if r.io == "in" else -r.volume) * (1 if (r.side == "buy") == (r.io == "in") else -1), axis=1)
    T["net_long"] = T.dvol.cumsum()
    day = T[T.t >= DAY]
    print(f"\n===== BD{a}  {m['server']}  balance {m['balance']/100:.2f}  equity {m['equity']/100:.2f}  syms {sorted(T.symbol.dropna().unique())}")
    print(f"day pl {day.pl.sum():+.2f}  deals {len(day)}  by reason {day.why.value_counts().to_dict()}")
    print(f"max entries vol {day[day.io=='in'].volume.max() if len(day) else 0}  max |net| {T.net_long.abs().max():.2f}")
    h = day.groupby(day.t.dt.floor("h")).agg(n=("pl", "size"), pl=("pl", "sum"), vin=("volume", lambda v: v[day.loc[v.index, "io"] == "in"].sum()),
                                              net=("net_long", "last"))
    print(h.round(2).to_string())
    big = day[day.pl.abs() > 20][["t", "side", "io", "volume", "price", "pl", "why", "magic", "comment"]]
    if len(big): print("large deals:\n" + big.to_string(index=False))
    summary.append(dict(acc=f"BD{a}", day_pl=day.pl.sum(), n=len(day), stopouts=(day.why == "stopout").sum(), sl=(day.why == "SL").sum(),
                        maxvol=day[day.io == "in"].volume.max() if len(day) else 0, first=day.t.min(), last=day.t.max(),
                        comments=",".join(sorted(set(str(c)[:25] for c in day.comment.dropna())))[:80]))
print("\n===== SUMMARY"); print(pd.DataFrame(summary).round(2).to_string(index=False))
