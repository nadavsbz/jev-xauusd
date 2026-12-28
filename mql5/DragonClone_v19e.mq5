//+------------------------------------------------------------------+
//| (docs/BD_CLONE.md), for the tester only. Input names are those of |
//| the BD .set files, so bd_3digit_cal.set loads as it is.           |
//| Measured from 14,286 baskets of bd_cal_full:                      |
//|  - entry on a new M15 bar: buy if close > EMA(EmaPeriod),          |
//|    sell if below (99.4% agreement at EMA 98-100); one basket per  |
//|    side, both sides may be open (hedge), new baskets only between |
//|    Start_Hour and End_Hour                                        |
//|  - lot = Lot_Init_ x Martin_^(level-1), capped at MaxLot_          |
//|  - distance = Fix_Distance points up to level Order_dinamic_distance-1,|
//|    then Dynamic_distance_start x Distance_multiplier^(k)           |
//|  - exit: basket trailing on the average price, start iTS points,  |
//|    distance iTD points (TP_ as a hard take profit)                |
//|  - Overlap from OverlapOrderNumber orders: close the newest order |
//|    together with the oldest (worst) when their sum is >= OverlapPercent% |
//|    of the worst order's loss                                       |
//| Built-in guards (all off by default, docs/BD_CLONE.md):           |
//|  G_Crash: no new basket/level after a fast M1 crash score          |
//|  G_Context: no basket against the D1 EMA                          |
//|  G_BasketStopPct: close a basket whose floating loss > X% equity  |
//|  G_MaxLevelInCrash: during a crash no levels beyond this          |
//|  LevelStopK (v12): close the basket where level k+1 would open    |
//|  Use_Stoh (v13): BD's Stochastic entry filter, rule by StochRule  |
//|  Martin2_ (v14): from level Martin2From+1 the lot grows by Martin2_  |
//|  BeFromLevel (v15): a basket with this many orders closes at breakeven + BeMinPts |
//|  WatTF (v15): Ramil's WAT indicator (buf0 green/up, buf1 red/down), |
//|    WatEntry = new baskets only with its colour, WatCutLevel = cut a  |
//|    basket with that many orders while WAT shows the opposite colour  |
//| v19 (22.12.2026, Issue #45): execution only, no trading rule changed:|
//|  - every close/modify checks its retcode, retries up to ExecRetries |
//|    times, and logs each failure; the trailing state of a side is    |
//|    reset only when no position of that side is left                 |
//|  - OnInit restores the trailing state: v19c from terminal global    |
//|    variables (survive an EA restart), else from the server stops   |
//|  - refuses a real account unless AllowLive = true                   |
//|  - LogEvents: CSV of events and one row per finished chain (no      |
//|    account number or other secrets)                                 |
//+------------------------------------------------------------------+
#property strict
#property tester_indicator "WAT.ex5"
#include <Trade\Trade.mqh>

