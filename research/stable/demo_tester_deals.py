"""Demo vs tester, deal level, C1 (magic 61001) and I2 (magic 7302); Muse task 2 (#45, 28.12) and metrics 4-5 of
docs/prereg/c1_demo_week_protocol.md. Both sides are marked to market the same way at the same moments:
equity(t) = net of deals before t + open positions at t marked at the M1 close of the last bar before t (demo's prices).
Demo: read-only (refuses a non-demo account). Tester: deals parsed from the .htm reports (the forced 'end of test' closes
are dropped, so open positions are marked like the demo's).
Usage: py -3.12 research/stable/demo_tester_deals.py <c1_report> <i2_report> <from YYYY.MM.DD> <to YYYY.MM.DD (exclusive)>
  e.g. demo_cmp_c1_20261228 demo_cmp_nq_20261228 2026.11.01 2026.12.28"""
import html, re, sys
from datetime import datetime, timedelta, timezone
import numpy as np, pandas as pd, MetaTrader5 as mt5

REP = {"C1": sys.argv[1], "I2": sys.argv[2]}
T0, T1 = [datetime.strptime(a, "%Y.%m.%d") for a in sys.argv[3:5]]
MAGIC = {"C1": 61001, "I2": 7302}
TOL = {"C1": pd.Timedelta("6h"), "I2": pd.Timedelta("15min")}
DEP = 40000

if not mt5.initialize(path=r"C:\MT5_JEV_DEMO\terminal64.exe"):
    sys.exit(f"attach failed: {mt5.last_error()}")
try:
    a = mt5.account_info()
    if a is None or a.trade_mode != 0:
        sys.exit("refusing: the attached account is not a demo account")
    d = mt5.history_deals_get(datetime(2026, 10, 1), datetime(2030, 1, 1))
    DD = pd.DataFrame(list(d), columns=d[0]._asdict().keys())
    syms = sorted(DD[DD.magic.isin(MAGIC.values())].symbol.unique())
    CS = {s: mt5.symbol_info(s).trade_contract_size for s in syms}
    M1 = {}
    for s in syms:   # server-time bounds passed as tz-aware UTC (naive = local time, see feedback_mt5_python_tz)
        r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, (T0 - timedelta(days=2)).replace(tzinfo=timezone.utc),
                                 (T1 + timedelta(hours=1)).replace(tzinfo=timezone.utc))
        M1[s] = pd.Series(r["close"], index=pd.to_datetime(r["time"], unit="s"))
finally:
    mt5.shutdown()

# unified deal frame: t, symbol, side (+1 buy / -1 sell), entry (in/out), vol, price, comm, swap, profit
DD["t"] = pd.to_datetime(DD.time_msc, unit="ms")
demo = {}
for k, m in MAGIC.items():
    x = DD[(DD.magic == m) & (DD.type <= 1)]
    demo[k] = pd.DataFrame(dict(t=x.t, symbol=x.symbol, side=np.where(x.type == 0, 1, -1), entry=np.where(x.entry == 0, "in", "out"),
                                vol=x.volume, price=x.price, comm=x.commission + x.fee, swap=x.swap, profit=x.profit)).reset_index(drop=True)


def tester(rep):
    t = open(f"C:/MT5_JEV_TEST/{rep}.htm", encoding="utf-16", errors="ignore").read(); out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        if len(c) >= 13 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[3] in ("buy", "sell") and c[12] != "end of test":
            f = lambda v: float(v.replace(" ", "").replace(",", "") or 0)
            out.append(dict(t=pd.Timestamp(c[0].replace(".", "-")), symbol=c[2], side=1 if c[3] == "buy" else -1, entry=c[4],
                            vol=f(c[5]), price=f(c[6]), comm=f(c[8]), swap=f(c[9]), profit=f(c[10])))
    return pd.DataFrame(out)


tst = {k: tester(r) for k, r in REP.items()}


def equity(D, t):
    """exact for linear contracts: costs + cash flows of all deals before t + open net position at t marked at the
    last M1 close before t (independent of FIFO/position matching)"""
    b = D[D.t < t]
    eq = float((b.comm + b.swap).sum())
    for s, g in b.groupby("symbol"):
        net = float((g.side * g.vol).sum())          # out deals carry the opposite side
        cash = float((-g.side * g.vol * g.price).sum())
        px = float(M1[s][M1[s].index < t].iloc[-1]) if abs(net) > 1e-9 else 0.0
        eq += (cash + net * px) * CS[s]
    return eq


