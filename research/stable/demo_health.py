"""Read-only health check of the C1/I2 demo terminal (Muse task 5, #45 28.12). Changes nothing.
If the demo terminal process is not running it reports ALERT and does NOT call mt5.initialize (that could start it).
Checks: process alive; account is demo; connected; algo trading allowed; BTCUSD tick age (crypto trades 24/7);
both EAs attached in the chart profile; time of the last EA init in the EA log (= last restart).
Usage: py -3.12 research/stable/demo_health.py   -> prints OK / ALERT lines; exit code 1 on any ALERT"""
import glob, os, subprocess, sys
from datetime import datetime, timezone

ROOT = r"C:\MT5_JEV_DEMO"
alerts, info = [], []

ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                     "Get-Process terminal64 -ErrorAction SilentlyContinue | ForEach-Object { $_.Path }"],
                    capture_output=True, text=True).stdout
if not any(p.strip().lower().startswith(ROOT.lower()) for p in ps.splitlines()):
    alerts.append("demo terminal process is NOT running (not started by this check)")
else:
    import MetaTrader5 as mt5
    if not mt5.initialize(path=ROOT + r"\terminal64.exe"):
        alerts.append(f"attach failed: {mt5.last_error()}")
    else:
        try:
            a, ti = mt5.account_info(), mt5.terminal_info()
            if a is None or a.trade_mode != 0:
                alerts.append("attached account is not a demo account -> stopped")
            else:
                (info if ti.connected else alerts).append(f"connected={ti.connected}")
                (info if ti.trade_allowed else alerts).append(f"algo trading allowed={ti.trade_allowed}")
                tk = mt5.symbol_info_tick("BTCUSD")
                # server clock = Israel clock (EET/EEST) -> compare the tick's server time with local wall time
                age_min = (datetime.now() - datetime.utcfromtimestamp(tk.time)).total_seconds() / 60 if tk else None
                line = f"BTCUSD last tick {datetime.utcfromtimestamp(tk.time):%d.%m %H:%M} server, {age_min:.0f} min old" if tk else "no BTCUSD tick"
                (info if (age_min is not None and age_min <= 10) else alerts).append(line)
        finally:
            mt5.shutdown()

chr_text = ""
for f in glob.glob(ROOT + r"\MQL5\Profiles\Charts\Default\*.chr"):
    try:
        chr_text += open(f, encoding="utf-16", errors="ignore").read()
    except OSError:
        pass
for ea in ("name=CryptoTrend_C1", "name=IndexNoise"):
    (info if ea in chr_text else alerts).append(f"{ea.split('=')[1]} attached in chart profile: {ea in chr_text}")

logs = sorted(glob.glob(ROOT + r"\MQL5\Logs\*.log"))
if logs:
    txt = open(logs[-1], encoding="utf-16", errors="ignore").read().splitlines()
    inits = [l for l in txt if " init" in l]
    info.append(f"last EA log {os.path.basename(logs[-1])}; last init line: {inits[-1].split(chr(9))[2] if inits else 'none'}"
                " (an init = terminal/EA restart; a restart in the middle of a bar can delay one rebalance)")

for l in info:
    print("OK   ", l)
for l in alerts:
    print("ALERT", l)
sys.exit(1 if alerts else 0)