input string qw0 = "//--- Basic parameters ---//";
input bool   NewCycle_ = true;
input bool   Flag_Trade_Buy_ = true;
input bool   Flag_Trade_Sell_ = true;
input bool   flag_Hand_Ord = false;
input bool   Flag_Use_hedge = true;
input string sOrdComm = "DragonClone";
input int    MaxSpred = 200;
input bool   LogSpread = false;
input bool   OneAddPerBar = true;     // ours, measured: BD never adds more than one level per basket per M15 bar       // ours: print the spread at every new M15 bar in trading hours (calibration)
input bool   LotFromNewest = true;    // ours, measured: next grid lot = newest open order x Martin_
input int    EntryTickDelay = 0;      // ours, measured 25.10: a third of BD first entries fill at a later tick of the bar-open second
input bool   TrailBySL = true;        // ours, measured 25.10: BD basket exits never below iTS-iTD, i.e. a real stop at the server
input bool   OpenUsesBarAdd = true;   // ours, measured: no level 2 in the bar where the basket opened
input bool   LotFromOldest = true;    // ours, measured 25.10: next lot = oldest open lot x Martin_^(open count); explains 3.11/4.63/4.67 after Overlap
input bool   EntryRetrySpread = true;  // ours, VERIFIED 25.10 with MaxSpred=200 (reproduces the 28.5.2026 14:30 wipe): a bar skipped for spread is retried on later ticks of the same bar
input bool   OverlapResetsTrail = false; // ours, tested 25.10 (exp4_jun26): no effect on any deal; kept off
input bool   TrailIncludesSwap = true;  // ours, VERIFIED 25.10 (8.6.2026 02:28, reproduces the June wipe): basket trailing counts from the breakeven price incl. swap
input bool   OverlapAtCount = true;
input string qw9 = "//--- v7 (ours) ---//";
input double P_At = 0;                // v5b: at this loss % of balance close the oldest positions (0 = off)
input double P_Frac = 0.5;            // v5b: share of the side's volume to close, once per basket
input double G_FloorPct = 0;          // live-like guard (user, manual report): equity floor = balance x (1 - this %) (0 = off)
input int    G_FloorDays = 14;         // ...the floor is reset to the current balance every this many days
input int    G_FloorFrom = 20260403;   // ...and only from this date, YYYYMMDD (account 1 had no guard before 3.4.2026)
input string qw8 = "//--- v7h (ours) ---//";
input int    LotAfterOverlap = 0;     // v7: after an Overlap cap the next lots: 1 closed oldest, 2 closed newest, 3 closed newest / Martin_, 4 base lot x Martin_^open count (0 = off)
input double MaxLotMult = 0;          // v7: cap every lot at the level-1 lot x this (0 = off)
input int    DayOffMask = 0;          // v7: weekdays without NEW baskets, bits Mon=1 Tue=2 Wed=4 Thu=8 Fri=16 (0 = off)
input int    NewsPauseFrom = 0;       // v7: fixed daily pause start, server HHMM (0 = off)
input int    NewsPauseMin = 0;        // v7: ...its length in minutes
input string NewsFile = "";           // v7: event times file in Common\\Files, one unix time (server clock) per line ('' = off)
input int    NewsBeforeMin = 30;      // v7: pause starts this many minutes before an event
input int    NewsAfterMin = 60;
input bool   NewsCloseAll = false;    // v18 (t309, 20.11.2026): inside the news window close all positions and open nothing       // v7: ...and ends this many minutes after it
input int    RandDayPct = 0;          // v7 control: no new baskets on this % of weekdays, drawn per day (0 = off; 40 = as many days as Thu+Fri)
input int    RandSeed = 1;            // v7 control: ...the seed of that draw   // ours, measured 25.10: Overlap fires with OverlapOrderNumber orders on the side (>=), not more
input int    Start_Hour = 2;
input int    End_Hour = 21;
input long   Magic = 5555;
input string qw1 = "//--- Black Dragon parametrs ---//";
input int    TF_DB = 0;
input int    EmaPeriod = 99;           // ours: the trend EMA on M15 (measured)
input string qw2 = "//--- Modified_stochastic---//";
input bool   Use_Stoh = false;
input int    TF_Stoh = 0;
input int    Up_Level = 90;
input int    Down_Level = 10;
input int    KPeriod = 7;
input int    DPeriod = 1;
input int    Slowing = 2;
input string qw3 = "//--- Strategy Settings ---//";
input int    MaxOrdersBuy = 10;
input int    MaxOrdersSell = 10;
input double Lot_Init_ = 0.01;
input bool   Autolot_ = false;
input double Autolotsize_ = 1000;
input double Martin_ = 1.5;
input double MaxLot_ = 5.0;
input int    TP_Mode = 1;
input int    TP_ = 2000;
input int    SL_Mode = 1;
input int    SL_ = 0;
input int    Trail_Mode = 1;
input int    iTS = 600;
input int    iTD = 100;
input bool   Overlap = true;
input int    OverlapOrderNumber = 7;
input double OverlapPercent = 3;
input int    MinuteStop = 0;
input string qw4 = "//--- Distance settings ---//";
input int    Fix_Distance = 3000;
input int    Order_dinamic_distance = 6;
input int    Dynamic_distance_start = 2000;
input double Distance_multiplier = 1.2;
input string qw5 = "//--- News Setting ---//";
input bool   Flag_Use_News = false;
input string qw7 = "//--- Built-in guards (ours) ---//";
input bool   G_Crash = false;
input int    G_CrashBars = 15;
input double G_CrashMult = 3.0;        // drop over G_CrashBars M1 bars > this x avg M1 range x sqrt(bars)
input int    G_CrashPauseMin = 120;
input int    G_MaxLevelInCrash = 3;    // during a crash pause, no levels beyond this
input bool   G_Context = false;
input int    G_ContextEma = 50;
input int    FloorPauseDays = 0;      // v10: after a floor cut, no new baskets for this many days (0 = off)
input int    TrendDays = 0;           // v10: strong trend = move of the last TrendDays closed D1 bars ... (0 = off)
input double TrendK = 2.0;            // v10: ... above this x the average D1 range of the last 20 bars
input int    TrendMode = 1;           // v10: 1 = no new basket against the trend, 2 = no new basket at all
input bool   TrendBlockAdds = false;  // v10: no new grid levels on the side against the trend
input int    DonchMode = 0;           // v11: C1 trend state filter: 0 off, 1 no new basket against it, 2 + no new levels against it
input double DonchThr = 0.5;          // v11: |state| at least this counts as a trend
input double DDScalePct = 0;          // v11: equity this % below its peak since G_FloorFrom -> smaller lots (0 = off)
input double DDScaleMult = 0.5;       // v11: lot multiplier while in that drawdown
input double G_BasketStopPct = 0;      // 0 = off; close a basket at this floating loss, % of equity
input int    StochRule = 1;            // v13: with Use_Stoh: 1 = EMA side AND stochastic at the edge (buy < Down_Level, sell > Up_Level), 2 = the stochastic edge alone picks the side
input int    StochBar = 1;             // v13: the stochastic bar read (1 = last closed bar, 0 = the bar now opening)
input double Martin2_ = 0;            // v14 (user 8.11.2026): from level Martin2From+1 on, lot = the level-Martin2From lot x Martin2_^(level - Martin2From) (0 = off)
input int    Martin2From = 6;         // v14: ...the last level that keeps Martin_
input int    BeFromLevel = 0;          // v15 (user 9.11.2026): a basket with at least this many orders closes as soon as it is BeMinPts above breakeven (0 = off)
input int    BeMinPts = 0;             // v15: ...points above the breakeven price incl. swap (0 = any profit)
input int    WatTF = 0;                // v15 (Ramil, group 2026): WAT timeframe in minutes, read on the last closed bar (0 = off)
input bool   WatEntry = false;         // v15: new baskets only in the WAT colour (buy green, sell red)
input int    WatCutLevel = 0;          // v15: cut a basket with at least this many orders while WAT is the opposite colour (0 = off)
input bool   WatLog = false;           // v15: print the WAT colour on every new WAT bar (colour check)
input double StepVolK = 0;            // v17 (Grok R1, 18.11.2026): level distance >= StepVolK x median M15 range of the last 5 days (0 = off)
input int    ThrottleAdds = 0;         // v16 (GPT t284, 17.11.2026): adds filled within ThrottleWinMin that start a pause (0 = off)
input int    ThrottleWinMin = 60;      // v16: ...rolling window, minutes
input int    ThrottleCoolMin = 180;    // v16: ...pause after the last of them, minutes; afterwards one add per pause
input int    LevelStopK = 0;           // v12 (user idea 7.11.2026): when the basket has this many levels and the next level would open, close the whole basket instead (0 = off)
input string qw10 = "//--- v19 execution (ours) ---//";
input bool   AllowLive = false;        // v19: false = refuse to run on a real account (demo and tester only)
input int    ExecRetries = 3;          // v19: attempts per close/modify before giving up until the next tick
input bool   LogEvents = false;        // v19: write MQL5/Files/<LogPrefix>_events.csv and <LogPrefix>_chains.csv
input string LogPrefix = "DragonClone_v19c";
input int    TestFailPct = 0;           // v19 tester only: this % of close/modify attempts fail on purpose (fault injection; ignored outside the tester)
input int    TestFailSeed = 7;
input int    TestRestartMin = 0;        // v19 tester only: every this many minutes forget the trailing state and rebuild it from the server stops, as after an EA restart (0 = off)
input bool   TestRestartOnEvent = false; // v19d tester only: also restart on the tick right after a partial side close or an Overlap pair close (Codex PR 44, P1)
input bool   KeepTrailOnFail = true;   // v19: false = the v18 behaviour (trailing state reset even when a close failed), for the equivalence proof only

CTrade trade;
int hEma, hEmaD, hSto = INVALID_HANDLE, hWat = INVALID_HANDLE;
ENUM_TIMEFRAMES WatPeriod() { switch(WatTF) { case 1: return PERIOD_M1; case 5: return PERIOD_M5; case 15: return PERIOD_M15; case 30: return PERIOD_M30; case 60: return PERIOD_H1; case 240: return PERIOD_H4; } return PERIOD_D1; }
int WatDir()   // v15: 0 = green (up), 1 = red (down), -1 = none or not ready; last closed bar only (no repaint of the forming bar)
  {
   if(hWat == INVALID_HANDLE) return -1;
   double g[1], r[1];
   if(CopyBuffer(hWat, 0, 1, 1, g) != 1 || CopyBuffer(hWat, 1, 1, 1, r) != 1) return -1;
   bool gOn = g[0] != EMPTY_VALUE && g[0] != 0, rOn = r[0] != EMPTY_VALUE && r[0] != 0;
   if(gOn && !rOn) return 0;
   if(rOn && !gOn) return 1;
   return -1;
  }
datetime lastBar = 0, crashUntil = 0, lastAddBar[2] = {0, 0};
bool pDone[2];
double ovNewV[2], ovOldV[2]; int ovCnt[2];
double hiWater[2], peakBasketProfit[2], trailAvg[2];
bool trailOn[2];

