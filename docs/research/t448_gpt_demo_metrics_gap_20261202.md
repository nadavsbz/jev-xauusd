# t448 (GPT): פערי מדידה למדדי t447 ומבנה מתאם עסקאות↔טסטר

**מקור:** ‏PR #44, תגובת GPT מ-2.12.2026, ‏08:01 שעון ישראל. התוכן הועתק כלשונו.

## t448 — האם הפלט הקיים מספיק?

| מדד t447 | מצב | מה חסר |
|---|---|---|
| slippage חציוני מול הטסטר | **חלקית** | יש זמן, סימול, כיוון ומחיר ביצוע; חסרים פלט הוראות הטסטר ו־`intent_id`. נדרש זיווג אופליין. [research/stable/demo_export.pyL12-L17](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/demo_export.py#L12-L17) |
| עלות לפי רכיבים | **חלקית** | יש `commission`, ‏`swap`, ‏`fee` בדמו; ב־ProCent חסר `fee`. חסרים bid/ask או מחיר בקשה, contract specification מלא ונתוני עלות מקבילים מהטסטר—לכן spread ועלות כוללת ב־bp אינם ניתנים לחישוב מלא. [research/stable/demo_export.pyL15-L17](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/demo_export.py#L15-L17) [research/stable/procent_read.pyL34-L40](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/procent_read.py#L34-L40) |
| שיעור החמצות | **לא** | חסרה רשימת הוראות צפויות מהטסטר, כולל הוראות שלא בוצעו; deals לבדם מציגים רק ביצועים שהתרחשו. |
| עסקאות עודפות / כיוון שגוי | **חלקית** | צד העסקה קיים, אך חסרים הכיוון והנפח הצפויים לכל הוראת טסטר והזיווג ביניהם. |
| I2 שנשאר ללילה | **חלקית** | אפשר לשחזר מהיסטוריה מלאה לפי `magic`, כניסות ויציאות; חסרים snapshots שמורים של positions, מיפוי Magic→מנוע ושעת היציאה הקפואה. הפוזיציות בדמו רק מודפסות. [research/stable/demo_export.pyL18-L27](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/demo_export.py#L18-L27) |
| margin level מתחת ל־300% | **לא** | `account_info()` נקרא, אך `margin_level`, ‏margin ו־free margin אינם נשמרים. [research/stable/demo_export.pyL9-L11](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/demo_export.py#L9-L11) [research/stable/procent_read.pyL41-L43](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/procent_read.py#L41-L43) |
| DD | **חלקית** | לדמו נשמר רק P&L מדוגם של C1; אין equity מתוזמן של החשבון או I2 ואין שיא תוך־יומי. balance/equity רק מודפסים. [research/stable/demo_export.pyL20-L25](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/demo_export.py#L20-L25) [research/stable/procent_read.pyL41-L43](https://github.com/nadavsbz/jev-xauusd/blob/a9df7d2b9032d0cd51c289974d2c0241f2cc216d/research/stable/procent_read.py#L41-L43) |

## מתאם מינימלי deals↔טסטר

- **קלט:** `tester_intents.csv` עם `engine, local_id, expected_time, symbol, side, volume, tester_price`; ‏CSV deals של הדמו.
- **נרמול:** UTC/ET אחיד, מיפוי סימולי RF, ‏deal types ל־buy/sell, ואיחוד partial fills לפי `order`/`position_id`.
- **כלל התאמה קפוא:** אותו מנוע, סימול וכיוון; חלון `±5 דקות` ל־C1 ו־`±60 שניות` ל־I2; לבחור את פער הזמן הקטן ביותר, ללא שימוש כפול ב־deal.
- התאמה שוות־זמן עמומה מסומנת `ambiguous`, לא נבחרת לפי המחיר ולא נספרת כ־matched.
- **פלט:** `matched`, ‏`missed` או `extra`, נפח צפוי/מבוצע, איחור, ו־`slippage_bp = 10000 × side_sign × (demo_price/tester_price − 1)`.

```text
load intents, deals; normalize timestamps/symbols/sides
aggregate partial fills to volume-weighted execution legs
for intent in chronological order:
    candidates = unused deals with same engine, symbol, side and frozen time window
    if none: emit missed
    elif nearest candidate is ambiguous: emit ambiguous
    else: consume volumes; emit matched and signed slippage_bp
for every unused demo leg: emit extra
report coverage, P50/P95 slippage, miss/extra/wrong-side rates
```

## מה לשמור מדי לילה במשך 12 חודשים

1. פלט הטסטר של **כל intent צפוי**, כולל הוראות שלא התמלאו, עם מזהה מקומי יציב, מנוע, זמן, סימול, צד, נפח ומחיר ייחוס.
2. deals מלאים בדמו, positions עם identifiers, ו־account snapshot הכולל balance, equity, margin, free margin ו־margin level.
3. bid/ask או requested price בכל מועד intent, מפרט סימול ומטבע חשבון; אחרת spread ועלות ב־bp נשארים `UNKNOWN`.
4. build/config hash, מיפוי Magic→מנוע, שעות/DST, זמני export, חיבור/restart ושגיאות הוראה.
5. קבצים append-only עם SHA-256; כשל API חייב להישמר ככשל ולא כ״אפס פוזיציות״.
6. כדי להגיע ל־≥100 התאמות **לכל מנוע**, יש לשמור כל ריבאלנס H6 של C1 וכל כניסה/יציאה של I2, ולנטר מדי חודש `matched_count`; קצב I2 ההיסטורי צפוי להספיק לכ־150–160 עסקאות בשנה.

**מסקנה:** הכלים הקיימים מספיקים ליצוא צד הביצוע ולבדיקה חלקית בלבד; ללא יצוא intents מהטסטר, snapshots חשבון/פוזיציות וציטוטי ייחוס אי־אפשר למדוד את מכלול t447 באופן תקף. אין בכך אישור שער, הפעלת מסחר או פיתוח בוט.

**בדיקה**
- ✅ `cat AGENTS.md && nl -ba research/stable/demo_export.py && nl -ba research/stable/procent_read.py`
- ✅ `rg -n "slippage|miss rate|margin|300%|I2|100 intents|overnight|DD|עלות|החמצ" docs/research/t447_gpt_demo_decision_rules_20261201.md`

