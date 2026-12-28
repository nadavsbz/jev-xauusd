# תוכנית פיצול PR #44 ומיזוג ל-main (טיוטה, 27.12.2026; **לא בוצע דבר**)

**מקור:** חלוקת העבודה של נדב (Issue #45, תגובה 8120587347): "הכנת פיצול PR #44 בלי ביצוע". מיזוג ל-main, פרטיות הריפו ומחיקת קבצים הם החלטות של נדב.

## המצב (VERIFIED, ‏27.12.2026)
- **הענף `feat/portfolio` מול `main`:** ‏737 קומיטים, ‏2,122 קבצים, כ-438,600 שורות.
- **התפלגות הקבצים:**
  - ‏`docs/evidence`: ‏803
  - ‏`docs/agents`: ‏611 (ערוצי Grok ו-ChatGPT ונתוניהם)
  - ‏`research/*`: כ-500
  - ‏`docs/prereg`: ‏117
  - כלים ו-mql5: כ-10
- **הקבצים הגדולים** הם כולם בתוך `docs/agents/grok_data`. הגדול ביותר 4.9MB, ו-`grok_inbox.md` לבדו 1.5MB.

## בדיקת חשיפות (VERIFIED, ‏27.12.2026)
- **מספרי חשבון:** אף אחד מ-12 מספרי החשבון שלנו (מ-`accounts.json` ומ-`secrets/`) לא מופיע:
  - לא בקבצים שבענף;
  - **ולא באף קומיט בהיסטוריה** (`git log --all -S`).
- **כתובות IP:** אין בקבצים.
- **סיסמאות:** אין. הסקריפטים קוראים סיסמאות מקובץ חיצוני (`accounts.json`, שנמצא ב-.gitignore). שלוש ההתאמות של "חשבון + מספר" במסמכים הן מספרים של אותות ציבוריים או של צד שלישי, לא שלנו.
- **ממצא P2:**
  - ‏`docs/agents/grok_data` מכיל היסטוריות עסקאות מלאות של אותות MQL5 ציבוריים של צד שלישי (למשל `t241_mql5mt4b/*.history.csv` ו-`t302b/*_history.csv`).
  - הן ציבוריות במקור, אבל הפצה מחדש שלהן בריפו ציבורי היא שאלה של תנאי השימוש.
  - **הצעה:** להוציא אותן מהמיזוג ולהשאיר בענף, או להפוך את הריפו לפרטי. ההחלטה של נדב.

## הפיצול המוצע: שלושה PR-ים, מ-main, לפי הסדר
| PR | מה נכנס | למה ככה | גודל |
|---|---|---|---|
| **1. תשתית** | ‏`tools/*`, ‏`mql5/*` (קוד, בלי set עם פרטים), `.gitignore`, ‏README מעודכן | קוד שמשמש את כל המחקר. ‏Codex יכול לבקר אותו בפועל | כ-15 קבצים |
| **2. מחקר והחלטות** | ‏`docs/prereg/*` (כולל LEDGER), ‏`docs/C1_FROZEN_SPEC.md`, ‏`docs/reviews/*`, ‏`docs/research/*`, ‏`research/*` (סקריפטים, תורים ותוצאות jsonl), ‏`docs/evidence/*` (סיכומי JSON של ריצות) | הראיות של כל ההחלטות. כל רישום מראש עם התוצאה שלו | כ-1,500 קבצים |
| **3. ערוצי הסוכנים** | ‏`docs/agents/*` (‏inbox/outbox ו-grok_data), בלי היסטוריות של צד שלישי | ארכיון תקשורת. לא נדרש לשחזור תוצאות | כ-600 קבצים |

- **שיטה:**
  - כל PR נבנה מ-`main` עם `git checkout feat/portfolio -- <נתיבים>`, בקומיט אחד, עם הפניה לקומיטים המקוריים.
  - ההיסטוריה המלאה נשארת בענף `feat/portfolio`, שלא נמחק.
- **בדיקה לפני כל PR:**
  - אותה סריקת חשיפות.
  - הרצה חוזרת של סקריפט אחד מכל תחום, כדי לוודא שהוא עובד מ-main.
- **‏Codex:** ביקורת על PR 1 ו-PR 2. על PR 3 אין צורך בביקורת.
- **PR #44:** נסגר עם הפניה לשלושה החדשים אחרי שהם ממוזגים. לא לפני כן.

## README (טיוטת תוכן ל-PR 1)
- **המצב הנוכחי במקום "שלב 0":**
  - ‏C1 בדמו מ-23.12.2026.
  - ‏BD: מחקר ב-tester בלבד, והצי החי כבוי מאז הקריסה.
  - ‏t464: אין זרוע BD שורדת.
  - ‏t466: הטסטר משחזר 22% מהקריסות החיות.
- **קישורים:** ‏LEDGER, ‏C1_FROZEN_SPEC וההחלטות האחרונות ב-Issue #45.
- **כללי היסוד הקיימים נשארים כלשונם.**

## החלטות שממתינות לנדב
1. לאשר את הפיצול לשלושה, או להעדיף מיזוג אחד.
2. ריפו ציבורי או פרטי. הסריקה לא מצאה חשיפה של חשבונות שלנו, אבל יש בו נתונים של צד שלישי ותיעוד מלא של הצי.
3. היסטוריות של אותות צד שלישי: להשאיר בענף בלבד, או למחוק מהריפו.

## נספח (28.12): רשימת ההחרגה לאפשרות א (ממתין להחלטה של נדב, לא בוצע)
אלה 27 קבצי נתונים ומסמכים שמכילים נתונים של החשבונות החיים: יתרות, הפקדות ומשיכות, רווח והפסד יומי, וירידות. לפי אפשרות א הם נשארים רק בענף ולא נכנסים ל-main.

קבצים שהוחרגו מהרשימה:
- דוחות טסטר (`*_live*.json` עם `report_file`). שם הקובץ מטעה, אבל אלה ריצות טסטר.
- קוד, כלומר קובצי `.py`.

- `docs/BD1_CRASH_CAUSE.md`
- `docs/BD1_GUARD_ANALYSIS.md`
- `docs/BD1_GUARD_FORWARD.md`
- `docs/FLEET_LOTGUARD_PLAN.md`
- `docs/FLEET_STATUS.md`
- `docs/evidence/bd1_crash_days_who_closed.csv`
- `docs/evidence/bd1_lotguard.json`
- `docs/evidence/bd1_lotguard_ext.json`
- `docs/evidence/bd1_rescue.json`
- `docs/evidence/bd1_stepguard.json`
- `docs/evidence/bd_cal_nov25_account.json`
- `docs/evidence/btc_bot_account_daily.json`
- `docs/evidence/bull_eglobal_vs_bd1_crash_days.json`
- `docs/evidence/bull_robo_vs_bd1_crash_days.json`
- `docs/evidence/clone_vs_live_v2.json`
- `docs/evidence/fleet_guard_replay.json`
- `docs/evidence/fleet_h4_gate.json`
- `docs/evidence/fleet_lotguard.json`
- `docs/evidence/fleet_lotguard_weekly.json`
- `docs/evidence/fleet_mix.json`
- `docs/evidence/fleet_real_dd.json`
- `docs/evidence/fleet_sentinel.json`
- `docs/evidence/fleet_sentinel_sens.json`
- `docs/evidence/fleet_status.json`
- `research/bd1/cmp_live_months.json`
- `research/bd1/lot_schedule_live.json`
- `research/mgmt/acc1_schedule.json`
- `docs/evidence/bd_crash_days_2026.csv`: נוסף ב-28.12 בעקבות ממצא Codex ב-PR #47. הקובץ מכיל רווח והפסד יומי בדולרים לכל חשבון חי. הוא לא היה ב-main, ולכן מספיק לא להכניס אותו.

- **מגבלה:** מסמכי מחקר כמו `research_t466.md` ו-`research_t468.md` מציינים אחוזים יומיים לכל חשבון, אבל לא יתרות. הם לא ברשימה. אם נדב רוצה גם אותם בחוץ, צריך עוד סבב.
- **שינוי נוסף לפי אפשרות א:** להחליף את הדוא"ל הפרטי ב-`docs/HANDOFF.md` (שורה 31) ובהוראות ה-commit בכתובת noreply של GitHub.