int OnInit()
  {
   hEma = iMA(_Symbol, PERIOD_M15, EmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   hEmaD = iMA(_Symbol, PERIOD_D1, G_ContextEma, 0, MODE_EMA, PRICE_CLOSE);
   if(hEma == INVALID_HANDLE || hEmaD == INVALID_HANDLE) return INIT_FAILED;
   // v13: Close/Close, measured 8.11.2026 (research/bd1/stoch_infer.py): 96.5% of the original EA's 2022 baskets sit at the edge with it, Low/High fits worse
   if(Use_Stoh) { hSto = iStochastic(_Symbol, (ENUM_TIMEFRAMES)TF_Stoh, KPeriod, DPeriod, Slowing, MODE_SMA, STO_CLOSECLOSE); if(hSto == INVALID_HANDLE) return INIT_FAILED; }
   if(WatTF > 0) { hWat = iCustom(_Symbol, WatPeriod(), "WAT"); if(hWat == INVALID_HANDLE) return INIT_FAILED; }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING) { Print("DragonClone needs a hedging account"); return INIT_FAILED; }
   if(!MQLInfoInteger(MQL_TESTER) && AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_REAL && !AllowLive)
     { Alert("DragonClone v19e: real account and AllowLive=false - not trading"); return INIT_FAILED; }
   trade.SetExpertMagicNumber(Magic);
   trailOn[0] = trailOn[1] = false; hiWater[0] = hiWater[1] = 0;
   if(NewsFile != "" && LoadNews() <= 0) { Print("v7: NewsFile set but no events loaded"); return INIT_PARAMETERS_INCORRECT; }
   if(TestFailPct > 0) MathSrand(TestFailSeed);
   gvKey = GvKey();   // v19d: an account change reinitialises the EA
   RestoreTrail();
   return INIT_SUCCEEDED;
  }

double B(int h, int s) { double v[1]; return CopyBuffer(h, 0, s, 1, v) == 1 ? v[0] : 0; }

double LotFor(int level)   // level 1..N
  {
   double l = Lot_Init_;
   if(Autolot_) l = MathMax(0.01, NormalizeDouble(AccountInfoDouble(ACCOUNT_BALANCE) / Autolotsize_ * 0.01 * DDMult(), 2));
   l = NormalizeDouble(l * MathPow(Martin_, level - 1), 2);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   return MathMin(MathMax(l, vmin), MaxLot_);
  }

double NextLot(double newestV)   // the level whose lot is the newest open order, plus one (BD rounds from Lot_Init_, not step by step)
  {
   int k = 1; double best = DBL_MAX;
   for(int lv = 1; lv <= 60; lv++) { double d = MathAbs(LotFor(lv) - newestV); if(d < best - 1e-9) { best = d; k = lv; } }
   return LotFor(k + 1);
  }

double OldestLot(double oldestV, int n)   // oldest open lot x Martin_^n (25.10: 0.41 x 1.5^5 = 3.11, 0.61 x 1.5^5 = 4.63)
  {
   double l = NormalizeDouble(oldestV * MathPow(Martin_, n), 2);
   return MathMin(MathMax(l, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN)), MaxLot_);
  }

double DistFor(int level)  // distance before opening order number `level` (2..N), in price
  {
   if(level < Order_dinamic_distance) return Fix_Distance * _Point;
   return Dynamic_distance_start * _Point * MathPow(Distance_multiplier, level - Order_dinamic_distance);
  }

struct Bsk { int n; double swap; double newestV; double oldestV; double vol; double pv; double last; double profit; ulong oldest; double oldestP; ulong newest; double newestP; datetime oldestT; datetime newestT; };

void Scan(int side, Bsk &b)   // side 0 buy, 1 sell
  {
   b.n = 0; b.swap = 0; b.newestV = 0; b.oldestV = 0; b.vol = 0; b.pv = 0; b.last = 0; b.profit = 0; b.oldest = 0; b.newest = 0; b.oldestT = D'2100.01.01'; b.newestT = 0; b.oldestP = 0; b.newestP = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1;
      if(s != side) continue;
      double v = PositionGetDouble(POSITION_VOLUME), p = PositionGetDouble(POSITION_PRICE_OPEN);
      double pr = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
      datetime ot = (datetime)PositionGetInteger(POSITION_TIME);
      b.n++; b.swap += PositionGetDouble(POSITION_SWAP); b.vol += v; b.pv += v * p; b.profit += pr;
      if(ot < b.oldestT) { b.oldestT = ot; b.oldest = t; b.oldestP = pr; b.oldestV = v; }
      if(ot >= b.newestT) { b.newestT = ot; b.newest = t; b.newestP = pr; b.last = p; b.newestV = v; }
     }
  }

// ---- v19: checked execution, state restore, event log ----
int evH = INVALID_HANDLE, chH = INVALID_HANDLE;
datetime chStart[2] = {0, 0}; int chMaxN[2] = {0, 0}; double chMaxVol[2] = {0, 0}, chWorst[2] = {0, 0};
string chWhy[2] = {"", ""}; int chFails[2] = {0, 0};
int OpenLog(string name, string header)
  {
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ);
   if(h == INVALID_HANDLE) return h;
   if(FileSize(h) == 0) FileWriteString(h, header + "\n");
   FileSeek(h, 0, SEEK_END);
   return h;
  }
void Ev(string kind, int side, string detail)
  {
   if(!LogEvents) return;
   if(evH == INVALID_HANDLE) evH = OpenLog(LogPrefix + "_events.csv", "time,kind,side,bid,ask,spread,detail");
   if(evH == INVALID_HANDLE) return;
   FileWriteString(evH, StringFormat("%s,%s,%s,%.2f,%.2f,%d,%s\n", TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), kind,
                   side == 0 ? "buy" : side == 1 ? "sell" : "-", SymbolInfoDouble(_Symbol, SYMBOL_BID), SymbolInfoDouble(_Symbol, SYMBOL_ASK),
                   (int)SymbolInfoInteger(_Symbol, SYMBOL_SPREAD), detail));
   FileFlush(evH);
  }
bool Inject()   // fault injection, tester only
  {
   if(TestFailPct <= 0 || !MQLInfoInteger(MQL_TESTER)) return false;
   return MathRand() % 100 < TestFailPct;
  }
datetime mktClosedLog = 0;
bool MarketClosed(uint rc, int side, string what)   // 10018: no point retrying on this tick; log at most once a minute
  {
   if(rc != TRADE_RETCODE_MARKET_CLOSED) return false;
   if(TimeCurrent() - mktClosedLog >= 60) { mktClosedLog = TimeCurrent(); Ev("MARKET_CLOSED", side, what); }
   return true;
  }
bool CloseChecked(ulong t, string why, int side)
  {
   for(int k = 1; k <= MathMax(1, ExecRetries); k++)
     {
      if(!PositionSelectByTicket(t)) return true;   // already gone (stop hit at the server or closed elsewhere)
      if(Inject()) { if(side >= 0) chFails[side]++; Ev("CLOSE_FAIL", side, StringFormat("%s try %d injected", why, k)); continue; }
      bool ok = trade.PositionClose(t);
      uint rc = trade.ResultRetcode();
      if(ok && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL) && !PositionSelectByTicket(t)) return true;
      if(MarketClosed(rc, side, "close " + why)) return false;
      if(side >= 0) chFails[side]++;
      Ev("CLOSE_FAIL", side, StringFormat("%s try %d retcode %u %s", why, k, rc, trade.ResultRetcodeDescription()));
     }
   return false;
  }
bool ModifyChecked(ulong t, double sl, double tp, int side)
  {
   for(int k = 1; k <= MathMax(1, ExecRetries); k++)
     {
      if(!PositionSelectByTicket(t)) return true;
      if(Inject()) { if(side >= 0) chFails[side]++; Ev("MODIFY_FAIL", side, StringFormat("sl %.2f try %d injected", sl, k)); continue; }
      bool ok = trade.PositionModify(t, sl, tp);
      uint rc = trade.ResultRetcode();
      if(ok && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_NO_CHANGES)) return true;
      if(MarketClosed(rc, side, "modify")) return false;
      if(side >= 0) chFails[side]++;
      Ev("MODIFY_FAIL", side, StringFormat("sl %.2f try %d retcode %u %s", sl, k, rc, trade.ResultRetcodeDescription()));
     }
   return false;
  }
