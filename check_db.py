import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "processed" / "hr_analytics.db"

print("Using DB:", DB_PATH)

con = sqlite3.connect(DB_PATH)
cur = con.cursor()

cur.execute("""
SELECT name
FROM sqlite_master
WHERE type='table'
ORDER BY name;
""")

tables = [row[0] for row in cur.fetchall()]
print(tables)

con.close()
