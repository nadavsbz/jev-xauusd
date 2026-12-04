## t445 — השוואת מקורות לנתוני אופציות ולגמא דילרים

### מסקנה קצרה

- לצורך **שער פסילה זול על 2018–2020**, המועמד הזול ביותר שמכסה בפועל את התקופה ואת שלושת הנכסים הוא **ThetaData Options Standard, במחיר $80 לחודש**.
- הוא מספק היסטוריה מ־2016, endpoint היסטורי של open interest, ונתוני שרשרת ברמת חוזה. עם זאת, לא מצאתי התחייבות פומבית שהספק לעולם אינו מתקן קובץ היסטורי; לכן יש לתייג את ה־OI כ־**snapshot היסטורי של דיווח OPRA, אך guarantee של “ללא revisions” = UNKNOWN**.
- ל־NDX יש מגבלה חשובה: ThetaData מתעדת שמחיר המדד ההיסטורי שלה מתחיל רק במאי 2026. לכן עבור 2018–2020 צריך לספק מחיר NDX חיצוני ולחשב gamma עצמאית. [ThetaData — Making Requests](https://www.thetadata.net/docs/Articles/Data-And-Requests/Making-Requests.html)
- אם נדרשת ראיה חזקה יותר ותהליך נתונים נקי ופשוט, **ORATS ב־$599 חד־פעמי** הוא החלופה הסבירה. הוא מכסה 2007–היום, כ־500GB, וכולל OI, Greeks ושרשרת מלאה; אבל גם שם לא מצאתי התחייבות מפורשת ל־vintage בלתי־מתוקן.
- אם הדרישה היא מחמירה לחלוטין—“להוכיח שכל ערך OI הוא בדיוק הערך שפורסם בבוקר ההיסטורי ושמעולם לא הוחלף”—**אף אחד מהספקים שנבדקו אינו נותן זאת במפורש בדף הציבורי**. אין לקנות לפני קבלת תשובה כתובה או בדיקת sample/checksum.

---

## נקודת יסוד: מהו OI ‏point-in-time?

Open interest של יום מסחר אינו ידוע בזמן אמת. הוא מחושב לאחר הסליקה, מתפרסם בבוקר יום המסחר הבא ומייצג את סוף היום הקודם. Cboe מתארת שימוש ב־OCC EOD OI מן הלילה הקודם, שנשאר קבוע לאורך היום ומתעדכן בבוקר הבא; ThetaData מתארת אותו תהליך סביב 06:30 ET. [Cboe DataShop FAQ](https://datashop.cboe.com/faqs), [ThetaData — historical open interest](https://www.thetadata.net/docs/operations_python/option_history_open_interest.html)

לכן יש להפריד בין שלוש רמות:

1. **OI היסטורי יומי:** יש ערך לכל חוזה ולכל יום.
2. **OI שהיה זמין באותו בוקר:** ה־timestamp והשיוך ליום נכונים.
3. **vintage בלתי־מתוקן:** הספק שמר את הקובץ המקורי ולא החליף אותו לאחר תיקון OCC, תיקון parser או backfill.

רוב הספקים מוכיחים את 1; חלקם מתארים את 2; כמעט אף אחד אינו מתחייב בפומבי ל־3.

בנוסף, OI ציבורי אינו מספר לנו מי מחזיק בכל צד. לכן “dealer GEX” הוא תמיד **מודל** אלא אם הספק מחזיק נתוני participant-side אמיתיים. SpotGamma עצמה מסבירה שמודל בסיסי נאלץ להניח סימן לפוזיציות וש־OI אינו מזהה את מחזיקי החוזים. [SpotGamma — GEX methodology and limitations](https://spotgamma.com/gamma-exposure-gex/)

---

# טבלת השוואה

| מקור | מחיר ציבורי | כיסוי שנים רלוונטי | OI יומי PIT | נפח | בדיקת איכות עצמאית | GEX היסטורי PIT |
|---|---:|---|---|---|---|---|
| **Cboe DataShop** | הצעת מחיר דינמית לפי סמלים/תאריכים; אין מחירון קבוע מלא | Option EOD מ־2012 לפי דף המוצר; FAQ מציין 2010 | **כן ברמת snapshot תפעולי**; previous-night OCC OI. התחייבות לאי־revision: `UNKNOWN` | שלושה סמלים EOD: בינוני; OPRA מלא: גדול מאוד | מקור ראשוני/בורסה; אין audit בלתי־תלוי פומבי שנמצא | לא מוצר GEX מוכן; ניתן לחשב GEX PIT מהשרשרת |
| **ORATS** | **$599 חד־פעמי**, או $99 לחודש לזרם יומי | 2007–היום | OI היסטורי קיים; vintage/non-revision: `UNKNOWN` | כ־**500GB** לכל שוק האופציות EOD | ניקוי פנימי מתועד; לא נמצא audit עצמאי מלא | Greeks היסטוריים מאפשרים GEX; dealer sign עדיין הנחה |
| **OptionMetrics / WRDS** | מחיר מוסדי/אוניברסיטאי לפי הצעת מחיר; לא פומבי | 1996–היום | OI יומי קיים, אך מסד מחקר מתעדכן/מתוקן; strict PIT vintage: `UNKNOWN` | WRDS מדווח כ־**3.62TiB** למסד | השימוש האקדמי הרחב ביותר; מעל 300 מוסדות | אפשר לחשב; אין מוצר dealer-GEX PIT מוכן |
| **Massive / Polygon** | $29/$79/$199 לחודש לפי tier | trades/bars מ־2014; quotes רק מ־2022 | **לא ל־2018–2020**; היסטוריית OI החדשה מתחילה ב־2022 | trades שנתיים: בערך 2–10GB דחוסים לשנה | OPRA מקור הנתונים; לא נמצא audit עצמאי | לא ניתן לשחזר GEX OI ל־2018–2020 |
| **Databento OPRA** | historical pay-as-you-go; Standard live $199 לחודש | OPRA מ־2013 | לא מצאתי OI היסטורי ברמת חוזה כמוצר מובטח; OPRA price feed לבדו אינו מספיק | עד כמה TB ליום בגרנולריות מלאה | תשתית market-data מקצועית; לא בדיקת OI/GEX עצמאית | לא, אלא אם מוסיפים מקור OI נפרד |
| **ThetaData** | Value $40, **Standard $80**, Pro $160 לחודש | Standard מ־2016; Pro מ־2012 | endpoint יומי היסטורי שמייצג previous-day OI; non-revision guarantee: `UNKNOWN` | המערכת כולה מעל 3PB; שלושה roots בלבד קטנים בהרבה | אין audit חיצוני פומבי שמצאתי | ניתן לחשב עצמאית; NDX דורש spot חיצוני לפני 2026 |
| **SpotGamma** | Alpha כ־$299 חודשי או **$224 לחודש** בחיוב שנתי | קיימים מחקרי backtest על 2018–2020; גישת archive מלאה למנוי: `UNKNOWN` | raw OI archive להורדה: `UNKNOWN` | dashboard, לא data lake מתועד | מחקרי Cboe/אקדמיה תומכים במנגנון הכללי, לא באימות מלא של המודל הקנייני | קיימים נתונים היסטוריים פנימיים, אך PIT downloadable ל־2018–2020 אינו מובטח |
| **MenthorQ** | Premium **$129 לחודש**, Pro $349 | dashboard היסטורי עד שנה; Gamma Levels history רק 30 ימי מסחר | raw historical OI: לא מוצע בפומבי | קטן למשתמש; נפח backend לא מפורסם | לא נמצא audit חיצוני של סדרת GEX | PIT ל־30 יום לפי תיעוד; **לא** 2018–2020 |
| **Unusual Whales** | API Starter $99 לחודש; Data Shop מתומחר לפי בחירה, דוגמת יום בודד $2 | chain packages של שנה/5 שנים; API רגיל 1–2 שנות lookback | OI יומי קיים; immutable vintage: `UNKNOWN` | GEX CSV לדוגמה 2019–2026 כ־418MB; chain גדול יותר | לא נמצא audit עצמאי מלא | GEX מחושב מדי בוקר מ־OI; archive עמוק דורש Data Shop/enterprise |

---

# פירוט לפי מקור

## 1. Cboe DataShop

### מחיר וטווח

Cboe אינה מפרסמת מחיר אחיד לדרישה הזאת; המחיר מחושב לפי מוצר, סמלים, חודשים ותוספת Greeks. יש sample חינמי לצפייה, אך הרכישה עצמה היא לפ�� order calculator.

`Option EOD Summary` כולל שתי תמונות מצב—15:45 ET וסוף יום—עם NBBO, ‏OHLC, volume, ‏VWAP ו־OI; ניתן להוסיף IV ו־Greeks. דף המוצר מציין היסטוריה מינואר 2012, בעוד FAQ מציין ינואר 2010, ולכן תאריך ההתחלה המדויק למוצר/פורמט שנבחר צריך להיבדק בהצעת המחיר. בשני המקרים 2016–היום מכוסים. [Cboe Option EOD Summary](https://datashop.cboe.com/option-eod-summary), [Cboe DataShop FAQ](https://datashop.cboe.com/faqs)

### OI point-in-time

זה המקור המתועד ביותר מבחינת התזמון: Cboe אומרת שה־OI הוא OCC EOD מן הלילה הקודם, נשאר סטטי במהלך היום ומתעדכן בבוקר הבא. זה מתאים לבניית אות שהיה זמין לפני המסחר. [Cboe DataShop FAQ](https://datashop.cboe.com/faqs)

עם זאת, לא מצאתי התחייבות שהקובץ ההיסטורי לעולם אינו מוחלף. בנוסף, Cboe עצמה מפרסמת אזהרות על conventions היסטוריים, לרבות OI שהוזז ביום אחד בחלק ממוצרי Open-Close הישנים. [Cboe Open-Close Volume Summary](https://datashop.cboe.com/cboe-options-open-close-volume-summary)

### איכות ו־GEX

- יתרון: מקור exchange/OPRA/OCC, ולכן השרשרת הגולמית קרובה ביותר למקור.
- חסרון: אין audit עצמאי פומבי של כל ההיסטוריה.
- אין “dealer GEX” רשמי. אפשר לחשב gamma × OI × multiplier × spot², אבל סימן פוזיציית הדילר הוא הנחה.
- עבור Gate יומי, יש לשייך OI של סוף יום `t−1` למסחר ביום `t`, ולא להשתמש ב־OI שפורסם לאחר סיום `t`.

**שורה תחתונה:** המקור הסמכותי ביותר, אך לא בהכרח הזול ביותר.

---

## 2. ORATS

### מחיר וטווח

- היסטוריית Near-EOD מלאה מ־2007 ועד היום: **$599 חד־פעמי**.
- קובץ חדש מדי יום: **$99 לחודש**.
- הנתונים כוללים כ־6,000 סמלים, כל strike ו־expiry, ‏NBBO, ‏OI, Greeks, IV וערכים תאורטיים.
- הארכיון המלא הוא בערך **500GB**. [ORATS Near EOD](https://orats.com/near-eod-data), [ORATS Pricing](https://orats.com/pricing)

הצילום נעשה ב־15:46 ET, כדי להימנע מהתרחבות spreads בסגירה. ORATS מנקה quotes באמצעות put-call parity, הנחות דיבידנד ו־residual yield. [ORATS Near EOD](https://orats.com/near-eod-data)

### OI point-in-time

ה־API ההיסטורי כולל `callOpenInterest`/`putOpenInterest`, אך לא מצאתי בדף הציבורי התחייבות שה־OI הוא immutable vintage או הסבר על corrections. [ORATS Historical Data API](https://orats.com/docs/historical-data-api)

לכן הסיווג הוא:

- OI יומי היסטורי: **כן**.
- זמין לשחזור 2018–2020: **כן**.
- הוכחה שלא עודכן בדיעבד: **UNKNOWN**.

### איכות ו־GEX

ORATS מפרסמת שיטת ניקוי מפורטת, אך זו בדיקה פנימית, לא audit בלתי־תלוי. היתרון הוא שכל ה־Greeks וה־theoretical values כבר מחושבים בעקביות. ניתן לבנות GEX יומי as-of מן השרשרת, אך dealer sign אינו נצפה.

**שורה תחתונה:** התמורה הטובה ביותר אם רוצים archive מלא, מוכן ונוח, במחיר חד־פעמי ידוע.

---

## 3. OptionMetrics / WRDS

### מחיר וטווח

IvyDB US מכיל EOD לכל האופציות האמריקאיות על מניות, ETFs ומדדים מינואר 1996, כולל bid/ask, volume, OI, underlying, IV, Greeks, dividends, corporate actions ו־zero curves. [OptionMetrics IvyDB US](https://optionmetrics.com/united-states/)

המחיר אינו פומבי. הוא ניתן ��הצעת מחיר מוסדית או דרך מוסד שמנוי ל־WRDS. WRDS מציג גודל של כ־**3.62TiB** למסד שבשירותו. [WRDS — OptionMetrics](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/optionmetrics/)

### OI point-in-time

זהו מסד מחקר curated, לא archive ציבורי של קבצי morning vintage. הוא כולל OI לכל יום, אך עדכונים שנתיים ותיקוני איכות עשויים להחליף היסטוריה. לכן:

- OI יומי: **כן**.
- מתאים למחקר 2018–2020: **כן**.
- strict no-revision PIT: **UNKNOWN**, וסביר יותר לראות בו clean revised history מאשר immutable vintage.

### איכות ו־GEX

זה המקור בעל האימות החיצוני החזק ביותר במובן של שימוש אקדמי: OptionMetrics מציינת שימוש ביותר מ־300 מוסדות, והמסד הוא סטנדרט נפוץ במחקר אמפירי. [OptionMetrics IvyDB brochure](https://optionmetrics.com/wp-content/uploads/2023/03/IvyDB-US-Brochure.pdf)

אין dealer GEX מוכן. ניתן לחשב GEX, אבל לא לזהות dealer inventory אמיתי.

**שורה תחתונה:** הטוב ביותר למחקר אקדמי מסודר, אך המחיר אינו שקוף והוא כנראה אינו הבחירה הזולה לשער פסילה.

---

## 4. Polygon / Massive

### מחיר וטווח

התמחור האישי הנוכחי:

- Starter: $29 לחודש;
- Developer: $79;
- Advanced: $199.

Bars ו־trades באופציות מתחילים ביוני 2014; quotes מתחילים רק במרץ 2022. Advanced נותן את מלוא ההיסטוריה. קובצי trades הדחוסים הם בערך 1.9GB ב־2016, ‏2.9GB ב־2018, ‏3.2GB ב־2019 ו־7.35GB ב־2020. [Massive Options Trades](https://massive.com/docs/flat-files/options/trades?assetClass=options&license=personal&name=options_basic), [Massive Pricing](https://massive.com/pricing?frequency=Monthly&product=options)

### OI point-in-time

Massive אומרת במפורש שהיסטוריית OI לא הייתה זמינה ושצריך היה לשמור snapshot מדי יום. בנובמבר 2026 נוספה היסטוריית OI, אך היא מגיעה רק עד 2022. [Massive Options FAQ](https://massive.com/knowledge-base/categories/options), [Massive Changelog](https://massive.com/changelog)

לכן ל־2018–2020:

- trades/bars: כן;
- historical quotes: לא לכל התקופה;
- historical OI: **לא**.

### GEX

בלי OI יומי היסטורי אי אפשר לשחזר GEX מלא ל־2018–2020. Trades אינם תחליף ל־OI: אי אפשר להסיק מהם לבדם כמה חוזים נשארו פתוחים בסליקה.

**שורה תחתונה:** זול לנתוני trades, אך נפסל למשימת GEX של 2018–2020.

---

## 5. Databento OPRA

### מחיר וטווח

Databento מציעה OPRA מ־2013, כולל trades, NBBO של דקה, OHLCV, statistics ו־instrument definitions. מחיר היסטורי הוא usage-based; תוכנית OPRA Standard החיה היא $199 לחודש. [Databento OPRA](https://databento.com/datasets/OPRA.PILLAR), [Databento OPRA pricing announcement](https://databento.com/blog/introducing-new-opra-pricing-plans)

הנתונים עצומים: Databento מזהירה שה־OPRA המלא בגרנולריות הגבוהה ביותר עשוי להגיע ל־**כמה terabytes ביום**. [Databento OPRA](https://databento.com/datasets/OPRA.PILLAR)

### OI ו־GEX

לא מצאתי מוצר Databento שמבטיח historical daily contract OI ל־2018–2020. OPRA quotes/trades אינם כשלעצמם OI. סכמת `Statistics` עשויה להכיל הודעות סטטיסטיות מסוימות, אך אין בדף הציבורי התחייבות שממנה ניתן לשחזר שרשרת OI מלאה לכל SPX/NDX/QQQ בשנים האלה.

לכן:

- נתוני price/quote PIT: חזקים.
- OI PIT: **UNKNOWN/לא מוכח**.
- GEX הי��טורי: לא בלי מקור OI נוסף.

**שורה תחתונה:** טוב למחקר מיקרו־מבנה, יקר וכבד מדי לשער GEX יומי פשוט.

---

## 6. ThetaData

### מחיר וטווח

- Options Value: $40 לחודש, שש שנות היסטוריה;
- **Options Standard: $80 לחודש, היסטוריה מ־2016**;
- Options Pro: $160 לחודש, היסטוריה מיוני 2012.

ה־OI endpoint כלול גם ב־Value, Standard ו־Pro, אך Value אינו מגיע ל־2018 נכון ל־2026; לכן Standard הוא tier המינימלי למשימה. [ThetaData Pricing](https://thetadata.net/pricing), [ThetaData Subscription Matrix](https://www.thetadata.net/docs/Articles/Getting-Started/Subscriptions.html)

ThetaData מדווחת על יותר מ־3PB ועל עיבוד של יותר משני טריליון הודעות OPRA. [ThetaData Options Data](https://www.thetadata.net/options-data), [ThetaData historical announcement](https://www.thetadata.net/blog/2022-09-26-10-years-of-options-data-available-quantpy-partnership)

### OI point-in-time

התיעוד ברור לגבי הסמנטיקה:

- OI מדווח פעם ביום סביב 06:30 ET;
- הוא מייצג את סוף יום המסחר הקודם;
- ייתכן שלא תישלח הודעה חדשה כאשר ה־OI אפס.

[ThetaData — Open Interest](https://www.thetadata.net/docs/operations_python/option_history_open_interest.html)

זה מתאים לבניית snapshot pre-market. עדיין לא מצאתי התחייבות contractual לכך שקבצים ישנים לעולם אינם מתוקנים.

### מגבלת NDX

ThetaData אומרת שה־underlying price ההיסטורי של NDX מתחיל רק ב־11.5.2026. אפשר להעביר `stock_price` חיצוני לחישוב Greeks. [ThetaData — Making Requests](https://www.thetadata.net/docs/Articles/Data-And-Requests/Making-Requests.html)

לכן עבור 2018–2020:

- SPX/QQQ: ניתן לקבל chain/OI ולחשב;
- NDX: ניתן לקבל אופציות/OI, אך gamma מחייב מחיר NDX חיצוני;
- רצוי לחשב Greeks עצמאית לכל שלושת הנכסים כדי לשמור מתודולוגיה אחידה.

### איכות

לא נמצא audit בלתי־תלוי מפורסם. אפשר לבצע בדיקה עצמאית זולה:

1. לבחור 20 ימי מסחר מ־2018–2020;
2. להשוות OI ו־quotes מול sample של Cboe/ORATS;
3. לבדוק ש־OI של יום `t` זהה לערך שפורסם בבוקר `t+1`;
4. לבדוק חוזים חסרים, expiries, adjusted roots ו־zero-OI semantics;
5. לשמור SHA-256 של כל export.

**שורה תחתונה:** הזול ביותר שנראה מסוגל לבצע את Gate על כל התקופה.

---

## 7. SpotGamma

### מחיר וטווח

תוכנית Alpha מוצגת ב־$299 לחודש או $224 לחודש בחיוב שנתי של $2,691. [SpotGamma Pricing](https://spotgamma.com/subscribe-to-spotgamma/)

SpotGamma משתמשת ב־OPRA, feeds ישירים ובמודלים קנייניים. [SpotGamma — Data Sources](https://support.spotgamma.com/hc/en-us/articles/50266146223123-Where-does-SpotGamma-s-data-come-from)

קיימים באתר מחקרים המתייחסים במפורש ל־SPX gamma ב־2018–2020, ולכן ברור שהחברה החזיקה או בנתה סדרה היסטורית. [SpotGamma — 2018 comparison](https://spotgamma.com/january-2020-comparison-to-january-2018-stock-market/), [SpotGamma — positioning adjustments](https://spotgamma.com/spx-gamma-model-positioning-adjustments/)

### OI/GEX point-in-time

- המודל הקנייני עשוי להשתמש ב־OI ובזרימה תוך־יומית.
- לא מצאתי התחייבות שמנוי רגיל מקבל export יומי מלא של SPX/NDX/QQQ מאז 2016 או אפילו 2018.
- לא פורסמה מדיניות revisions או checksum.
- החברה מבהירה שה־dealer positioning הוא אומדן, לא מדידה ישירה.

**שורה תחתונה:** מתאים לכלי מסחר חי ולמחקר ויזואלי, לא כמקור raw data זול ושחזור מלא של Gate היסטורי.

---

## 8. MenthorQ

### מחיר וטווח

- Premium: $129 לחודש;
- Pro: $349 לחודש.

[MenthorQ pricing guide](https://menthorq.com/guide/is-menthorq-worth-it/)

המערכת מציגה historical Net GEX עד שנה; כלי Gamma Levels History מציג רק **30 ימי מסחר**, עם EOD levels שהיו תקפים לכל session וגרסה תוך־יומית. [MenthorQ Ticker Summary](https://menthorq.com/guide/ticker-summary-page-your-complete-market-dashboard-for-faster-smarter-trading-decisions/), [MenthorQ Gamma Levels History](https://menthorq.com/guide/gamma-levels-history-eod-intraday/)

### OI/GEX point-in-time

ה־EOD levels מתועדים כמבוססים על positioning של הסגירה הקודמת, ולכן הם PIT לתקופה המוצגת. [MenthorQ EOD and Intraday Levels](https://menthorq.com/guide/gamma-levels-end-of-day-intraday-indicators/)

אבל:

- אין archive פומבי ל־2018–2020;
- raw OI אינו מוצע;
- אין מדיניות revisions פומבית;
- אין audit עצמאי למודל;
- 30 ימים או שנה אינם מספיקים לשער המבוקש.

**שורה תחתונה:** נפסל בגלל טווח היסטורי, לא בגלל מחיר בלבד.

---

## 9. Unusual Whales

### מחיר וטווח

API Starter הוא $99 לחודש ומקבל שנה אחת; Basic/Advanced מקבלים שנתיים. היסטוריה עמוקה יותר דורשת enterprise או רכישה ב־Data Shop. [Unusual Whales API](https://unusualwhales.com/api_lander)

Data Shop מוכר EOD option chains עם OI ו־Gamma; הדוגמה באתר מציגה $2 ליום יחיד, ויש בחירה של שנה או חמש שנים, אך המחיר הכולל משתנה לפי ticker, טווח וחבילה. [Unusual Whales Option Chains Data Shop](https://unusualwhales.com/data_shop/option_chains)

האתר מציג גם קובץ GEX לדוגמה מ־2019–2026, כ־418MB, אבל זו אינה בהכרח הצעת מחיר או התחייבות גישה לכל השנים בכל tier. [Unusual Whales API](https://unusualwhales.com/api_lander)

### OI/GEX point-in-time

Unusual Whales מתעדת:

- OI מתעדכן בבוקר הבא סביב 06:45 ET;
- GEX מבוסס OI מחושב לאחר עדכון ה־OI;
- gamma עשויה להשתמש לפני הפתיחה ב־close הקודם או במודל pre-market, ולאחר הפתיחה מחושבת שוב.

[Unusual Whales — OI and Greeks update timing](https://unusualwhales.com/information/when-do-greeks-and-open-interest-update-on-unusual-whales)

לכן יש PIT תפעולי למוצר היומי, אך:

- archive של 2018 אינו מוכח;
- סדרת GEX שמתחילה ב־2019 אינה מכסה את כל 2018–2020;
- immutable raw OI vintage אינו מובטח;
- שיטת סימון dealer side היא מודל.

**שורה תחתונה:** יכול לשמש cross-check מ־2019 ואילך, אך אינו מקור יחיד לשער 2018–2020.

---

# בדיקות איכות עצמאיות אפשריות לפני כל רכישה

לא מצאתי certification עצמאי מלא לאף ספק. “משמש מוסדות” או “מקור OPRA” אינו שקול ל־audit. בדיקת איכות מחמירה צריכה לכלול:

1. **Sample חופף:** 10–20 ימים משנת 2018, 2019 ו־2020, לכל אחד מ־SPX/NDX/QQQ.
2. **OI lag:** לוודא שהפוזיציה ביום `t` משתמשת ב־OI של סוף `t−1`, שפורסם בבוקר `t`.
3. **Cross-vendor:** להשוות ThetaData או ORATS ל־Cboe על אותם contracts.
4. **Coverage:** ספירת strikes/expiries מול OCC series list.
5. **Corporate/contract adjustments:** בעיקר QQQ adjusted options.
6. **AM/PM settlement:** הפרדה נכונה ב־SPX.
7. **Zero OI מול missing message:** לא לפרש absence כאפס בלי כלל מתועד.
8. **NDX spot:** להשתמש באותו מקור spot ובאותה שעה לכל הימים.
9. **Checksums:** לשמור קבצים גולמיים, timestamp הורדה ו־SHA-256.
10. **Re-download test:** להוריד אותו יום שוב לאחר חודש ולבדוק אם hash או שורות השתנו.

רק בדיקה 10 יכולה לגלות בפועל אם הספק מחליף היסטוריה, בהיעדר התחייבות כתובה.

---

# איזה מקור הוא הזול ביותר לשער פסילה של 2018–2020?

## תשובה: ThetaData Standard — בתנאים

**עלות מינימלית ציבורית:** **$80 לחודש אחד**, לעומת $599 חד־פעמי ב־ORATS.

הוא עומד בדרישות הבסיסיות:

- היסטוריה מ־2016;
- SPX, NDX ו־QQQ;
- option chain ו־OI יומי;
- דיווח OI עם סמנטיקה ברורה של previous-session EOD;
- נפח הורדה סביר כאשר מגבילים לשלושה underlyings;
- אין צורך לקנות את כל שוק האופציות.

אך יש שלושה תנאים מהותיים:

1. **NDX gamma יחושב עם spot חיצוני**, משום שלהיסטוריית NDX underlying של ThetaData יש חוסר לפני מאי 2026.
2. **לא לקרוא לנתונים “immutable PIT”** בלי אישור כתוב או re-download/hash audit. הניסוח הנכון הוא:  
   `archived daily OI messages, previous-session semantics; revision policy UNKNOWN`.
3. **לחשב GEX עצמאית**, עם נוסחה והנחות קפואות, ולא להשתמש ב־GEX מוכן של צד שלישי. כך ניתן לדעת בדיוק מה היה קלט האות ומהי הנחת dealer sign.

## חלופה שמרנית יותר

**ORATS ב־$599 חד־פעמי** עדיפה אם רוצים:

- archive מלא אחד;
- chain מנוקה;
- spot proxy, IV ו־Greeks מוכנים;
- כיסוי רחב מ־2007;
- פחות עבודת הנדסת נתונים.

גם שם, strict no-revision OI נשאר `UNKNOWN`.

## מקורות שלא מתאימים לשער הזה

- **Massive:** אין OI לפני 2022.
- **Databento:** אין הוכחה ציבורית לשרשרת OI היסטורית מלאה.
- **MenthorQ:** היסטוריה קצרה מדי.
- **SpotGamma:** archive מלא למנוי אינו מתועד.
- **Unusual Whales:** היסטוריית GEX המוצהרת מתחילה ב־2019 ולא מכסה את 2018 במלואה.
- **OptionMetrics:** מתאים, אך מחירו אינו פומבי וסביר שאינו הזול.
- **Cboe:** מתאים ואיכותי, אך המחיר תלוי בהצעת order calculator ואינו נראה זול יותר מ־$80.

## פסק דין מחקרי

- **הזול ביותר לבדיקת פסילה:** ThetaData Standard, ‏$80, בכפוף ל־sample ולבדיקת revisions.
- **הזול ביותר עם archive EOD מוכן ופשוט:** ORATS, ‏$599 חד־פעמי.
- **החזק ביותר מבחינת מקור ראשוני:** Cboe DataShop.
- **החזק ביותר מבחינת שימוש אקדמי:** OptionMetrics.
- **מקור dealer-GEX מוכן וזול שמוכח כ־PIT מלא ל־2018–2020:** **לא נמצא**.

לא בוצעה רכישה או הרשמה, ואין כאן אישור של שער פסילה, פיתוח או מסחר. ההחלטה נשארת בידי המשתמש.

 [View task →](https://chatgpt.com/s/cd_6b0e2867978481919c8f446418c2cd6d)
