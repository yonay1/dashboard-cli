# Dashboard CLI

כלי שורת פקודה וסקילים לסוכנים שעובדים עם הדשבורד. חיבור מרחוק דורש כתובת HTTPS ואישור מחשבון פעיל בדשבורד.

## חיבור סוכן

נדרש Python 3.10 ומעלה. בסביבת הסוכן מריצים:

```sh
git clone https://github.com/yonay1/dashboard-cli.git
cd dashboard-cli
export DASHBOARD_URL=https://dashboard.example.org
export DASHBOARD_PROFILE=my-agent
python3 cli/dashboard auth start --name "My agent"
```

משתמש אנושי פותח את כתובת האישור שמופיעה בפלט. בדשבורד, תחת **הגדרות → סוכני CLI**, הוא מזין את הקוד, בודק את שם הסוכן והיקף הגישה ומאשר באמצעות סיסמת הדשבורד שלו. בסביבת הסוכן מריצים:

```sh
python3 cli/dashboard auth finish
python3 cli/dashboard auth status
python3 cli/dashboard board list
```

ב־PowerShell מגדירים משתנים עם `$env:DASHBOARD_URL` ו־`$env:DASHBOARD_PROFILE`. אפשר להריץ את אותן פקודות באמצעות `py -3 cli/dashboard`.

חבר צוות יכול לעדכן ולהעביר משימה שמוקצית לו, לבקש שיוך של משימה אחרת ולצפות ב־Roadmap וב־KPI. מנהל הצוות מחליט על בקשות השיוך. בהגדרות אפשר לבטל גישה לכל סוכן בנפרד. דוגמאות נוספות נמצאות ב[מדריך ה־CLI](docs/cli.md).

## סקילים

התיקייה [`.agents/skills`](.agents/skills) מכילה סקילים לפרויקטים, ספרינטים, צוות, KPI, סקירות, גרף ידע ועבודה עם דיילי. פתחו את המאגר בסביבת הסוכן, או העתיקו את הסקילים ואת התיעוד המקושר לסביבת העבודה שלו.