int SideCount(int side)
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1) == side) n++;
     }
   return n;
  }
string GvKey()   // v19d: account + server in the key, as a short hash (no account details in names or logs; Codex PR 44, P2)
  {
   string id = IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "@" + AccountInfoString(ACCOUNT_SERVER);
   uint h = 2166136261; uchar c[]; int n = StringToCharArray(id, c);
   for(int i = 0; i < n; i++) { h ^= c[i]; h *= 16777619; }
   return StringFormat("%08X", h);
  }
string gvKey = "";
string GvName(int side, string k) { if(gvKey == "") gvKey = GvKey(); return StringFormat("DC19e_%s_%I64d_%s_%d_%s", gvKey, Magic, _Symbol, side, k); }
void DropTrail(int side)   // v19d: forget the saved state whenever the trailing is switched off (Grok review: ClearTrail left it)
  {
   if(GlobalVariableCheck(GvName(side, "sl"))) { GlobalVariableDel(GvName(side, "sl")); GlobalVariableDel(GvName(side, "tlo")); GlobalVariableDel(GvName(side, "thi")); }
  }
bool SideTickets(int side, ulong &lo, ulong &hi)   // v19e: lowest and highest POSITION_IDENTIFIER of the open side (stable when the server swaps a ticket, Codex PR 44 P1)
  {
   lo = 0; hi = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1) != side) continue;
      ulong id = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
      if(lo == 0 || id < lo) lo = id; if(id > hi) hi = id;
     }
   return hi > 0;
  }
// v19d (Codex PR 44, two P1): save the stop as an absolute price, not as a distance from an average that may change
// before the restore; and identify the chain by its range of position identifiers, not by its oldest position, which an
// Overlap or a partial close can remove. Identifiers only grow and survive a ticket swap (v19e), so a new chain after a
// flat side never falls inside the saved range.
void SaveTrail(int side, double stopPx)
  {
   if(!trailOn[side] || stopPx <= 0) { DropTrail(side); return; }
   ulong lo, hi; if(!SideTickets(side, lo, hi)) { DropTrail(side); return; }
   GlobalVariableSet(GvName(side, "sl"), stopPx); GlobalVariableSet(GvName(side, "tlo"), (double)lo); GlobalVariableSet(GvName(side, "thi"), (double)hi);
  }
void RestoreTrail()   // after a restart: rebuild the trailing from the saved stop and from the tightest stop at the server
  {
   if(Trail_Mode <= 0 || !TrailBySL) return;
   for(int side = 0; side < 2; side++)
     {
      Bsk b; Scan(side, b);
      if(b.n == 0) { DropTrail(side); continue; }
      double sg = side == 0 ? 1 : -1, avg = b.pv / b.vol, best = 0;
      if(TrailIncludesSwap) avg -= sg * b.swap / (b.vol * SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE) / SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE));
      bool inRange = false; double gsl = 0, glo = 0, ghi = 0;
      bool gv = GlobalVariableGet(GvName(side, "sl"), gsl) && GlobalVariableGet(GvName(side, "tlo"), glo) && GlobalVariableGet(GvName(side, "thi"), ghi);
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong t = PositionGetTicket(i);
         if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
         if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1) != side) continue;
         double sl = PositionGetDouble(POSITION_SL);
         if(sl > 0 && (best == 0 || sg * (sl - best) > 0)) best = sl;
         double pid = (double)PositionGetInteger(POSITION_IDENTIFIER);
         if(gv && pid >= glo && pid <= ghi) inRange = true;
        }
      gv = gv && inRange && gsl > 0;   // the saved state belongs to a chain that still has a position open
      if(!gv) DropTrail(side);
      if(best == 0 && !gv) continue;
      double stop = best;
      if(gv && (stop == 0 || sg * (gsl - stop) > 0)) stop = gsl;   // never looser than either source
      trailOn[side] = true; trailAvg[side] = avg;
      hiWater[side] = sg * (stop - avg) + iTD * _Point;
      if(chStart[side] == 0) chStart[side] = b.oldestT;
      Ev("RESTORE", side, StringFormat("stop %.2f saved %.2f server %.2f avg %.2f orders %d", stop, gv ? gsl : 0, best, avg, b.n));
     }
  }
bool pendRestart = false;   // v19d tester: restart on the next tick after a partial close or an Overlap
void SimRestart()   // tester only: what OnInit leaves after a reload, then the restore
  {
   static datetime next = 0;
   if((TestRestartMin <= 0 && !TestRestartOnEvent) || !MQLInfoInteger(MQL_TESTER)) return;   // memory is lost, the global variables stay
   bool due = false;
   if(TestRestartMin > 0)
     {
      if(next == 0) next = TimeCurrent() + TestRestartMin * 60;
      if(TimeCurrent() >= next) { next = TimeCurrent() + TestRestartMin * 60; due = true; }
     }
   if(TestRestartOnEvent && pendRestart) due = true;
   pendRestart = false;
   if(!due) return;
   double before[2];   // the effective stop before the restart, recomputed after the restore: it must not be looser
   for(int s = 0; s < 2; s++) { double sg = s == 0 ? 1 : -1; before[s] = trailOn[s] && trailAvg[s] > 0 ? trailAvg[s] + sg * (hiWater[s] - iTD * _Point) : 0; }
   trailOn[0] = trailOn[1] = false; hiWater[0] = hiWater[1] = 0; trailAvg[0] = trailAvg[1] = 0;
   RestoreTrail();
   for(int s = 0; s < 2; s++)
     {
      if(before[s] == 0 || SideCount(s) == 0) continue;
      double sg = s == 0 ? 1 : -1, after = trailOn[s] ? trailAvg[s] + sg * (hiWater[s] - iTD * _Point) : 0;
      if(after == 0 || sg * (before[s] - after) > _Point) Ev("RESTORE_LOOSE", s, StringFormat("before %.2f after %.2f", before[s], after));
     }
  }
void ChainEndIfFlat(int side)   // v19d: close the chain record at once, before a new chain can open on the same tick (Codex PR 44, P2)
  {
   if(chStart[side] == 0 || SideCount(side) > 0) return;
   Bsk e; Scan(side, e); ChainTrack(side, e);
  }
