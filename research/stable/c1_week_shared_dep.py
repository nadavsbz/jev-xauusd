"""Tester C1 with the deposit equal to the demo account's shared equity (C1 + I2 + deposit) at T0.
- Windows up to 6.1.2027: descriptive only (frozen protocol appendix d4cd5ec, item b); does not change that verdict.
- From the window starting 6.1.2027: the DECISIVE tester run of docs/prereg/c1_demo_week_protocol_v2.md.
Demo side, read-only: refuses a non-demo account, sends nothing.
  shared equity(T0) = sum of every deal before T0 (deposit/balance deals included, all magics)
                      + floating P&L of every position open at T0, marked at the M1 close of the bar before T0.
  Known limitation: swap accrued on positions still open at T0 is not included (MT5 books it on the closing deal);
  a few dollars on ~44K, below lot rounding. Hedging accounts only (checked).
Tester: same as c1_demo_week.py (CryptoTrend_C1, c1_ecn_x15.set, real ticks, from 1.11.2026), deposit = shared equity(T0).
Prints the tester window result and the ETH/BTC deals inside the window, to set next to the demo's.
Usage: py -3.12 research/stable/c1_week_shared_dep.py 2026.12.23 2026.12.30 [--dry = demo side only]"""
import json, os, subprocess, sys
from datetime import datetime, timedelta, timezone
import pandas as pd, MetaTrader5 as mt5

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
START = datetime(2026, 11, 1)
T = [datetime.strptime(a, "%Y.%m.%d") for a in sys.argv[1:3]]

if not mt5.initialize(path=r"C:\MT5_JEV_DEMO\terminal64.exe"):
    sys.exit(f"attach failed: {mt5.last_error()}")
try:
    acc = mt5.account_info()
    if acc is None or acc.trade_mode != 0:
        sys.exit("refusing: the attached account is not a demo account")
    if acc.margin_mode != mt5.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING:
        # floating below = average of the position's entry deals; exact only when each position_id is one hedged position
        sys.exit("refusing: account is not hedging, the per-position floating calculation would be wrong")
    d = mt5.history_deals_get(datetime(2020, 1, 1), datetime(2030, 1, 1))
    D = pd.DataFrame(list(d), columns=d[0]._asdict().keys())
    D["t"] = pd.to_datetime(D.time_msc, unit="ms")
    D["net"] = D.profit + D.commission + D.swap + D.fee
    t0 = T[0]
    before = D[D.t < t0]
    syms = sorted(s for s in before.symbol.unique() if s)
    cs = {s: mt5.symbol_info(s).trade_contract_size for s in syms}
    u = t0.replace(tzinfo=timezone.utc)   # server time passed as tz-aware UTC (naive = local +2h)
    flo = 0.0
    for pid, g in before[before.symbol != ""].groupby("position_id"):
        sgn = {0: 1, 1: -1}
        vol = sum(sgn.get(r.type, 0) * r.volume for r in g.itertuples())
        if abs(vol) < 1e-9:
            continue
        ins = g[g.entry == 0]
        op = float((ins.price * ins.volume).sum() / ins.volume.sum())
        s = g.symbol.iloc[0]
        r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, u - timedelta(hours=6), u - timedelta(seconds=1))
        if r is None or len(r) == 0:
            sys.exit(f"no M1 price for {s} before {t0}")
        flo += (float(r[-1]["close"]) - op) * vol * cs[s]
finally:
    mt5.shutdown()

bal = float(before.net.sum())
dep = round(bal + flo, 2)
print(f"shared demo equity at {t0:%d.%m %H:%M}: balance {bal:,.2f} floating {flo:+,.2f} -> deposit {dep:,.2f}")
if "--dry" in sys.argv:
    sys.exit(0)

W = f"c1wkS_{T[0]:%Y%m%d}_{T[1]:%Y%m%d}"   # window in the report name: consecutive windows share an endpoint (Codex P2, PR #51)
q = [dict(name="Robo ECN demo", period="H1", deposit=int(round(dep)), leverage=100, model=4, overrides={}, symbol="BTCUSD",
          base_set="c1_ecn_x15.set", expert="Jev\\CryptoTrend_C1.ex5", report=f"{W}_{t:%Y%m%d}",
          to=t.strftime("%Y.%m.%d"), **{"from": "2026.11.01"}) for t in T]
qf = f"research/stable/q_c1wkS_{T[0]:%Y%m%d}_{T[1]:%Y%m%d}.json"
json.dump(q, open(qf, "w"), indent=1)
subprocess.run([sys.executable, "tools/run_queue.py", qf, "research/stable/c1wkS_results.jsonl"], check=True)
res = {}
for l in open("research/stable/c1wkS_results.jsonl", encoding="utf-8"):
    r = json.loads(l); res[r["report"]] = r
tst = {t: res[f"{W}_{t:%Y%m%d}"]["net"] for t in T}
print(f"tester C1 (v2: decisive for windows from 6.1.2027), deposit {dep:,.2f}: window {T[0]:%d.%m}-{T[1]:%d.%m} {tst[T[1]] - tst[T[0]]:+,.2f}")
print(f"window deals: py -3.12 research/stable/demo_tester_deals.py {W}_{T[1]:%Y%m%d} "
      f"<i2_report> {T[0]:%Y.%m.%d} {T[1]:%Y.%m.%d} --detail")
