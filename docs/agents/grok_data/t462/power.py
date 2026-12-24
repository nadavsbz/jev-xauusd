
import pandas as pd, numpy as np
from math import sqrt
from statistics import NormalDist
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
Z = NormalDist().inv_cdf
za, zb80, zb90 = Z(0.95), Z(0.80), Z(0.90)
def need(mu, sd, zb=zb80):
    if mu <= 0: return float("inf")
    return ((za + zb) * sd / mu) ** 2
R = pd.read_csv("docs/agents/grok_data/t462/tester_weekly_diff_r87_r88.csv", index_col=0, parse_dates=True)
R = R.reset_index().rename(columns={"index": "weekend"})
print("tester weeks", len(R), "mean", round(R.d.mean(),3), "sd", round(R.d.std(),3), "median", round(R.d.median(),3), "skew", round(R.d.skew(),2))
print("d>0", int((R.d>0).sum()), "d<0", int((R.d<0).sum()), "d==0", int((R.d==0).sum()))
top = R.assign(absd=R.d.abs()).sort_values("absd", ascending=False).head(10)
print(top[["weekend","year","ctl","win","d"]].round(2).to_string(index=False))
srt = R.d.sort_values(ascending=False)
for k in (1,3,5,10):
    print(f"tester mean without top {k} positive weeks:", round(srt.iloc[k:].mean(),3))
# block bootstrap of mean (4-week blocks)
rng = np.random.default_rng(462)
x = R.d.values; n = len(x); B = 10000; L = 4
means = []
for b in range(B):
    idx = []
    while len(idx) < n:
        s = rng.integers(0, n - L + 1); idx.extend(range(s, s + L))
    means.append(x[np.array(idx[:n])].mean())
means = np.array(means)
print("tester block-bootstrap mean: P(mean<=0)", round((means <= 0).mean(), 3), "95% CI", np.percentile(means, [2.5, 97.5]).round(3))
print("tester weeks needed, 80% power one-sided 5%:", round(need(R.d.mean(), R.d.std())), " 90%:", round(need(R.d.mean(), R.d.std(), zb90)))
# cumulative sign at horizons: block bootstrap paths, share of paths with cumulative d>0
for H in (13, 26, 39, 52, 78, 104):
    pos = 0; M = 4000
    for b in range(M):
        idx = []
        while len(idx) < H:
            s = rng.integers(0, n - L + 1); idx.extend(range(s, s + L))
        pos += x[np.array(idx[:H])].sum() > 0
    print(f"  tester horizon {H} wk: P(cumulative diff > 0) = {pos/M:.3f}")

# live proxy
C = pd.read_csv("docs/agents/grok_data/t462/chains_live.csv", parse_dates=["root", "end", "root_rf"])
C["out"] = C.grp != "in"
C["week"] = C.root_rf.dt.to_period("W-SUN").dt.start_time
W = C.groupby(["acc","week"]).size().rename("nch").to_frame()
W["d"] = -C[C.out].groupby(["acc","week"]).pct.sum()
W = W.fillna({"d": 0}).reset_index()
print(W.groupby("acc").d.agg(["count","mean","std","median"]).round(2).to_string())
for a, g in W.groupby("acc"):
    print(a, "weeks needed 80%:", round(need(g.d.mean(), g.d.std()),1))
P = W.groupby("week").d.mean()
print("pooled calendar weeks", len(P), "mean", round(P.mean(),3), "sd", round(P.std(),3), "median", round(P.median(),3), "weeks needed 80%", round(need(P.mean(), P.std()),1))
# RF only 2026 (BD2/5/6), and common window 2026-08-24..end all RF
for lab, accs in [("RF BD2/5/6", ["BD2","BD5","BD6"]), ("EG BD1/8", ["BD1","BD8"])]:
    Q = W[W.acc.isin(accs)].groupby("week").d.mean()
    print(lab, "weeks", len(Q), "mean", round(Q.mean(),3), "sd", round(Q.std(),3), "median", round(Q.median(),3), "needed 80%", round(need(Q.mean(), Q.std()),1))
s = P.sort_values(ascending=False)
for k in (1,2,3):
    print(f"live pooled mean without top {k} weeks:", round(s.iloc[k:].mean(),3))
print("live pooled weeks d>0:", int((P>0).sum()), "of", len(P))
# chains per week in live 2/21 accounts
print("chains/week per account:", W.groupby("acc").nch.mean().round(1).to_dict())
# event rate: distinct market days where any account lost >= 15% of balance on outside chains
C["day"] = C.root_rf.dt.normalize()
dd = C[C.out].groupby(["acc","day"]).pct.sum().reset_index()
big = dd[dd.pct <= -15]
print("account-days with outside loss >= 15%:", len(big)); print(big.sort_values("day").round(1).to_string(index=False))
print("distinct days:", big.day.nunique())

