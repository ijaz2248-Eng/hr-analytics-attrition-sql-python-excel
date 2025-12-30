from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = PROCESSED_DIR / "hr_analytics.db"
SCHEMA_PATH = BASE_DIR / "sql" / "01_schema.sql"

# If something exists at DB_PATH but it's NOT a file, remove it (usually it's a folder)
if DB_PATH.exists() and not DB_PATH.is_file():
    # This handles the case where hr_analytics.db is mistakenly a directory
    for p in DB_PATH.rglob("*"):
        if p.is_file():
            p.unlink()
    for p in sorted(DB_PATH.rglob("*"), reverse=True):
        if p.is_dir():
            p.rmdir()
    DB_PATH.rmdir()

# If an old DB file exists, delete it to recreate cleanly
if DB_PATH.exists() and DB_PATH.is_file():
    DB_PATH.unlink()

schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

con = sqlite3.connect(DB_PATH)
con.executescript(schema_sql)
con.commit()

cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
tables = [r[0] for r in cur.fetchall()]
con.close()

print("Created DB:", DB_PATH)
print("Tables:", tables)
