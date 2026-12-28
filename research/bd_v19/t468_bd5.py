"""docs/prereg/research_t468.md: why BD5 crashes alone (descriptive, K=0). Live investor pull 22.12 (read-only, not in repo).
Usage: py -3.12 research/bd_v19/t468_bd5.py"""
import glob
import pandas as pd

DAYS = [pd.Timestamp(x) for x in ("2026-08-11", "2026-09-14", "2026-09-16", "2026-12-04")]
LO, HI = pd.Timestamp("2026-04-15"), pd.Timestamp("2026-12-17")
MANUAL = {0, 1, 2}


def load(n):
    p = sorted(glob.glob(f"data/raw/black_dragon_{n}/20261222T14*Z/deals.csv"))[-1]
    D = pd.read_csv(p).sort_values("time_msc").reset_index(drop=True)
    D["t"] = pd.to_datetime(D.time_msc, unit="ms"); D["d"] = D.t.dt.normalize()
    D["pnl"] = D.profit + D.swap + D.commission + D.fee
    D["bal_before"] = D.pnl.cumsum() - D.pnl
    op = D[(D.entry == 0) & D.type.isin([0, 1])].groupby("position_id").agg(magic=("magic", "first"), side=("type", "first"),
                                                                          t0=("t", "first"), lot=("volume", "first"))
    D["pmagic"] = D.position_id.map(op.magic).fillna(D.magic)
    cl = D[D.entry == 1].groupby("position_id").t.last()
    P = op[op.magic == 5555].copy(); P["t1"] = cl.reindex(P.index).fillna(pd.Timestamp("2030-01-01"))
    # chains: per side, consecutive positions while at least one is open
    P = P.sort_values("t0"); P["chain"] = -1; cid = 0
    for s in (0, 1):
        end = None
        for i, r in P[P.side == s].iterrows():
            if end is None or r.t0 > end:
                cid += 1; end = r.t1
            else:
                end = max(end, r.t1)
            P.at[i, "chain"] = cid
    return D, P


def day_stats(D, P, d):
    sod = D[D.d == d].bal_before.iloc[0] if (D.d == d).any() else D[D.t < d].pnl.sum()
    nxt = d + pd.Timedelta("1D")
    act = P[(P.t0 < nxt) & (P.t1 >= d)]
    best = dict(depth=0, side=None, start=None, lot1=None, chain=None)
    for c, g in act.groupby("chain"):
        ev = sorted([(t, 1) for t in g.t0] + [(t, -1) for t in g.t1], key=lambda x: (x[0], x[1]))
        # depth within the day: count open positions of the whole chain, take max over events inside the day
        allg = P[P.chain == c]; ev = sorted([(t, 1) for t in allg.t0] + [(t, -1) for t in allg.t1], key=lambda x: (x[0], x[1]))
        k = mx = 0
        for t, e in ev:
            k += e
            if d <= t < nxt or (t < d and e == 1):
                mx = max(mx, k) if t >= d else mx
        k0 = ((allg.t0 < d) & (allg.t1 >= d)).sum(); mx = max(mx, k0)
        if mx > best["depth"]:
            best = dict(depth=int(mx), side="buy" if allg.side.iloc[0] == 0 else "sell", start=allg.t0.min(),
                        lot1=float(allg.sort_values("t0").lot.iloc[0]), chain=c)
    T = D[(D.d == d) & D.type.isin([0, 1])]
    bd = T[T.pmagic == 5555]; oth = T[T.pmagic != 5555]
    lossout = bd[(bd.entry == 1) & (bd.pnl < 0)]
    man = lossout[lossout.reason.isin(MANUAL | {4, 5})].pnl.sum()
    return dict(pct=100 * bd.pnl.sum() / sod, v1=(1000 * best["lot1"] / sod) if best["lot1"] else None, v2=best["depth"],
                side=best["side"], start=best["start"], manual_share=(man / lossout.pnl.sum()) if len(lossout) else 0.0,
                reasons=dict(lossout.groupby("reason").pnl.sum().round(0)), v5=oth.pnl.sum() / sod * 100, bal=sod)


A = {n: load(n) for n in (2, 5, 6)}
rows = []
for d in DAYS:
    S = {n: day_stats(*A[n], d) for n in (2, 5, 6)}
    print(f"\n=== {d:%d.%m}")
    for n in (2, 5, 6):
        s = S[n]
        v1 = f"{s['v1']:.5f}" if s["v1"] else "-"
        print(f" BD{n}: BD {s['pct']:+6.1f}%  V1 lot/1k {v1:>6}  V2 depth {s['v2']:2d} {s['side'] or '':4} start {s['start']}  "
              f"manual/SO share {s['manual_share']:.0%} reasons {s['reasons']}  V5 {s['v5']:+.1f}%")
    b5, o = S[5], [S[2], S[6]]
    ov1 = [x["v1"] for x in o if x["v1"]]
    if b5["v2"] >= 4 and all(x["v2"] <= 2 for x in o):
        why = "1 chain/path"
    elif b5["v1"] and ov1 and b5["v1"] >= 1.3 * sum(ov1) / len(ov1) and all(abs(b5["v2"] - x["v2"]) <= 1 for x in o):
        why = "2 size"
    elif b5["manual_share"] >= 0.5 and all(x["manual_share"] < 0.5 for x in o):
        why = "3 closing"
    elif b5["v5"] < 0 and abs(b5["v5"]) >= 0.5 * abs(b5["pct"]):
        why = "4 other magic"
    else:
        why = "5 unexplained"
    print(f" -> attribution: {why}")
    rows.append((d, why))

# control: BD5 V1 on all its non-crash BD days vs BD2/BD6 (context only)
print("\nV1 median over 15.4-16.12 (days with an active chain):")
for n in (2, 5, 6):
    D, P = A[n]; v = []
    for d in pd.date_range(LO, HI - pd.Timedelta("1D")):
        if d.weekday() < 5:
            s = day_stats(D, P, d)
            if s["v1"]:
                v.append(s["v1"])
    print(f" BD{n}: {pd.Series(v).median():.5f} (n={len(v)})")

# context (not part of the attribution rule): chain start hour (server) distribution per account
print("\nchain start hour (server), share of chains, 15.4-16.12:")
for n in (2, 5, 6):
    _, P = A[n]
    c = P[(P.t0 >= LO) & (P.t0 < HI)].groupby("chain").t0.min().dt.hour
    print(f" BD{n}: n={len(c)} " + " ".join(f"{h:02d}:{v:.0%}" for h, v in c.value_counts(normalize=True).sort_index().items()))