days = pd.date_range(T0, T1, freq="D")
print(f"window {T0:%d.%m.%Y} -> {T1:%d.%m.%Y} (exclusive), aligned mark at 00:00 server each day\n")
curves = {}
for k in MAGIC:
    Dm = demo[k][(demo[k].t >= pd.Timestamp(T0) - pd.Timedelta("400D"))]
    e_d = pd.Series([equity(Dm, t) for t in days], index=days)
    e_t = pd.Series([equity(tst[k], t) for t in days], index=days)
    e_d, e_t = e_d - e_d.iloc[0], e_t - e_t.iloc[0]
    curves[k] = (e_d, e_t)
    nd = len(demo[k][(demo[k].t >= T0) & (demo[k].t < T1)]); nt = len(tst[k][(tst[k].t >= T0) & (tst[k].t < T1)])
    print(f"{k}: demo {e_d.iloc[-1]:+,.2f}  tester {e_t.iloc[-1]:+,.2f}  diff {e_d.iloc[-1] - e_t.iloc[-1]:+,.2f}  deals demo {nd} tester {nt}")
e_d = sum(c[0] for c in curves.values()) + DEP; e_t = sum(c[1] for c in curves.values()) + DEP
for n, e in (("demo", e_d), ("tester", e_t)):
    print(f"C1+I2 {n}: {e.iloc[-1] - DEP:+,.2f} ({e.iloc[-1] / DEP - 1:+.2%}), max daily-marked DD {(1 - e / e.cummax()).max():.2%}")
print("daily corr of changes:", round(e_d.diff().corr(e_t.diff()), 3))

# metric 2 of the frozen protocol: net position per symbol at T0 and T1 (lots, + long / - short), demo vs tester
print("\nnet positions (lots) at the aligned endpoints:")
for k in MAGIC:
    for t in (pd.Timestamp(T0), pd.Timestamp(T1)):
        for s in sorted(set(demo[k].symbol) | set(tst[k].symbol)):
            pos = [float((D[(D.t < t) & (D.symbol == s)].side * D[(D.t < t) & (D.symbol == s)].vol).sum()) for D in (demo[k], tst[k])]
            same = (np.sign(round(pos[0], 6)) == np.sign(round(pos[1], 6))) and (abs(pos[0] - pos[1]) <= 0.01 + 1e-9 or abs(pos[0] - pos[1]) <= 0.05 * max(abs(pos[0]), abs(pos[1])))
            print(f"{k} {t:%d.%m %H:%M} {s}: demo {pos[0]:+.2f}  tester {pos[1]:+.2f}  {'SAME' if same else 'DIFFERENT'}")

# deal matching + gap decomposition (window only)
print("\ngap decomposition (demo minus tester, $):")
for k in MAGIC:
    A = demo[k][(demo[k].t >= T0) & (demo[k].t < T1)].reset_index(drop=True)
    B = tst[k][(tst[k].t >= T0) & (tst[k].t < T1)].reset_index(drop=True)
    used, price_eff, matched = set(), 0.0, 0
    for i, b in B.iterrows():
        c = A[(A.symbol == b.symbol) & (A.side == b.side) & (A.entry == b.entry) & ((A.t - b.t).abs() <= TOL[k]) & (~A.index.isin(used))]
        if len(c):
            j = (c.t - b.t).abs().idxmin(); used.add(j); matched += 1; a = A.loc[j]
            price_eff += -(a.price - b.price) * b.side * min(a.vol, b.vol) * CS[b.symbol]   # paying more on a buy = negative
    d_comm = A.comm.sum() - B.comm.sum(); d_swap = A.swap.sum() - B.swap.sum()
    tot = curves[k][0].iloc[-1] - curves[k][1].iloc[-1]
    print(f"{k}: matched {matched}/{len(B)} tester deals (demo deals {len(A)}, unmatched demo {len(A) - len(used)}); "
          f"price/slippage {price_eff:+,.2f}  commission {d_comm:+,.2f}  swap {d_swap:+,.2f}  "
          f"residual (volume, timing, unmatched, floating) {tot - price_eff - d_comm - d_swap:+,.2f}  total {tot:+,.2f}")

if "--detail" in sys.argv:
    for k in MAGIC:
        A = demo[k][(demo[k].t >= T0) & (demo[k].t < T1)].copy(); B = tst[k][(tst[k].t >= T0) & (tst[k].t < T1)].copy()
        A["src"], B["src"] = "demo", "tester"
        if A.empty and B.empty:
            print(f"\n{k}: no deals in the window on either side"); continue
        X = pd.concat([A, B]).sort_values("t")
        X["d"] = X.t.dt.date
        g = X.groupby(["d", "src"]).agg(n=("t", "size"), vol=("vol", "sum"), pnl=("profit", "sum")).unstack("src")
        g.columns = [f"{a}_{b}" for a, b in g.columns]
        g = g.reindex(columns=[f"{a}_{b}" for a in ("n", "vol", "pnl") for b in ("demo", "tester")]).fillna(0)
        bad = g[(g.n_demo != g.n_tester) | ((g.vol_demo - g.vol_tester).abs() > 1e-6)]
        print(f"\n{k}: days where deal count or volume differ ({len(bad)} of {len(g)}):")
        print(bad.round(2).to_string())
