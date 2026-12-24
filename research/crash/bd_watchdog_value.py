"""Value of a 'watchdog closer' on RF BD accounts: for every missed close (price allowed BD's own trailing exit, BD did not close),
compare what actually happened to the whole chain (from that entry until the account is flat again) with closing the entry
at the replayed trailing exit. Descriptive, no parameters chosen here (trailing 0.60/0.10 from docs/BD_CLONE.md). Read-only."""
import os, pandas as pd
import numpy as np, glob
B = os.environ.get("BD_BROKER", "rf")
R = pd.read_csv(f"data/derived/bd_{B}_missed_close.csv", parse_dates=["tin"])
F = pd.read_csv(f"data/derived/bd_{B}_fresh_entries_apr.csv", parse_dates=["tin"])
M = R[~R.real_ok & R.sim_ok].merge(F[["acc", "tin", "vol"]], on=["acc", "tin"])
out = []
for a in ((1, 8) if B == "eg" else (2, 5, 6)):
    d = sorted(glob.glob(f"data/raw/black_dragon_{a}/2026*T*Z"))[-1]
    D = pd.read_csv(f"{d}/deals.csv"); D = D[D.type.isin([0, 1])].copy()
    D["t"] = pd.to_datetime(D.time_msc, unit="ms"); D["pl"] = (D.profit + D.swap + D.commission + D.fee) / 100
    first = D[D.entry == 0].groupby("position_id").t.min(); last = D[D.entry == 1].groupby("position_id").t.max()
    ev = pd.concat([pd.Series(1, index=first.values), pd.Series(-1, index=last.reindex(first.index).dropna().values)]).sort_index(kind="stable")
    n = ev.groupby(level=0).sum().cumsum()
    for r in M[M.acc == a].itertuples():
        flat = n[(n.index > r.tin) & (n == 0)]
        end = flat.index.min() if len(flat) else D.t.max()
        chain = D[(D.t >= r.tin - pd.Timedelta(milliseconds=500)) & (D.t <= end) & (D.entry == 1)].pl.sum()
        alt = 0.60 * r.vol * 100 / 100        # $0.60 per oz x lot x 100 oz, in cents -> /100 = dollars (cent account)
        out.append(dict(acc=a, tin=r.tin, chain_pl=chain, alt_pl=alt, chain_hours=(end - r.tin).total_seconds() / 3600))
X = pd.DataFrame(out); X["gain"] = X.alt_pl - X.chain_pl
X.to_csv(f"data/derived/bd_{B}_watchdog_value.csv", index=False)
print(f"missed closes {len(X)}; actual chain P&L sum {X.chain_pl.sum():+.0f}$ vs close-at-trailing {X.alt_pl.sum():+.0f}$ -> watchdog delta {X.gain.sum():+.0f}$")
print("delta by account:", X.groupby("acc").gain.sum().round(0).to_dict())
print("chains that lost >50$:", (X.chain_pl < -50).sum(), " their sum", X.chain_pl[X.chain_pl < -50].sum().round(0))
print("chains that won (BD's way was better):", (X.gain < 0).sum(), " forgone", X.gain[X.gain < 0].sum().round(0))
print("caveat: after a watchdog close, the next 15-min entries would differ (path dependence); this counts only the chain itself.")
