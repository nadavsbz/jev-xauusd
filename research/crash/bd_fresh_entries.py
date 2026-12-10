"""Fresh BD entries on RF accounts (no other BD position open in that account at entry), with fill time/price and outcome.
ok = the entry itself was closed by the EA (magic 5555) within 15 minutes. Read-only on fleet snapshots.
Usage: py -3.12 research/crash/bd_fresh_entries.py START_DATE OUT_CSV [ACCOUNTS, default 2,5,6]"""
import sys, glob, numpy as np, pandas as pd
START, OUT = pd.Timestamp(sys.argv[1]), sys.argv[2]
rows = []
for a in [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "2,5,6").split(",")]:
    d = sorted(glob.glob(f"data/raw/black_dragon_{a}/2026*T*Z"))[-1]
    D = pd.read_csv(f"{d}/deals.csv"); D = D[D.type.isin([0, 1])].copy(); D["t"] = pd.to_datetime(D.time_msc, unit="ms")
    ins = D[(D.entry == 0) & (D.magic == 5555)].sort_values("t"); outs = D[D.entry == 1]
    last = outs.groupby("position_id").t.max(); omag = outs.sort_values("t").groupby("position_id").magic.first()
    oprice = outs.groupby("position_id").price.mean(); opl = outs.groupby("position_id").profit.sum() / 100
    allin = D[D.entry == 0].groupby("position_id").t.min()
    open_iv = pd.DataFrame({"tin": allin, "tout": last.reindex(allin.index).fillna(pd.Timestamp("2030-01-01"))})
    for r in ins[ins.t >= START].itertuples():
        if ((open_iv.tin < r.t) & (open_iv.tout > r.t)).any(): continue
        tout = last.get(r.position_id, pd.NaT); side = "buy" if r.type == 0 else "sell"
        po = oprice.get(r.position_id, np.nan)
        rows.append(dict(acc=a, slot=r.t.round("15min"), tin=r.t, side=side, vol=r.volume, pin=r.price, tout=tout, pout=po,
                         outmagic=omag.get(r.position_id, -1), pl=opl.get(r.position_id, np.nan),
                         dist=(po - r.price) if side == "buy" else (r.price - po)))
X = pd.DataFrame(rows); X["hold_s"] = (X.tout - X.tin).dt.total_seconds()
X["ok"] = (X.outmagic == 5555) & (X.hold_s < 900)
X.to_csv(OUT, index=False); print(len(X), "fresh entries", X.groupby("acc").size().to_dict())