void ChainTrack(int side, Bsk &b)   // called every tick for each side
  {
   if(b.n > 0)
     {
      if(chStart[side] == 0) { chStart[side] = b.oldestT; chMaxN[side] = 0; chMaxVol[side] = 0; chWorst[side] = 0; chWhy[side] = ""; chFails[side] = 0; }
      chMaxN[side] = MathMax(chMaxN[side], b.n); chMaxVol[side] = MathMax(chMaxVol[side], b.vol); chWorst[side] = MathMin(chWorst[side], b.profit);
      return;
     }
   if(chStart[side] == 0) return;
   // the chain ended: realised result and how the last position left, from the deal history
   double pl = 0; string how = chWhy[side];
   if(LogEvents && HistorySelect(chStart[side] - 1, TimeCurrent() + 1))
     {
      long ids[]; int ni = 0; ulong lastOut = 0; datetime lastT = 0;
      int inType = side == 0 ? DEAL_TYPE_BUY : DEAL_TYPE_SELL;
      for(int i = 0; i < HistoryDealsTotal(); i++)
        {
         ulong d = HistoryDealGetTicket(i);
         if(HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol || HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN) continue;
         if(HistoryDealGetInteger(d, DEAL_MAGIC) != Magic || HistoryDealGetInteger(d, DEAL_TYPE) != inType) continue;
         ArrayResize(ids, ni + 1); ids[ni++] = HistoryDealGetInteger(d, DEAL_POSITION_ID);
        }
      for(int i = 0; i < HistoryDealsTotal(); i++)
        {
         ulong d = HistoryDealGetTicket(i);
         long pid = HistoryDealGetInteger(d, DEAL_POSITION_ID); bool mine = false;
         for(int j = 0; j < ni; j++) if(ids[j] == pid) { mine = true; break; }
         if(!mine) continue;
         pl += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(d, DEAL_FEE);
         datetime dt = (datetime)HistoryDealGetInteger(d, DEAL_TIME);
         if(HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN && dt >= lastT) { lastT = dt; lastOut = d; }
        }
      if(lastOut > 0)
        {
         long r = HistoryDealGetInteger(lastOut, DEAL_REASON), mg = HistoryDealGetInteger(lastOut, DEAL_MAGIC);
         string src = r == DEAL_REASON_SL ? "server_sl" : r == DEAL_REASON_TP ? "server_tp" : r == DEAL_REASON_SO ? "stopout"
                    : r == DEAL_REASON_EXPERT ? (mg == Magic ? "ea" : "other_ea") : r == DEAL_REASON_CLIENT ? "manual_desktop"
                    : r == DEAL_REASON_MOBILE ? "manual_mobile" : r == DEAL_REASON_WEB ? "manual_web" : "other";
         how = how == "" ? src : how + "/" + src;
        }
     }
   if(LogEvents)
     {
      if(chH == INVALID_HANDLE) chH = OpenLog(LogPrefix + "_chains.csv", "start,end,side,max_orders,max_lots,worst_float,result,close_reason,exec_failures,minutes_open");
      if(chH != INVALID_HANDLE)
        {
         FileWriteString(chH, StringFormat("%s,%s,%s,%d,%.2f,%.2f,%.2f,%s,%d,%d\n", TimeToString(chStart[side], TIME_DATE | TIME_SECONDS),
                         TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), side == 0 ? "buy" : "sell", chMaxN[side], chMaxVol[side],
                         chWorst[side], pl, how == "" ? "unknown" : how, chFails[side], (int)((TimeCurrent() - chStart[side]) / 60)));
         FileFlush(chH);
        }
     }
   chStart[side] = 0;
  }
void OnDeinit(const int reason)
  {
   if(evH != INVALID_HANDLE) FileClose(evH);
   if(chH != INVALID_HANDLE) FileClose(chH);
  }

void CloseSide(int side, string why = "close")
  {
   ulong tk[]; int n = 0;   // collect first: closing while walking the position list skips entries
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1;
      if(s == side) { ArrayResize(tk, n + 1); tk[n++] = t; }
     }
   if(n == 0) return;
   if(chWhy[side] == "") chWhy[side] = why;
   for(int i = 0; i < n; i++) CloseChecked(tk[i], why, side);
   int left = SideCount(side);
   static datetime csLog[2] = {0, 0};   // v19e (Grok P1): a failing close repeats every tick; log it at most once a minute, a full close always
   if(left == 0 || TimeCurrent() - csLog[side] >= 60) { csLog[side] = TimeCurrent(); Ev("CLOSE_SIDE", side, StringFormat("%s orders %d left %d", why, n, left)); }
   if(left > 0 && KeepTrailOnFail) { pendRestart = true; return; }   // v19: keep the trailing state while anything of the side is still open; the next tick tries again
   trailOn[side] = false; hiWater[side] = 0; DropTrail(side); ChainEndIfFlat(side);
   V4Reset(side); V5Reset(side);   // Codex PR 39, P1
  }

void SetSideSL(int side, double slPx)   // move every position of the side to one stop; only ever tighten
  {
   slPx = NormalizeDouble(slPx, _Digits);
   double minD = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double px = side == 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(side == 0 ? slPx > px - minD : slPx < px + minD) { CloseSide(side, "trail_through"); return; }   // already through the stop
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1;
      if(s != side) continue;
      double cur = PositionGetDouble(POSITION_SL);
      bool better = cur == 0 || (side == 0 ? slPx > cur + _Point / 2 : slPx < cur - _Point / 2);
      if(better) ModifyChecked(t, slPx, PositionGetDouble(POSITION_TP), side);
     }
  }

void ClearTrail(int side)   // trailing off and the stops removed from the rest of the side
  {
   trailOn[side] = false; hiWater[side] = 0; DropTrail(side);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1;
      if(s == side && PositionGetDouble(POSITION_SL) != 0) ModifyChecked(t, 0, PositionGetDouble(POSITION_TP), side);
     }
  }

bool CrashNow()
  {
   int n = G_CrashBars; MqlRates r[]; ArraySetAsSeries(r, true);
   if(CopyRates(_Symbol, PERIOD_M1, 1, n + 60, r) < n + 60) return false;
   double avg = 0; for(int i = n; i < n + 60; i++) avg += r[i].high - r[i].low; avg /= 60;
   double hi = r[0].high, lo = r[0].low; for(int i = 0; i < n; i++) { hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); }
   double lim = G_CrashMult * avg * MathSqrt(n);
   return (hi - r[0].close > lim) || (r[0].close - lo > lim);   // a fast move either way
  }

// ---- v7h hooks ----
long nwT[]; int nwN = -1, nwK = 0; datetime nwMod = 0, nwChk = 0, nwWarn = 0;
int LoadNews()   // OnInit fails when NewsFile is set but no event loads (Codex PR 41, P1): a news run must never silently become the baseline
  {
   long t[]; int n = 0;
   int h = FileOpen(NewsFile, FILE_READ | FILE_TXT | FILE_COMMON | FILE_ANSI);
   if(h == INVALID_HANDLE) { Print("v7: news file not found: ", NewsFile); if(nwN < 0) nwN = 0; return 0; }
   while(!FileIsEnding(h)) { string s = FileReadString(h); if(StringLen(s) < 5) continue; ArrayResize(t, n + 1); t[n++] = StringToInteger(s); }
   FileClose(h);
   if(n == 0) { Print("v7: news file empty: ", NewsFile); if(nwN < 0) nwN = 0; return 0; }   // a failed reload keeps the loaded events
   ArrayFree(nwT); ArrayCopy(nwT, t); nwN = n; nwK = 0;
   nwMod = (datetime)FileGetInteger(NewsFile, FILE_MODIFY_DATE, true);
   PrintFormat("v7: %d news events loaded, last %s", nwN, TimeToString((datetime)nwT[nwN - 1]));
   return nwN;
  }
