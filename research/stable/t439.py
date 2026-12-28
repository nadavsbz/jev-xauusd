"""t439 (docs/prereg/research_t439.md): BTC reversal 24h after a daily QQQ shock |z|>=1.25 (z = close-to-close / std prev 60).
Entry = open of the Binance BTCUSDT 1h bar starting 17:00 ET on the shock day (decay: 18:00 ET), exit 24h later. No overlap.
Cost 6bp (stress 12bp). Gate A 2019-2022. Usage: py -3.12 research/stable/t439.py"""
import os, io, json, zipfile, urllib.request
import numpy as np, pandas as pd

RAW = "data/raw/t439"; os.makedirs(RAW, exist_ok=True)


def btc_month(y, m):
    f = f"{RAW}/BTCUSDT-1h-{y}-{m:02d}.zip"
    if not os.path.exists(f):
        b = urllib.request.urlopen(urllib.request.Request(f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{y}-{m:02d}.zip",
                                                           headers={"User-Agent": "research-client"}), timeout=300).read()
        open(f, "wb").write(b)
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1], names=["ot", "o"])
    if d.ot.iloc[0] > 1e14: d["ot"] = d.ot // 1000                                     # 2025+ files use microseconds
    return d


def trades(Q, B, hour_et):
    out, busy_until = [], pd.Timestamp("1900-01-01", tz="UTC")
    for day, r in Q[Q.sig != 0].iterrows():
        t0 = pd.Timestamp(f"{day} {hour_et:02d}:00", tz="America/New_York").tz_convert("UTC"); t1 = t0 + pd.Timedelta(hours=24)
        if t0 < busy_until or t0 not in B.index or t1 not in B.index: continue
        g = r.sig * (B[t1] / B[t0] - 1) * 1e4; out.append(dict(t=t0, side=int(r.sig), gross_bp=g)); busy_until = t1
    return pd.DataFrame(out)


if __name__ == "__main__":
    B = pd.concat([btc_month(y, m) for y in range(2018, 2027) for m in range(1, 13) if (2018, 9) <= (y, m) <= (2026, 10)])
    B["t"] = pd.to_datetime(B.ot, unit="ms", utc=True); B = B.drop_duplicates("t").set_index("t").o.sort_index()
    q = pd.read_csv("data/raw/t430/QQQ_5m.csv.gz", parse_dates=["t"]); q["et"] = q.t.dt.tz_convert("America/New_York")
    q["day"] = q.et.dt.date; q["hm"] = q.et.dt.strftime("%H:%M"); rth = q[(q.hm >= "09:30") & (q.hm < "16:00")]
    n = rth.groupby("day").size(); close = rth.groupby("day").c.last()
    Q = pd.DataFrame(dict(c=close, n=n)); Q["r"] = Q.c.pct_change(); Q["sd"] = Q.r.rolling(60, min_periods=60).std().shift(1)
    Q["z"] = Q.r / Q.sd; Q["sig"] = np.where((Q.n >= 75) & (Q.z.abs() >= 1.25), -np.sign(Q.r), 0)
    T, T2 = trades(Q, B, 17), trades(Q, B, 18)
    for X in (T, T2): X["year"] = X.t.dt.year
    A = T[T.year.between(2019, 2022)].copy(); A2 = T2[T2.year.between(2019, 2022)]
    A["net"] = A.gross_bp - 6; A["str"] = A.gross_bp - 12
    t = A.net.mean() / (A.net.std(ddof=1) / np.sqrt(len(A))); yr = A.groupby("year").net.sum() / 100
    tot = A.gross_bp.sum(); top10 = A.gross_bp.nlargest(10).sum(); sn = A.groupby("side").net.sum()
    g = {"1_n>=40/yr": bool(A.groupby("year").size().min() >= 40 and len(yr) == 4), "2_net>0_t>=2": bool(A.net.mean() > 0 and t >= 2),
         "3_years>=3/4_none<-8%": bool((yr > 0).sum() >= 3 and yr.min() > -8), "4_top10<=40%": bool(tot > 0 and top10 / tot <= 0.40),
         "5_stress>0": bool(A.str.sum() > 0), "6_decay>=half": bool(A2.gross_bp.mean() >= 0.5 * A.gross_bp.mean() and A.gross_bp.mean() > 0),
         "7_both_sides": bool(len(sn) == 2 and (sn > 0).all())}
    out = dict(n=len(A), n_by_year={int(k): int(v) for k, v in A.groupby("year").size().items()}, gross_mean_bp=round(A.gross_bp.mean(), 2),
               net_mean_bp=round(A.net.mean(), 2), t=round(t, 2), net_by_year_pct={int(k): round(v, 1) for k, v in yr.items()},
               side_net_bp={int(k): round(v, 0) for k, v in sn.items()}, top10_share=round(top10 / tot, 3) if tot > 0 else None,
               gross_mean_18et_bp=round(A2.gross_mean if False else A2.gross_bp.mean(), 2), gate=g, PASS_A=all(g.values()))
    json.dump(out, open("docs/evidence/t439.json", "w"), indent=1); print(json.dumps(out, indent=1))
