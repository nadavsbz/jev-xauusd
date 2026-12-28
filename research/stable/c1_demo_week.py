"""C1 demo vs tester for one window [T0, T1) (Muse/Nadav: weekly comparison from day 0 = 23.12.2026).
Demo (read-only: attaches to the running demo terminal, refuses a non-demo account, sends nothing):
  C1 equity at T = net of all magic-61001 deals before T + open C1 positions at T marked at the M1 close of the bar before T.
Tester: CryptoTrend_C1, c1_ecn_x15.set (the demo's set), real ticks, 1.11.2026 -> T; the forced close at the end marks to market.
Window result = equity(T1) - equity(T0) on both sides.
Usage: py -3.12 research/stable/c1_demo_week.py 2026.12.23 2026.12.30"""
import json, os, subprocess, sys
from datetime import datetime, timedelta, timezone
import pandas as pd, MetaTrader5 as mt5

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
MAGIC, START, DEP = 61001, datetime(2026, 11, 1), 40000
T = [datetime.strptime(a, "%Y.%m.%d") for a in sys.argv[1:3]]

if not mt5.initialize(path=r"C:\MT5_JEV_DEMO\terminal64.exe"):
    sys.exit(f"attach failed: {mt5.last_error()}")
try:
    acc = mt5.account_info()
    if acc is None or acc.trade_mode != 0:
        sys.exit("refusing: the attached account is not a demo account")
    d = mt5.history_deals_get(START, datetime(2030, 1, 1))
    D = pd.DataFrame(list(d), columns=d[0]._asdict().keys())
    D = D[D.magic == MAGIC].copy()
    D["t"] = pd.to_datetime(D.time_msc, unit="ms")
    D["net"] = D.profit + D.commission + D.swap + D.fee
    syms = sorted(D.symbol.unique())
    cs = {s: mt5.symbol_info(s).trade_contract_size for s in syms}
    px = {}
    for t in T:
        for s in syms:
            # server-time values passed as tz-aware UTC: a naive datetime is converted from local time (+2h in Israel)
            u = t.replace(tzinfo=timezone.utc)
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, u - timedelta(hours=6), u - timedelta(seconds=1))
            if r is None or len(r) == 0:
                sys.exit(f"no M1 price for {s} before {t}")
            px[(s, t)] = float(r[-1]["close"])
finally:
    mt5.shutdown()


def demo_equity(t):
    before = D[D.t < t]
    real = float(before.net.sum())
    flo = 0.0
    for pid, g in before.groupby("position_id"):
        sgn = {0: 1, 1: -1}
        vol = sum(sgn[r.type] * r.volume for r in g.itertuples() if r.entry == 0) \
            + sum(sgn[r.type] * r.volume for r in g.itertuples() if r.entry == 1)   # out deals have the opposite type
        if abs(vol) < 1e-9:
            continue
        ins = g[g.entry == 0]
        op = float((ins.price * ins.volume).sum() / ins.volume.sum())
        s = g.symbol.iloc[0]
        flo += (px[(s, t)] - op) * vol * cs[s]
    return real, flo


demo = {}
for t in T:
    real, flo = demo_equity(t)
    demo[t] = real + flo
    print(f"demo C1 at {t:%d.%m %H:%M}: realised {real:+,.2f} floating {flo:+,.2f} -> {real + flo:+,.2f}")

q = [dict(name="Robo ECN demo", period="H1", deposit=DEP, leverage=100, model=4, overrides={}, symbol="BTCUSD",
          base_set="c1_ecn_x15.set", expert="Jev\\CryptoTrend_C1.ex5", report=f"c1wk_{t:%Y%m%d}",
          to=t.strftime("%Y.%m.%d"), **{"from": "2026.11.01"}) for t in T]
qf = f"research/stable/q_c1wk_{T[0]:%Y%m%d}_{T[1]:%Y%m%d}.json"
json.dump(q, open(qf, "w"), indent=1)
subprocess.run([sys.executable, "tools/run_queue.py", qf, "research/stable/c1wk_results.jsonl"], check=True)
res = {}
for l in open("research/stable/c1wk_results.jsonl", encoding="utf-8"):
    r = json.loads(l); res[r["report"]] = r
tst = {t: res[f"c1wk_{t:%Y%m%d}"]["net"] for t in T}
for t in T:
    print(f"tester C1 1.11 -> {t:%d.%m}: {tst[t]:+,.2f}")
dd, dt = demo[T[1]] - demo[T[0]], tst[T[1]] - tst[T[0]]
print(f"WINDOW {T[0]:%d.%m}-{T[1]:%d.%m}: demo {dd:+,.2f}  tester {dt:+,.2f}  diff {dd - dt:+,.2f} ({(dd - dt) / DEP:+.2%} of 40,000)")