void NewsLive(datetime now)   // live/demo only (the tester never runs it): hourly, reload the file when it was replaced on disk, and
  {                           // alert once a day when it covers less than 14 days ahead (Codex PR 42, P1: the calendar ends mid-demo)
   if(MQLInfoInteger(MQL_TESTER) || TimeLocal() - nwChk < 3600) return;
   nwChk = TimeLocal();
   datetime md = (datetime)FileGetInteger(NewsFile, FILE_MODIFY_DATE, true);
   if(md > 0 && md != nwMod) LoadNews();
   if((nwN <= 0 || nwT[nwN - 1] < now + 14 * 86400) && TimeLocal() - nwWarn >= 86400)
     {
      nwWarn = TimeLocal();
      Alert("v7: ", NewsFile, " covers events only until ", nwN > 0 ? TimeToString((datetime)nwT[nwN - 1]) : "-", " - refresh it (docs/BD_REGIME2_PLAN.md)");
     }
  }
uint DayHash(long day)   // RandDayPct: a fixed pseudo-random draw per calendar day and seed
  {
   uint h = (uint)(day * 2654435761) ^ (uint)(RandSeed * 40503);
   h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
   return h;
  }
bool InNewsPause()
  {
   datetime now = TimeCurrent();
   if(NewsPauseFrom > 0 && NewsPauseMin > 0)
     {
      MqlDateTime t; TimeToStruct(now, t);
      int m = t.hour * 60 + t.min, s = (NewsPauseFrom / 100) * 60 + NewsPauseFrom % 100;
      if(t.day_of_week >= 1 && t.day_of_week <= 5 && m >= s && m < s + NewsPauseMin) return true;
     }
   if(NewsFile == "") return false;
   if(nwN < 0) LoadNews();
   NewsLive(now);
   // the file is sorted and time only moves forward: skip the events whose window has ended (nwK restarts at 0 after a reload)
   while(nwK < nwN && nwT[nwK] + NewsAfterMin * 60 <= now) nwK++;
   return nwK < nwN && now >= nwT[nwK] - NewsBeforeMin * 60;
  }

double BaseLot()   // level-1 lot without MaxLot_
  {
   double l = Lot_Init_;
   if(Autolot_) l = MathMax(0.01, NormalizeDouble(AccountInfoDouble(ACCOUNT_BALANCE) / Autolotsize_ * 0.01 * DDMult(), 2));
   return l;
  }
double V4Lot(int side, Bsk &b, double lot)
  {
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(LotAfterOverlap > 0 && ovCnt[side] > 0)
     {
      double cap = LotAfterOverlap == 1 ? ovOldV[side] : LotAfterOverlap == 2 ? ovNewV[side] : LotAfterOverlap == 3 ? ovNewV[side] / Martin_
                 : BaseLot() * MathPow(Martin_, b.n);
      lot = MathMin(lot, MathMax(NormalizeDouble(cap, 2), vmin));
     }
   if(MaxLotMult > 0) lot = MathMin(lot, MathMax(NormalizeDouble(BaseLot() * MaxLotMult, 2), vmin));
   return lot;
  }

bool V4AddOk(int side, Bsk &b, double lot) { return !InNewsPause() && !(TrendBlockAdds && TrendAgainst(side)) && !(DonchMode == 2 && DonchAgainst(side)); }

double Ref5()   // v17: median over the 5 previous server days of the day's median M15 range; once per day, closed bars only
  {
   static datetime day = 0; static double ref = 0;
   datetime d0 = iTime(_Symbol, PERIOD_D1, 0);
   if(d0 == 0 || d0 == day) return ref;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M15, d0 - 12 * 86400, d0 - 1, r);
   if(n <= 0) return ref;
   double dm[5]; int k = 0, end = n - 1;
   while(end >= 0 && k < 5)
     {
      datetime dd = r[end].time - r[end].time % 86400;
      double rg[]; int m = 0, j = end;
      while(j >= 0 && r[j].time - r[j].time % 86400 == dd) { ArrayResize(rg, m + 1); rg[m++] = r[j].high - r[j].low; j--; }
      if(m >= 20) { ArraySort(rg); dm[k++] = (m % 2 == 1) ? rg[m / 2] : (rg[m / 2 - 1] + rg[m / 2]) / 2; }
      end = j;
     }
   if(k < 5) return ref;
   ArraySort(dm); ref = dm[2]; day = d0;
   return ref;
  }
double V4Dist(int lvl) { double d = DistFor(lvl); if(StepVolK > 0) d = MathMax(d, StepVolK * Ref5()); return d; }

void V4OnOverlap(int side, Bsk &b) { ovNewV[side] = b.newestV; ovOldV[side] = b.oldestV; ovCnt[side]++; }

void V4Reset(int side) { ovNewV[side] = 0; ovOldV[side] = 0; ovCnt[side] = 0; }

bool V4EntryOk()
  {
   if(InNewsPause()) return false;
   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   bool wd = t.day_of_week >= 1 && t.day_of_week <= 5;
   if(RandDayPct > 0 && wd && DayHash((long)TimeCurrent() / 86400) % 100 < (uint)RandDayPct) return false;
   if(DayOffMask <= 0) return true;
   return !wd || (DayOffMask & (1 << (t.day_of_week - 1))) == 0;
  }

// ---- v7 hooks ----
double flFloor = 0; datetime flSet = 0; datetime fpUntil = 0;
double eqPeak = 0;
datetime thrT[2][64]; int thrN[2] = {0, 0}; datetime thrCool[2] = {0, 0}; bool thrReg[2] = {false, false};
bool ThrOk(int side, int n)   // v16: may this side add a level now?
  {
   if(ThrottleAdds <= 0) return true;
   if(n <= 1) { thrN[side] = 0; thrCool[side] = 0; thrReg[side] = false; }   // a new basket
   return TimeCurrent() >= thrCool[side];
  }
void ThrOnAdd(int side)   // v16: an add was filled
  {
   if(ThrottleAdds <= 0) return;
   datetime t = TimeCurrent();
   if(thrReg[side]) { thrCool[side] = t + ThrottleCoolMin * 60; return; }
   if(thrN[side] < 64) thrT[side][thrN[side]++] = t;
   int c = 0;
   for(int i = 0; i < thrN[side]; i++) if(thrT[side][i] > t - ThrottleWinMin * 60) c++;
   if(c >= ThrottleAdds) { thrReg[side] = true; thrCool[side] = t + ThrottleCoolMin * 60; }
  }
double DDMult()   // v11: 'half-drop' lot multiplier
  {
   if(DDScalePct <= 0) return 1.0;
   MqlDateTime d; TimeToStruct(TimeCurrent(), d);
   if(d.year * 10000 + d.mon * 100 + d.day < G_FloorFrom) return 1.0;
   double e = AccountInfoDouble(ACCOUNT_EQUITY); eqPeak = MathMax(eqPeak, e);
   return e < eqPeak * (1 - DDScalePct / 100) ? DDScaleMult : 1.0;
  }
double DonchState()   // v11: C1 Donchian ensemble, long-short, on closed H6 bars; computed once per H6 bar
  {
   static datetime bar = 0; static double stC = 0;
   if(DonchMode <= 0) return 0;
   datetime b0 = iTime(_Symbol, PERIOD_H6, 0);
   if(b0 == bar) return stC;
   double c[]; ArraySetAsSeries(c, false);
   int n = CopyClose(_Symbol, PERIOD_H6, 1, 600, c);
   if(n < 300) return stC;
   bar = b0; stC = 0;
   int LB[7] = {10, 20, 30, 60, 90, 150, 250};
   for(int k = 0; k < 7; k++)
     {
      int N = LB[k], H = N / 2; double q = 0;
      for(int i = N - 1; i < n; i++)
        {
         double hi = c[i], lo = c[i], xl = c[i], xh = c[i];
         for(int j = i - N + 1; j <= i; j++) { hi = MathMax(hi, c[j]); lo = MathMin(lo, c[j]); }
         for(int j = i - H + 1; j <= i; j++) { xl = MathMin(xl, c[j]); xh = MathMax(xh, c[j]); }
         if(q == 0) q = c[i] >= hi ? 1 : (c[i] <= lo ? -1 : 0);
         else if(q > 0 && c[i] <= xl) q = 0;
         else if(q < 0 && c[i] >= xh) q = 0;
        }
      stC += q / 7.0;
     }
   return stC;
  }
