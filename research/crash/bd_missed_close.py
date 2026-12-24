"""BD fleet (RF: BD2/BD5/BD6): are "stuck" first entries really stuck by price, or did the EA miss a close the price allowed?
Replays BD's virtual trailing exit (start $0.60 above entry, close on a $0.10 pullback from the peak; docs/BD_CLONE.md)
on real RoboForex-Pro ticks for every fresh entry (no other BD position open) from its actual fill time and price,
until the next M15 bar (when a second level could change the average). Read-only, local data only.
Inputs: data/derived/bd_rf_fresh_entries_apr.csv (research/crash/bd_fresh_entries.py), data/derived/bd_rf_fresh_ticks.NN.pkl (chunks).
Usage: py -3.12 research/crash/bd_missed_close.py [start] [step]"""
import sys, os, numpy as np, pandas as pd
B = os.environ.get("BD_BROKER", "rf")   # rf: BD2/5/6 on RoboForex-Pro; eg: BD1/8 on EGlobal (XAUUSDc)
START = float(sys.argv[1]) if len(sys.argv) > 1 else 0.60
STEP = float(sys.argv[2]) if len(sys.argv) > 2 else 0.10
F = pd.read_csv(f"data/derived/bd_{B}_fresh_entries_apr.csv", parse_dates=["slot", "tin", "tout"])
import glob
rows = []
for fn in sorted(glob.glob(f"data/derived/bd_{B}_fresh_ticks*.pkl")):
  T = pd.read_pickle(fn)
  G = {s: g.sort_values("time_msc") for s, g in T.groupby("slot")}
  for r in F[F.slot.isin(G.keys())].itertuples():
      g = G[r.slot]
      t0 = r.tin.value // 10**6; t1 = (r.slot + pd.Timedelta(minutes=15)).value // 10**6
      k = g[(g.time_msc > t0) & (g.time_msc < t1)]
      if not len(k): continue
      gain = (k.bid.values - r.pin) if r.side == "buy" else (r.pin - k.ask.values)
      peak = np.maximum.accumulate(gain)
      hit = np.where((peak >= START) & (gain <= peak - STEP))[0]
      above = gain >= START
      rows.append(dict(acc=r.acc, slot=r.slot, side=r.side, tin=r.tin, pin=r.pin, real_ok=bool(r.ok),
                       real_out_s=(r.tout - r.tin).total_seconds() if r.ok else np.nan,
                       sim_ok=len(hit) > 0, sim_out_s=(k.time_msc.values[hit[0]] - t0) / 1000 if len(hit) else np.nan,
                       max_gain=gain.max(), secs_above_start=above.sum() and (np.diff(k.time_msc.values, append=t1)[above].sum() / 1000)))
R = pd.DataFrame(rows)
R.to_csv(f"data/derived/bd_{B}_missed_close.csv", index=False)
print(f"trailing start {START} step {STEP}; entries replayed {len(R)} (of {len(F)})")
print(pd.crosstab(R.real_ok, R.sim_ok, rownames=["real closed <15m"], colnames=["price allowed close"]))
ok = R[R.real_ok & R.sim_ok]
d = ok.real_out_s - ok.sim_out_s
print(f"validation (both closed): real minus sim close time, s: median {d.median():.2f}  |d|<2s {(d.abs() < 2).mean():.1%}  |d|<10s {(d.abs() < 10).mean():.1%}")
M = R[~R.real_ok & R.sim_ok]
print(f"MISSED closes (price allowed, EA did not close): {len(M)} = {len(M) / max(1, (~R.real_ok).sum()):.1%} of stuck entries")
print(M.groupby("acc").size().to_dict(), "| seconds above start, quantiles:", M.secs_above_start.quantile([.25, .5, .75, .9]).round(1).to_dict())
print(M.sort_values("slot").tail(25)[["slot", "acc", "side", "pin", "max_gain", "secs_above_start", "sim_out_s"]].to_string(index=False))
