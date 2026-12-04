"""For each RF crash grid (BD2/5/6), find the fresh entry that started the unbroken chain of open BD positions,
and check in the trailing replay (bd_rf_missed_close.csv) whether price had allowed that entry to close. Read-only."""
import os, pandas as pd
import glob, sys
B = os.environ.get("BD_BROKER", "rf")
R = pd.read_csv(f"data/derived/bd_{B}_missed_close.csv", parse_dates=["slot", "tin"])
cases = [(1, "2026-06-05"), (8, "2026-06-05"), (1, "2026-07-01"), (8, "2026-07-01"), (1, "2026-07-30"), (8, "2026-07-30"), (1, "2026-08-10"), (8, "2026-08-10"), (1, "2026-08-11"), (1, "2026-08-27"), (1, "2026-10-12"), (1, "2026-12-04"), (8, "2026-12-04")] if B == "eg" else [(6, "2026-06-18"), (6, "2026-06-24"), (5, "2026-07-30"), (6, "2026-07-30"), (5, "2026-08-11"), (2, "2026-08-27"), (5, "2026-08-27"), (5, "2026-09-14"), (5, "2026-09-16"), (5, "2026-12-04")]
for a, day in cases:
    d = sorted(glob.glob(f"data/raw/black_dragon_{a}/2026*T*Z"))[-1]
    D = pd.read_csv(f"{d}/deals.csv"); D = D[D.type.isin([0, 1])]
    D["t"] = pd.to_datetime(D.time_msc, unit="ms"); D["pl"] = (D.profit + D.swap + D.commission + D.fee) / 100
    D = D.sort_values("t")
    # open-position count over time (by position id)
    first = D[D.entry == 0].groupby("position_id").t.min(); last = D[D.entry == 1].groupby("position_id").t.max()
    ev = pd.concat([pd.Series(1, index=first.values), pd.Series(-1, index=last.reindex(first.index).dropna().values)]).sort_index(kind="stable")
    n = ev.groupby(level=0).sum().cumsum()
    day0 = pd.Timestamp(day); x = D[(D.t >= day0) & (D.t < day0 + pd.Timedelta(days=1)) & (D.entry == 1)]
    w = x.groupby(x.t.dt.floor("30min")).pl.sum(); worst = w.idxmin()
    if w.min() > -50: print(f"BD{a} {day}: no crash (worst 30m {w.min():+.0f}$)"); continue
    tw = x[x.t.dt.floor("30min") == worst].t.min()
    zero = n[(n.index < tw) & (n == 0)]
    start = zero.index.max()
    root = D[(D.entry == 0) & (D.t > start)].iloc[0]
    r = R[(R.acc == a) & ((R.tin - root.t).abs() < pd.Timedelta(seconds=1))]
    chain_pl = D[(D.t > start) & (D.t <= x[x.t.dt.floor("30min") == worst].t.max()) & (D.entry == 1)].pl.sum()
    print(f"BD{a} {day}: chain {start} -> worst {worst}, chain P&L {chain_pl:+.0f}$; root {root.t} {'buy' if root.type == 0 else 'sell'} {root.price}",
          "| price allowed close:" , (f"{bool(r.sim_ok.iloc[0])} (max gain {r.max_gain.iloc[0]:.2f}, {r.secs_above_start.iloc[0]:.1f}s above 0.60)" if len(r) else "not in replay"))