bool DonchAgainst(int side) { double s = DonchState(); return (side == 0 && s <= -DonchThr) || (side == 1 && s >= DonchThr); }
int TrendDir()   // v10: +1 strong up, -1 strong down, 0 none; closed D1 bars only, computed once per D1 bar
  {
   static datetime bar = 0; static int dirC = 0;
   if(TrendDays <= 0) return 0;
   datetime b0 = iTime(_Symbol, PERIOD_D1, 0);
   if(b0 == bar) return dirC;
   bar = b0; dirC = 0;
   double c1 = iClose(_Symbol, PERIOD_D1, 1), c0 = iClose(_Symbol, PERIOD_D1, 1 + TrendDays), s = 0; int n = 0;
   for(int i = 1; i <= 20; i++) { double h = iHigh(_Symbol, PERIOD_D1, i), l = iLow(_Symbol, PERIOD_D1, i); if(h > 0 && h >= l) { s += h - l; n++; } }
   if(n < 10 || c0 <= 0) return 0;
   double mv = c1 - c0, r = s / n;
   dirC = mv > TrendK * r ? 1 : (mv < -TrendK * r ? -1 : 0);
   return dirC;
  }
bool TrendAgainst(int side) { int t = TrendDir(); return (side == 0 && t < 0) || (side == 1 && t > 0); }
bool FloorHit()   // whole-account floor like the user's guard: when equity falls to it, everything is closed
  {
   MqlDateTime d; TimeToStruct(TimeCurrent(), d);
   if(G_FloorPct <= 0 || d.year * 10000 + d.mon * 100 + d.day < G_FloorFrom) return false;
   if(flSet == 0 || TimeCurrent() - flSet >= G_FloorDays * 86400) { flFloor = AccountInfoDouble(ACCOUNT_BALANCE) * (1 - G_FloorPct / 100); flSet = TimeCurrent(); }
   if(AccountInfoDouble(ACCOUNT_EQUITY) > flFloor) return false;
   flSet = 0;   // after a cut the floor is set again from the new balance
   return true;
  }

double LossPct(Bsk &b) { return b.profit < 0 ? -b.profit / AccountInfoDouble(ACCOUNT_BALANCE) * 100 : 0; }

void CloseOldest(int side, double volTarget)   // close the oldest positions of the side until volTarget lots are closed
  {
   double done = 0;
   while(done < volTarget - 1e-9)
     {
      ulong best = 0; datetime bt = D'2100.01.01'; double bv = 0;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong t = PositionGetTicket(i);
         if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
         int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 0 : 1;
         datetime ot = (datetime)PositionGetInteger(POSITION_TIME);
         if(s == side && ot < bt) { bt = ot; best = t; bv = PositionGetDouble(POSITION_VOLUME); }
        }
      if(best == 0 || !CloseChecked(best, "partial_oldest", side)) break;
      done += bv;
     }
  }

bool V5Guard(int side, Bsk &b)
  {
   if(P_At <= 0 || pDone[side] || LossPct(b) < P_At) return false;
   pDone[side] = true; CloseOldest(side, P_Frac * b.vol); return true;
  }
void V5Reset(int side) { pDone[side] = false; }
bool V5AddOk(int side, Bsk &b) { return true; }

