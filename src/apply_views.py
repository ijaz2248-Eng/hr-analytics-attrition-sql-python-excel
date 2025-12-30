from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "processed" / "hr_analytics.db"
VIEWS_SQL = BASE_DIR / "sql" / "02_views.sql"

sql = VIEWS_SQL.read_text(encoding="utf-8")

con = sqlite3.connect(DB_PATH)
con.executescript(sql)
con.commit()

# quick check
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name;")
views = [r[0] for r in cur.fetchall()]
con.close()

print("Views created ✅")
print(views)
