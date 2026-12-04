"""t456: which market state makes BD delay a trailing close (docs/prereg/research_t456.md)? Read-only, local data only.
Inputs: data/derived/bd_{rf,eg}_miss_explain.csv (bd_miss_explain.py), data/derived/rf_xau_m1_2026.pkl (RF XAUUSD M1, server time).
Usage: py -3.12 research/crash/bd_miss_market.py"""
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
M1 = pd.read_pickle("data/derived/rf_xau_m1_2026.pkl").set_index("time").sort_index()
def rsi(c, n):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); v = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + u / v)
o = dict(open="first", high="max", low="min", close="last")
M15 = M1.resample("15min").agg(o).dropna(); H1 = M1.resample("1h").agg(o).dropna()
atr = (H1.high - H1.low).rolling(14).mean()
# each value is stamped at the bar's CLOSE time, so asof(t) only sees completed bars
f15 = pd.DataFrame({"rsi50_m15": rsi(M15.close, 50) - 50, "ret_m15": M15.close / M15.open - 1}); f15.index += pd.Timedelta(minutes=15)
fh = pd.DataFrame({"ema50_h1": (H1.close - H1.close.ewm(span=50, adjust=False).mean()) / atr}); fh.index += pd.Timedelta(hours=1)
f1 = pd.DataFrame({"rsi14_m1": rsi(M1.close, 14) - 50, "ret_60m": M1.close / M1.close.shift(60) - 1,
                   "range_15m": M1.high.rolling(15).max() - M1.low.rolling(15).min()}); f1.index += pd.Timedelta(minutes=1)
X = []
for b, sh in (("rf", 0), ("eg", 1)):
    R = pd.read_csv(f"data/derived/bd_{b}_miss_explain.csv", parse_dates=["slot", "first_above"])
    R = R[R.sim_ok & R.first_above.notna()].copy()
    R["t"] = R.first_above.dt.floor("min") + pd.Timedelta(hours=sh); R["slot"] = R.slot + pd.Timedelta(hours=sh); R["broker"] = b
    E = pd.read_csv(f"data/derived/bd_{b}_fresh_entries_apr.csv", parse_dates=["slot"])[["acc", "slot", "side"]]
    E["slot"] = E.slot + pd.Timedelta(hours=sh); R = R.merge(E, on=["acc", "slot"], how="left")
    X.append(R)
X = pd.concat(X).sort_values("t")
for F in (f15, fh, f1):
    X = pd.merge_asof(X, F.sort_index(), left_on="t", right_index=True, direction="backward")
sgn = np.where(X.side == "buy", 1, -1)
for c in ("rsi50_m15", "ret_m15", "ema50_h1", "rsi14_m1", "ret_60m"): X[c] = X[c] * sgn
X["miss"] = ~X.real_ok
FE = ["rsi50_m15", "rsi14_m1", "ret_m15", "ema50_h1", "ret_60m", "range_15m"]
X = X.dropna(subset=FE)
D, T = X[X.slot < "2026-09-01"], X[X.slot >= "2026-09-01"]
print(f"discovery n={len(D)} misses={D.miss.sum()} | test n={len(T)} misses={T.miss.sum()}")
auc = {c: roc_auc_score(D.miss, D[c]) for c in FE}
print("discovery AUC:", {k: round(v, 3) for k, v in auc.items()})
best = max(auc, key=lambda c: abs(auc[c] - .5)); s = 1 if auc[best] >= .5 else -1
a = roc_auc_score(T.miss, s * T[best]); ar = roc_auc_score(T[T.broker == "rf"].miss, s * T[T.broker == "rf"][best]); ae = roc_auc_score(T[T.broker == "eg"].miss, s * T[T.broker == "eg"][best])
print(f"chosen {best} sign {s:+d} | TEST AUC pooled {a:.3f} (need >=0.60)  rf {ar:.3f}  eg {ae:.3f} (need >=0.55 each) -> {'PASS' if a >= .6 and ar >= .55 and ae >= .55 else 'FAIL'}")
print("test AUC all features (descriptive):", {c: round(roc_auc_score(T.miss, T[c]), 3) for c in FE})
q = pd.qcut(s * T[best], 5, labels=False, duplicates="drop")
print("test miss rate by quintile of chosen feature:", T.miss.groupby(q).mean().round(3).to_dict())
X.to_csv("data/derived/bd_miss_market.csv", index=False)