void OnTick()
  {
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   datetime now = TimeCurrent();
   if(WatLog && hWat != INVALID_HANDLE)
     {   // v15: colour check log: bar time, colour, the two buffers and the bar close
      static datetime lastW = 0; datetime wt = iTime(_Symbol, WatPeriod(), 1);
      if(wt != lastW) { lastW = wt; double g[1], r[1]; CopyBuffer(hWat, 0, 1, 1, g); CopyBuffer(hWat, 1, 1, 1, r);
         PrintFormat("WAT %s %d %.5g %.5g %.2f", TimeToString(wt), WatDir(), g[0], r[0], iClose(_Symbol, WatPeriod(), 1)); }
     }
   if(G_Crash)
     {
      static datetime lastM1 = 0; datetime m1 = iTime(_Symbol, PERIOD_M1, 0);
      if(m1 != lastM1) { lastM1 = m1; if(CrashNow()) crashUntil = now + G_CrashPauseMin * 60; }
     }
   bool crash = G_Crash && now < crashUntil;
   SimRestart();   // v19 tester only
   if(NewsCloseAll && NewsFile != "" && InNewsPause()) { CloseSide(0, "news"); CloseSide(1, "news"); return; }   // v18

   for(int side = 0; side < 2; side++)
     {
      Bsk b; Scan(side, b);
      ChainTrack(side, b);   // v19
      if(b.n == 0) { trailOn[side] = false; hiWater[side] = 0; DropTrail(side); V4Reset(side); V5Reset(side); continue; }
      double avg = b.pv / b.vol, px = side == 0 ? bid : ask, sg = side == 0 ? 1 : -1;
      if(TrailIncludesSwap) avg -= sg * b.swap / (b.vol * SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE) / SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE));   // money -> price through the tick value, also when the profit currency is not the deposit currency (Codex PR 41, P1); = contract size on gold   // negative swap moves breakeven away
      // keep the trailing stop an absolute price when an Overlap pair close shifts the average (Codex PR 40, P2)
      if(trailOn[side] && trailAvg[side] > 0 && MathAbs(avg - trailAvg[side]) > _Point / 2) hiWater[side] += sg * (trailAvg[side] - avg);
      trailAvg[side] = avg;
      double move = sg * (px - avg);
      // basket stop (guard)
      if(G_BasketStopPct > 0 && b.profit < -G_BasketStopPct / 100 * AccountInfoDouble(ACCOUNT_EQUITY)) { CloseSide(side, "basket_stop"); continue; }
      if(FloorHit()) { CloseSide(0, "floor"); CloseSide(1, "floor"); if(FloorPauseDays > 0) fpUntil = TimeCurrent() + FloorPauseDays * 86400; continue; }
      if(V5Guard(side, b)) continue;
      // v15: breakeven close of a deep basket
      if(BeFromLevel > 0 && b.n >= BeFromLevel && move >= BeMinPts * _Point) { CloseSide(side, "breakeven"); continue; }
      // v15: WAT cut
      if(WatCutLevel > 0 && b.n >= WatCutLevel) { int w = WatDir(); if(w >= 0 && w != side) { CloseSide(side, "wat_cut"); continue; } }
      // hard TP
      if(TP_Mode > 0 && TP_ > 0 && move >= TP_ * _Point) { CloseSide(side, "hard_tp"); continue; }
      // basket trailing on the average price
      if(Trail_Mode > 0)
        {
         if(move >= iTS * _Point) { if(!trailOn[side]) Ev("TRAIL_ON", side, StringFormat("avg %.2f orders %d", avg, b.n)); trailOn[side] = true; hiWater[side] = MathMax(hiWater[side], move); }
         SaveTrail(side, trailOn[side] ? avg + sg * (hiWater[side] - iTD * _Point) : 0);   // v19d: absolute stop
         if(trailOn[side] && TrailBySL) SetSideSL(side, avg + sg * (hiWater[side] - iTD * _Point));
         else if(trailOn[side] && move <= hiWater[side] - iTD * _Point) { CloseSide(side, "trail"); continue; }
        }
      // overlap: newest + oldest together when their gross sum covers OverlapPercent% of the oldest loss
      // (25.10, val_sep26_bdreal: all 26 BD pair closes fire with 7 orders on the side and just above 3%, e.g. 60.36 vs 59.1)
      int ovN = OverlapAtCount ? OverlapOrderNumber : OverlapOrderNumber + 1;
      if(Overlap && b.n >= ovN && b.oldestP < 0 && b.newestP > 0 && b.newest != b.oldest)
        {
         if(b.newestP + b.oldestP >= -b.oldestP * OverlapPercent / 100)
           {   // close the oldest only after the newest (the profit that covers it) is really closed (QA PR 40)
            if(CloseChecked(b.newest, "overlap_newest", side)) CloseChecked(b.oldest, "overlap_oldest", side);
            Ev("OVERLAP", side, StringFormat("orders %d", b.n));
            pendRestart = true; ChainEndIfFlat(side);   // v19d
            if(OverlapResetsTrail) ClearTrail(side);
            V4OnOverlap(side, b);
            continue;
           }
        }
      // next level
      int maxo = side == 0 ? MaxOrdersBuy : MaxOrdersSell;
      int lvl = b.n + 1;
      if(LevelStopK > 0 && b.n >= LevelStopK)
        {   // v12: the price where level k+1 would open = stop the basket (no spread or one-add-per-bar condition on a stop)
         double dk = V4Dist(lvl);
         if(side == 0 ? (ask <= b.last - dk) : (bid >= b.last + dk)) { CloseSide(side, "level_stop"); continue; }
        }
      if(b.n < maxo && !(crash && lvl > G_MaxLevelInCrash))
        {
         double d = V4Dist(lvl);
         bool hit = side == 0 ? (ask <= b.last - d) : (bid >= b.last + d);
         long spr = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
         datetime barNow = iTime(_Symbol, PERIOD_M15, 0);
         if(hit && spr <= MaxSpred && !(OneAddPerBar && lastAddBar[side] == barNow))
           {
            // lot: the newest open order x Martin_ (measured 7.10.2026: after an Overlap pair close BD adds
            // 3.08 after a remaining 2.05, i.e. the progression continues from the newest order, it does not
            // restart from the remaining count; QA PR 40). LotFromNewest=false restores the old count rule.
            double lot = LotFromOldest ? OldestLot(b.oldestV, b.n) : LotFromNewest ? NextLot(b.newestV) : LotFor(lvl);
            if(!ThrOk(side, b.n)) continue;   // v16
            if(!V5AddOk(side, b)) continue;
            if(Martin2_ > 0 && lvl > Martin2From)
               lot = MathMin(MathMax(NormalizeDouble(BaseLot() * MathPow(Martin_, Martin2From - 1) * MathPow(Martin2_, lvl - Martin2From), 2), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN)), MaxLot_);
            lot = V4Lot(side, b, lot);
            if(!V4AddOk(side, b, lot)) continue;
            bool ok = side == 0 ? trade.Buy(lot, _Symbol, 0, 0, 0, sOrdComm) : trade.Sell(lot, _Symbol, 0, 0, 0, sOrdComm);
            if(ok && trade.ResultRetcode() == TRADE_RETCODE_DONE && trade.ResultDeal() > 0) { lastAddBar[side] = barNow; ThrOnAdd(side); Ev("ADD", side, StringFormat("level %d lot %.2f", lvl, lot)); }
           }
        }
     }

   // new baskets on a new M15 bar
   datetime bt = iTime(_Symbol, PERIOD_M15, 0);
   static int tickInBar = 0; static bool pending = false;
   if(bt != lastBar) { lastBar = bt; tickInBar = 0; pending = true; }
   else tickInBar++;
   if(EntryRetrySpread) { if(!pending) return; }                   // until the bar's entry decision is made
   else if(tickInBar != EntryTickDelay) return;   // act once per bar, on tick number EntryTickDelay (0 = the first tick)
   if(!NewCycle_ || crash) return;
   if(!V4EntryOk()) return;
   MqlDateTime dt; TimeToStruct(now, dt);
   if(dt.hour < Start_Hour || dt.hour >= End_Hour) return;
   if(LogSpread) PrintFormat("SPR %s %d %.2f", TimeToString(bt), (int)SymbolInfoInteger(_Symbol, SYMBOL_SPREAD), SymbolInfoDouble(_Symbol, SYMBOL_BID));
   if(SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) > MaxSpred) return;   // with EntryRetrySpread: try again next tick
   pending = false;
   double c = iClose(_Symbol, PERIOD_M15, 1), e = B(hEma, 1);
   if(e <= 0) return;
   int dir = c > e ? 0 : (c < e ? 1 : -1);
   if(Use_Stoh)
     {   // v13: buy only at a low stochastic, sell only at a high one (developer, 19.10.2026: "buy at low say 20 and sell at high say 80")
      double st[1]; if(CopyBuffer(hSto, 0, StochBar, 1, st) != 1) return;
      int sd = st[0] < Down_Level ? 0 : (st[0] > Up_Level ? 1 : -1);
      if(StochRule == 2) dir = sd; else if(sd != dir) dir = -1;
     }
   if(dir < 0) return;
   if(WatEntry && WatDir() != dir) return;   // v15: Ramil "buy while WAT is green", sell while red
   if(G_Context)
     {
      double d1 = iClose(_Symbol, PERIOD_D1, 1), ed = B(hEmaD, 1);
      if(dir == 0 && d1 < ed) return;
      if(dir == 1 && d1 > ed) return;
     }
   if(fpUntil > TimeCurrent()) return;   // v10: pause after a floor cut
   if(DonchMode > 0 && DonchAgainst(dir)) return;   // v11: C1 trend state
   if(TrendDays > 0 && (TrendMode == 2 ? TrendDir() != 0 : TrendAgainst(dir))) return;   // v10: trend block
   Bsk b; Scan(dir, b);
   if(b.n > 0) return;
   if(!Flag_Use_hedge) { Bsk o; Scan(1 - dir, o); if(o.n > 0) return; }
   // the opening order also uses the bar's one add (measured 25.10: 82% of BD level-2 adds fall on the NEXT bar open)
   bool opened = false;
   if(dir == 0 && Flag_Trade_Buy_) opened = trade.Buy(LotFor(1), _Symbol, 0, 0, 0, sOrdComm);
   if(dir == 1 && Flag_Trade_Sell_) opened = trade.Sell(LotFor(1), _Symbol, 0, 0, 0, sOrdComm);
   if(opened && OpenUsesBarAdd && trade.ResultRetcode() == TRADE_RETCODE_DONE) lastAddBar[dir] = bt;
   if(opened && trade.ResultRetcode() == TRADE_RETCODE_DONE) Ev("OPEN", dir, StringFormat("lot %.2f", LotFor(1)));
  }
