"""Descriptive (K=0): C1 demo execution cost by bar-open hour. For every magic-61001 demo deal since 1.11.2026:
cost_bps = side x (deal price - M1 close of the minute before) / that close x 1e4  (side +1 buy, -1 sell; M1 rates are bid,
so a buy also pays the spread). Read-only attach to the demo terminal; refuses a non-demo account.
Usage: py -3.12 research/stable/c1_exec_by_hour.py"""
from datetime import datetime, timedelta, timezone
import pandas as pd, MetaTrader5 as mt5
assert mt5.initialize(path=r"C:\MT5_JEV_DEMO\terminal64.exe")
try:
    acc = mt5.account_info()
    if acc is None or acc.trade_mode != 0:
        raise SystemExit("refusing: not a demo account")
    d = mt5.history_deals_get(datetime(2026, 11, 1), datetime(2030, 1, 1))
    D = pd.DataFrame(list(d), columns=d[0]._asdict().keys())
    D = D[(D.magic == 61001) & (D.volume > 0)].copy()
    D["t"] = pd.to_datetime(D.time_msc, unit="ms")
    rows = []
    for r in D.itertuples():
        m = r.t.floor("min").to_pydatetime().replace(tzinfo=timezone.utc)   # server time as tz-aware UTC (naive = local, +2h)
        q = mt5.copy_rates_range(r.symbol, mt5.TIMEFRAME_M1, m - timedelta(minutes=10), m - timedelta(seconds=1))
        if q is None or len(q) == 0:
            continue
        ref = float(q[-1]["close"]); spr = int(q[-1]["spread"])
        side = 1 if r.type == 0 else -1
        rows.append((r.t, r.t.hour, r.symbol, side, r.volume, 1e4 * side * (r.price - ref) / ref,
                     side * (r.price - ref) * r.volume * mt5.symbol_info(r.symbol).trade_contract_size, spr))
finally:
    mt5.shutdown()
X = pd.DataFrame(rows, columns=["t", "hour", "sym", "side", "vol", "bps", "usd", "spread_pts_prev"])
X.to_csv("data/derived/demo_c1i2/c1_exec_by_hour.csv", index=False)
g = X.groupby(["hour", "side"]).agg(n=("bps", "size"), mean_bps=("bps", "mean"), median_bps=("bps", "median"), usd=("usd", "sum")).round(2)
print(g.to_string())
print(X.groupby("hour").agg(n=("bps", "size"), mean_bps=("bps", "mean"), usd=("usd", "sum")).round(2).to_string())
print("total cost vs prev-minute close: %.2f USD over %d deals" % (X.usd.sum(), len(X)))
