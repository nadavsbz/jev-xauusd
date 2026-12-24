# t449 (GPT): Gate 0 על DE40/EURUSD/USDJPY/XAUUSD ב-RF ECN. אפס מועמדים

**מקור:** ‏PR #44, תגובת GPT מ-3.12.2026, ‏19:52 שעון ישראל. התוכן הועתק כלשונו.

**הספרדים:** ‏snapshot אחד מהדמו ב-3.12, ‏17:47 UTC, בקריאה בלבד.

# t449 — Gate 0 למכשירים החדשים ב־RF ECN

## מסקנה

**לא נשאר מועמד חוקי: `0`.**

הסיבה אינה מחסור בנתונים או עלות: לפי ה־snapshot שסופק, כל ארבעת המכשירים עוברים נומינלית את תקרת 3bp במסחר תוך־יומי. הבעיה היא שכל משפחה היא אחת מאלה:

1. **כפילות ישירה שכבר נכשלה**;
2. וריאנט צר של משפחה שנכשלה, לאחר שהתוצאה כבר נצפתה;
3. פחות מ־50 החלטות בשנה;
4. או רעיון שעדיין אינו כלל כיווני קפוא, ולכן בחירת הכיוון/החלון עכשיו תהיה ניסוי נוסף לאחר אלפי ניסויים קודמים. הלדג׳ר מעריך כבר כ־4,600 ניסויים ומזהיר שסבבים 1–50 כלולים בבסיס אף שאינם מפורטים בו שורה־שורה. [docs/prereg/LEDGER.mdL6-L10](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/LEDGER.md#L6-L10)

## מסך עלות מקדים

בהנחת עמלת ECN של 0.3bp לכל צד, לפני החלקה:

| מכשיר | ספרד | עמלה לסיבוב | סה״כ נומינלי | Gate 0 |
|---|---:|---:|---:|---|
| DE40 | 0.08bp | 0.60bp | **0.68bp** | עובר |
| EURUSD | 0.09bp | 0.60bp | **0.69bp** | עובר |
| USDJPY | 0.12bp | 0.60bp | **0.72bp** | עובר |
| XAUUSD | 0.16bp | 0.60bp | **0.76bp** | עובר |
| XAGUSD | 0.22bp | 0.60bp | **0.82bp** | עובר, אך לא הוגדרה לו משפחה ב־t449 |

זהו **מסך זמני בלבד**: העמלה המדויקת והחלקה הן `UNKNOWN`. לכללים תוך־יומיים אין swap; לעומת זאת, אין הצדקה להחזיק לילה רק מפני שהעלות הראשונית נמוכה.

---

# הכרעת המשפחות

| מכשיר ומשפחה | כפילות מדויקת | תדירות טבעית | קשר ל־C1/I2 | נתוני 2018–2020 | הכרעה |
|---|---|---:|---|---|---|
| **XAUUSD — LBMA Gold Price, ‏10:30/15:00 London** | סבב 26 בדק שורט 14:30–15:00 סביב ה־PM benchmark ונכשל: Sharpe ‎−1.17, ‏0/5 שנים, ‎−1.5bp נטו. [docs/SCAN_PLAN.mdL972-L976](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L972-L976) [docs/SCAN_PLAN.mdL986-L995](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L986-L995) | כ־250 לכל benchmark | צפוי מתאם נמוך ל־C1/I2, אך לא נמדד לכל וריאנט | כן, מחיר M1/tick | **FAIL — כפילות שנכשלה** |
| **XAUUSD — פתיחת COMEX** | סבב 4 בדק ORB ניו־יורק; ‏t315 בדק breakout תוך־יומי; ‏t323 בדק במפורש את חצי השעה הראשונה מ־08:30 ניו־יורק מול סוף הסשן. [docs/SCAN_PLAN.mdL129-L154](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L129-L154) [docs/prereg/research_t315.mdL12-L25](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/research_t315.md#L12-L25) [docs/prereg/research_t323.mdL7-L18](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/research_t323.md#L7-L18) | כ־250 | מומנטום פתיחה קרוב כלכלית ל־I2; היפוך הוא בחירת כיוון חלופי אחרי כישלון | כן | **FAIL — המשפחה כבר נוצלה** |
| **XAUUSD — היפוך אחרי שעה קיצונית** | סבב 23 בדק טריגר של 60 דקות מעל 3σ בכיוון התנועה; סבב 67 בדק היפוך בזהב אחרי טווח אסיה רחב ונכשל גם ברוטו; ‏OwnGold C בדק impulse–pullback–continuation. [docs/SCAN_PLAN.mdL908-L937](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L908-L937) [docs/SCAN_PLAN.mdL1794-L1798](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L1794-L1798) [docs/prereg/r51_owngold_c.mdL1-L4](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/r51_owngold_c.md#L1-L4) | ב־3σ: בדרך כלל הרבה פחות מ־50 לשנה; הורדת הסף כדי להגיע ל־50 היא כוונון חדש | reversal צפוי נמוך מול C1; מול I2 `UNKNOWN` | כן | **FAIL — כפילות חלקית וגם תדירות** |
| **DE40 — fade לגאפ פתיחת Xetra** | סבב 25 הוא בדיוק כלל זה: פתיחת 09:00 CET מול 17:30, כנ��סה נגד גאפ ≥0.3%, יציאה במילוי או 12:00; התוצאה ‎−0.42 Sharpe, ‏1/5 שנים. [docs/SCAN_PLAN.mdL961-L970](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L961-L970) [docs/SCAN_PLAN.mdL986-L995](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L986-L995) | עד כ־250 ימים; רק חלקם עוברים סף | חשיפת equity reversal; מתאם ל־I2 אפשרי אך לא פורסם עבור r25 | כן ב־RF M5; Dukascopy דורש אימות כיסוי | **FAIL — כפילות ישירה שנכשלה** |
| **DE40 — עונתיות של שעה ביום** | r68 כלל 11 בדק walk-forward לכל שעה בסשן. כל 11 כללי DAX היו ≤0; העונתיות השעתית קיבלה t בין ‎−6 ל־‎−11 משום שהעלויות אכלו אותה. [docs/prereg/r68_index_intraday_scan.mdL14-L32](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/r68_index_intraday_scan.md#L14-L32) [docs/SCAN_PLAN.mdL1802-L1807](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L1802-L1807) | מספר שעות ביום, הרבה מעל 50 | המשכיות מהבוקר הייתה קרובה ל־I2, עם מתאם 0.41; יתר השעות נכשלו | RF M5 מלא מ־2018 | **FAIL — כפילות שנכשלה וקשר ל־I2** |
| **EURUSD/USDJPY — היפוך אחרי WM/R ‏16:00** | סבב 27 בדק EURUSD מדי יום, 15:30–16:00 כאות ו־16:00–17:00 נגדו; Sharpe ‎−1.01, ‏1/5 שנים, t=‎−2.2. [docs/SCAN_PLAN.mdL978-L984](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L978-L984) [docs/SCAN_PLAN.mdL986-L995](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L986-L995) | כ־250 לצמד | צפוי נמוך מול C1/I2, אך אין צורך למדוד מחדש כלל שכבר נכשל | כן | **FAIL — כפילות ישירה** |
| **EURUSD — WM/R בתחילת/סוף חודש** | סבב 19 בדק זרימת גידור סוף־חודש אל fix של לונדון: 52 אירועים, ‎−8.6bp לאירוע, Sharpe ‎−0.85. [docs/SCAN_PLAN.mdL621-L640](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L621-L640) [docs/SCAN_PLAN.mdL649-L653](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L649-L653) | סוף חודש: 12; התחלה+סוף: כ־24 — רחוק מ־50 | מתאם צפוי נמוך, אך סטטיסטיקה חלשה מאוד | כן | **FAIL — כפילות וגם תדירות** |
| **EURUSD — fixing רחב יותר** | t312 בדק שני חלונות fixing יומיים ב־EURUSD/GBPUSD. DEV נכשל, וב־2020–2026 התקבל Sharpe ‎−1.21 ו־‎−6.3% לשנה. [docs/prereg/research_t312.mdL7-L16](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/research_t312.md#L7-L16) [docs/prereg/research_t312.mdL37-L47](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/research_t312.md#L37-L47) | כ־250 | נמוך משוער; לא מציל תוצאה שלילית | כן; הורדת Dukascopy נתקעה אז, אך RF M15 היה זמין | **FAIL — המשפחה הרחבה כבר נכשלה** |
| **USDJPY — Gotobi/Tokyo fix** | סבב 9 בדק במפורש ימי 5/10/15/20/25 וסוף חודש, עד 09:55 טוקיו. DEV עבר בקושי, אך 2023–2026 היה Sharpe ‎−1.45, ‏0/4 שנים. [docs/SCAN_PLAN.mdL322-L342](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L322-L342) [docs/SCAN_PLAN.mdL344-L350](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L344-L350) | כ־60–72 בשנה לפני חגים וחפיפות | נמדד כ־0 מול C1 ו־I2 | כן | **FAIL — כפילות ישירה שנכשלה ב־holdout** |
| **USDJPY — פתיחת Tokyo כללית** | אין כלל כיווני עצמאי: “לקנות/למכור בפתיחה” ללא אות הוא עונתיות שעה־ביום; Gotobi הוא הגרסה המבנית שכבר נבדקה. t405 גם בדק I2 על FX, אך זה אינו מצדיק עוד העברת I2. הלדג׳ר מתעד את t405 כ־0/8. [docs/prereg/LEDGER.mdL123-L131](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/LEDGER.md#L123-L131) | כ־250 | אם הכיוון נקבע מתנועת הסשן, זה וריאנט I2; אם הוא קבוע, זו עונתיות | כן | **FAIL — אין השערה חדשה וקפואה** |

---

# הערות לפי מכשיר

## XAUUSD

### אילו משפחות כבר נוצלו

העבודה על זהב רחבה בהרבה מ־BD ו־OwnGold בלבד:

- ORB לונדון וניו־יורק: שני הכללים נכשלו. [docs/SCAN_PLAN.mdL120-L155](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L120-L155)
- העברת C1 ו־I2 לזהב וסשן אסיה: היתרון שנראה בסשן אסיה התברר כרגיש לשעת הכניסה ול־bid artifact. [docs/SCAN_PLAN.mdL286-L320](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L286-L320)
- PM benchmark של LBMA: נכשל ישירות. [docs/SCAN_PLAN.mdL972-L995](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L972-L995)
- Gold Reaper ותזמון סביב ימי מגמה: נסגר לאחר שהיתרון התרכז בכמה ימים קיצוניים. [docs/SCAN_PLAN.mdL900-L906](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L900-L906)
- OwnGold A/B/C: opening-range breakout, ‏NR/inside-bar ו־impulse–pullback; משפחה C רשומה בלדג׳ר. [docs/prereg/LEDGER.mdL26-L26](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/LEDGER.md#L26-L26)
- פריצת שבוע קודם ומגמת סחורות: רשומות כ־r56/r58. [docs/prereg/LEDGER.mdL29-L33](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/LEDGER.md#L29-L33)
- היפוך אחרי סשן אסיה רחב: 180 עסקאות, ברוטו ‎−1.5bp, ‏0/8 שנים. [docs/SCAN_PLAN.mdL1794-L1798](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/SCAN_PLAN.md#L1794-L1798)
- TIPS+DXY, מאזן מגמה ל־BD, אנסמבל מאזן תוך־יומי ומשטר ספרד: כולם כבר רשומים בלדג׳ר. [docs/prereg/LEDGER.mdL45-L50](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/LEDGER.md#L45-L50) [docs/prereg/LEDGER.mdL63-L64](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/LEDGER.md#L63-L64)
- t405 בדק C1 גם על XAU ונכשל כחלק מ־0/8. [docs/prereg/LEDGER.mdL123-L127](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/LEDGER.md#L123-L127)

ה־LBMA אכן מפעילה benchmarks ב־10:30 וב־15:00 שעון לונדון, כך שהשעות נכונות. [LBMA — Precious Metal Prices](https://www.lbma.org.uk/prices-and-data/lbma-precious-metal-prices) הבעיה אינה הגדרת האירוע אלא שה־PM rule כבר נכשל, ואימוץ AM בלבד יהיה בחירת תת־חלון לאחר כישלון המשפחה.

ל־COMEX אין כיום “פתיחה” יומית יחידה במובן של שוק שהיה סגור כל הלילה: חוזי הזהב ב־Globex נסחרים כמעט ברצף עם הפסקה יומית. [CME — Gold Futures fact card](https://www.cmegroup.com/content/dam/cmegroup/market-regulation/files/gold-futures-and-options-fact-card.pdf) לכן 08:20/08:30 ET הוא בעיקר עוגן נזילות אמריקאי; הוא כבר נוצל ב־t323 ובכללי ניו־יורק, לא אירוע פתיחה חדש.

### היפוך אחרי שעה קיצונית

כדי לשמור על משמעות המילה “קיצונית”, סף של 3σ נותן באופן תאורטי כ־0.27% מהשעות; גם עם כ־23 שעות ביום מדובר בסדר גודל של 15 אירועים דו־צדדיים בשנה לפני חסימת חפיפות. אפילו 2σ נותן בערך 50–60 שעות גולמיות, אך לאחר חפיפות, שעות לא־נזילות וסינון עלויות ייתכן שיירד מתחת ל־50.

הורדת הסף ל־1.5σ או בדיקת 2σ/2.5σ/3σ כדי “להגיע” לתדירות תהיה סריקת פרמטרים חדשה. אחרי שכבר נצפו תוצאות של impulse, breakout והיפוך סשן, אין הצדקה להקפיא בדיעבד את הסף שנראה הכי טוב.

## DE40

פער Xetra הוא כפילות מלאה ל־r25, לא רק דמיון. גם r96 אינו מציל אותו: r96 בדק פער אזורי DE40–US500 בפתיחת ניו־יורק וקיבל ברוטו ‎−15bp, נטו ‎−18bp ו־t=‎−1.77; המסמך סוגר במפורש את משפחת הפער האזורי. [docs/prereg/r96_de40_us500_nyopen.mdL41-L53](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/r96_de40_us500_nyopen.md#L41-L53)

שעות הליבה 09:00–17:30 CET נכונות היסטורית לבדיקת 2018–2020. [Deutsche Börse — trading calendar and hours](https://www.cashmarket.deutsche-boerse.com/cash-en/trading/trading-calendar-and-trading-hours) עם זאת, מאז דצמבר 2025 קיימים גם מקטעי Xetra מורחבים, ולכן אין להשליך אוטומטית את מבנה 2018–2020 קדימה בלי להגדיר “פתיחת הליבה” ולא “הציטוט הראשון ב־CFD”.

## EURUSD ו־USDJPY

ה־WM/R closing spot benchmark אכן נקבע ב־16:00 לונדון בימי שני–שישי. [LSEG — WMR FX Benchmarks](https://www.lseg.com/en/ftse-russell/benchmarks/wmr-fx-benchmarks) אבל:

- ההיפוך היומי המדויק כבר נכשל ב־r27;
- גרסת fixing רחבה יותר נכשלה ב־t312;
- גרסת סוף־חודש נכשלה ב־r19 וגם אינה עומדת בתדירות;
- Gotobi נבדק בדיוק ונכשל בבדיקה קדימה.

העברת Gotobi מ־USDJPY בלבד לסל EURUSD/USDJPY אינה מנגנון כלכלי עקבי: זרימת היבואנים היפנים ממוקדת ב־USDJPY. הוספת EURUSD לאחר התוצאה תהיה הרחבת יקום בדיעבד.

---

# נתונים חינמיים ל־2018–2020

Dukascopy מפרסמת שמקור ה־Historical Data Feed שלה חינמי לכל מכשירי SWFX וניתן להורדה כ־ticks או candles ובפורמטים CSV/TXT/BIN. [Dukascopy — Historical Data Feed](https://www.dukascopy.com/swiss/english/about/ournews/-dbl182596)

| מכשיר | Dukascopy tick/1m | הערה |
|---|---|---|
| **EURUSD** | **כן** | מתאים למחיר bid/ask ולבנייה עצמאית של M1. `volume` הוא פעילות feed/tick volume, לא נפח בורסה מרכזי. |
| **USDJPY** | **כן** | כנ״ל; מספיק ל־Gotobi/Tokyo timing, אך לוח חגים יפני צריך מקור נפרד. |
| **XAUUSD** | **כן** | מתאים לחלונות LBMA/ארה״ב; benchmark auction volume עצמו אינו כלול. |
| **DE40** | **כנראה כן, אך כיסוי 2018–2020 דורש sample check** | Dukascopy מציעה את Germany 40 בשם `DEU.IDX/EUR`. [Dukascopy — range of markets](https://www.dukascopy.com/swiss/english/cfd/range-of-markets/) עם זאת, דף השוק אינו מתחייב לתאריך ההתחלה של ההיסטוריה. במאגר כבר קיימים RF M5 מ־12/2017, והם עדיפים ל־Gate של RF משום שהם מונעים basis בין שני CFDs. [docs/prereg/r68_index_intraday_scan.mdL9-L12](https://github.com/nadavsbz/jev-xauusd/blob/a20cffee3aeb25fbd3014bd8623a37b080ce2041/docs/prereg/r68_index_intraday_scan.md#L9-L12) |

הסתייגות חשובה: ל־fixing, gap ועונתיות מחיר אין צורך בנפח אמיתי. אם הכלל משתמש ב־“volume”, נתוני Dukascopy אינם נפח מרכזי של שוק ה־FX/זהב אלא פעילות בסביבת הספק; אין להציגם כנפח הבורסה.

---

# פסק דין Gate 0

```text
מועמדים חוקיים: 0
```

לא נכתב כלל חדש ולא הוגדר שער פסילה, משום שכל מועמד פוטנציאלי נכשל עוד לפני שלב זה:

- **LBMA PM, ‏DE40 Xetra gap, ‏WM/R reversal ו־Gotobi:** כפילויות ישירות שנכשלו.
- **DE40 hour-of-day:** כפילות ישירה ל־r68, כולל כישלון חריף לאחר עלויות.
- **COMEX open:** כמה וריאנטים כבר נבדקו; כיוון חדש יהיה היפוך לאחר צפייה בתוצאות.
- **XAU extreme-hour reversal:** משפחה סמוכה מאוד לעבודה קיימת, ובסף “קיצוני” אמיתי אינה מבטיחה 50 החלטות בשנה.
- **תחילת/סוף חודש סביב WM/R:** רק 12–24 אירועים בשנה.
- **Tokyo open כללי:** אינו כלל מסחר עד שבוחרים כיוון או אות; האפשרות המבנית Gotobi כבר נכשלה.

**הערכת סיכוי כנה:** ההסתברות שאחד הווריאנטים המפורטים יעבור 6/7 שנים, עלות ≤3bp ומתאם מוחלט <0.3 ללא כוונון נוסף היא **פחות מ־2%**; ההסתברות למצוא מועמד חדש באמת בתוך המשפחות שכבר נבדקו קרובה יותר ל־**1%**.

המתאמים שלא נמדדו נשארים `UNKNOWN/ASSUMED`; לא השתמשתי ב״כנראה מתאם נמוך״ כדי להעביר משפחה שנכשלה. לא אושר שער, מסחר, דמו או פיתוח בוט.

## בדיקות מאגר שבוצעו

- ✅ `cat AGENTS.md`
- ✅ `rg -n -i 't404|t405|t398|r96|DE40|XAU|EURUSD|USDJPY|fix|fixing|gotobi|tokyo|xetra|comex|london|hour|season' docs/prereg/LEDGER.md`
- ✅ `rg -n -i 'XAU|gold|DE40|EURUSD|USDJPY|fix|fixing|gotobi|tokyo|xetra|comex|season|hour|extreme|reversal' docs/prereg docs/SCAN_PLAN.md docs/agents/grok_inbox.md -g '*.md'`
- ✅ `nl -ba docs/SCAN_PLAN.md | sed -n '961,997p'`
- ✅ `nl -ba docs/prereg/research_t312.md`
- ✅ `nl -ba docs/prereg/research_t323.md`
- ✅ `nl -ba docs/prereg/r68_index_intraday_scan.md`
- ✅ `nl -ba docs/prereg/r96_de40_us500_nyopen.md`
- ✅ `git status --short --branch` — לא שונו קבצים; בהתאם להגבלת t449 לא נוצרו commit או PR.

