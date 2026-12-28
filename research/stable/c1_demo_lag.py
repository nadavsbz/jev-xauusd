"""Read-only: C1 demo deals (magic 61001) - delay from the H6 bar open (server time). Refuses non-demo."""
from datetime import datetime
import pandas as pd, MetaTrader5 as mt5

if not mt5.initialize(path=r"C:\MT5_JEV_DEMO\terminal64.exe"):
    raise SystemExit(mt5.last_error())
try:
    a = mt5.account_info()
    if a is None or a.trade_mode != 0:
        raise SystemExit("refusing: not demo")
    d = mt5.history_deals_get(datetime(2026, 11, 1), datetime(2030, 1, 1))
finally:
    mt5.shutdown()
D = pd.DataFrame(list(d), columns=d[0]._asdict().keys())
D = D[(D.magic == 61001) & (D.type <= 1)].copy()
D["t"] = pd.to_datetime(D.time_msc, unit="ms")
D["bar"] = D.t.dt.floor("6h")
D["lag_s"] = (D.t - D.bar).dt.total_seconds()
print("deals", len(D), "first", D.t.min(), "last", D.t.max())
print(D.lag_s.describe(percentiles=[.5, .9, .95, .99]).round(1).to_string())
print("lag > 60s:", int((D.lag_s > 60).sum()), " > 10min:", int((D.lag_s > 600).sum()), " > 1h:", int((D.lag_s > 3600).sum()))
late = D[D.lag_s > 60]
print(late[["t", "symbol", "type", "volume", "lag_s"]].to_string(index=False) if len(late) else "no late deals")
# bars with a rebalance per day-hour
print(D.groupby(D.bar.dt.hour).size().to_string())
