"""t455: which hypothesis explains BD's "missed" trailing closes (docs/prereg/research_t455.md)? Read-only, local data only.
H2 model-threshold edge, H1 discrete trailing step, H6 hour, H10 bar opening, H4 shared failure across accounts.
Usage: BD_BROKER=rf|eg py -3.12 research/crash/bd_miss_explain.py"""
import os, glob, numpy as np, pandas as pd
B = os.environ.get("BD_BROKER", "rf")
START, STEP = 0.60, 0.10
F = pd.read_csv(f"data/derived/bd_{B}_fresh_entries_apr.csv", parse_dates=["slot", "tin", "tout"])
rows = []
for fn in sorted(glob.glob(f"data/derived/bd_{B}_fresh_ticks*.pkl")):
    T = pd.read_pickle(fn)
    G = {s: g.sort_values("time_msc") for s, g in T.groupby("slot")}
    del T
    for r in F[F.slot.isin(G.keys())].itertuples():
        g = G[r.slot]
        t0 = r.tin.value // 10**6; t1 = (r.slot + pd.Timedelta(minutes=15)).value // 10**6
        k = g[(g.time_msc > t0) & (g.time_msc < t1)]
        if not len(k): continue
        gain = (k.bid.values - r.pin) if r.side == "buy" else (r.pin - k.ask.values)
        peak = np.maximum.accumulate(gain)
        cont = np.where((peak >= START) & (gain <= peak - STEP))[0]
        sl = START - STEP + STEP * np.floor(np.round((peak - START) / STEP, 6))
        disc = np.where((peak >= START) & (gain <= sl))[0]
        above = np.where(gain >= START)[0]
        tf = pd.Timestamp(k.time_msc.values[above[0]], unit="ms") if len(above) else pd.NaT
        rows.append(dict(acc=r.acc, slot=r.slot, real_ok=bool(r.ok), sim_ok=len(cont) > 0, disc_ok=len(disc) > 0,
                         max_gain=gain.max(), first_above=tf))
R = pd.DataFrame(rows)
R.to_csv(f"data/derived/bd_{B}_miss_explain.csv", index=False)
M = R[R.sim_ok & ~R.real_ok]; C = R[R.sim_ok & R.real_ok]
print(f"=== {B}: replayed {len(R)}  misses {len(M)}  closes {len(C)}")
# H2
R["margin"] = pd.cut(R.max_gain - START, [-1e9, 0, .02, .05, .10, .20, .30, 1e9], right=False)
S = R[R.sim_ok]
tab = S.groupby("margin", observed=True).agg(n=("real_ok", "size"), miss_rate=("real_ok", lambda v: 1 - v.mean()))
print("H2 miss rate by (max_gain-0.60):\n" + tab.round(3).to_string())
h2a = (M.max_gain - START < 0.10).mean(); h2b = 1 - S[S.max_gain - START >= 0.30].real_ok.mean()
print(f"H2: share of misses with margin<0.10 = {h2a:.1%} (need >=50%); miss rate at margin>=0.30 = {h2b:.1%} (need <5%) -> {'EXPLAINS' if h2a >= .5 and h2b < .05 else 'no'}")
# H1
md = (R.disc_ok & ~R.real_ok).sum(); rc = R.real_ok.sum(); pc = (R.disc_ok & R.real_ok).sum()
print(f"H1 discrete: misses {len(M)} -> {md} ({1 - md / max(1, len(M)):.1%} drop, need >=50%); real closes predicted {pc}/{rc} = {pc / rc:.1%} (need >=93%)"
      f" -> {'EXPLAINS' if 1 - md / max(1, len(M)) >= .5 and pc / rc >= .93 else 'no'}")
# H6
h = M.first_above.dt.hour; h6 = ((h >= 21) | (h < 2)).mean()
print(f"H6 hours: misses at server hour >=21 or <2 = {h6:.1%} (need >=50%) -> {'EXPLAINS' if h6 >= .5 else 'no'}; by hour {h.value_counts().sort_index().to_dict()}")
# H10
S = S.assign(early=(S.first_above - S.slot).dt.total_seconds() < 60)
re, rl = 1 - S[S.early].real_ok.mean(), 1 - S[~S.early].real_ok.mean(); share = S[~S.real_ok].early.mean()
print(f"H10 bar opening: miss rate first-above <60s {re:.1%} vs later {rl:.1%} (ratio {re / max(rl, 1e-9):.2f}, need >=2); share of misses early {share:.1%} (need >=50%)"
      f" -> {'EXPLAINS' if re >= 2 * rl and share >= .5 else 'no'}")
# H4
S2 = S.groupby("slot").filter(lambda g: g.acc.nunique() >= 2)
pairs = [(a.real_ok, b.real_ok) for _, g in S2.groupby("slot") for a in g.itertuples() for b in g.itertuples() if a.acc != b.acc]
P = pd.DataFrame(pairs, columns=["a_ok", "b_ok"])
base = 1 - P.b_ok.mean(); cond = 1 - P[~P.a_ok].b_ok.mean()
print(f"H4 shared failure: slots with >=2 accounts past start {S2.slot.nunique()}; P(B miss)={base:.1%}  P(B miss | A miss)={cond:.1%} (ratio {cond / max(base, 1e-9):.2f}, need >=2)"
      f" -> {'DEPENDENT' if cond >= 2 * base else 'no'}")
print("misses by account:", M.groupby("acc").size().to_dict(), "| miss rate by account:", (1 - S.groupby("acc").real_ok.mean()).round(3).to_dict())
