from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "processed" / "hr_analytics.db"
OUT_DIR = BASE_DIR / "data" / "exports"
OUT_DIR.mkdir(parents=True, exist_ok=True)

EXPORTS = {
    "kpi_overall": "SELECT * FROM v_kpi_attrition_overall;",
    "attrition_by_department": "SELECT * FROM v_attrition_by_department ORDER BY attrition_rate DESC;",
    "attrition_by_role": "SELECT * FROM v_attrition_by_role ORDER BY attrition_rate DESC;",
    "attrition_by_salary_band": "SELECT * FROM v_attrition_by_salary_band ORDER BY attrition_rate DESC;",
    "attrition_overtime": "SELECT * FROM v_attrition_overtime ORDER BY attrition_rate DESC;",
    "attrition_tenure_band": """
        SELECT * FROM v_attrition_tenure_band
        ORDER BY
          CASE tenure_band
            WHEN '<1' THEN 1
            WHEN '1-2' THEN 2
            WHEN '3-5' THEN 3
            WHEN '6-10' THEN 4
            ELSE 5
          END;
    """,
    "attrition_trend_estimated": "SELECT * FROM v_attrition_trend_estimated;"
}

con = sqlite3.connect(DB_PATH)

for name, query in EXPORTS.items():
    df = pd.read_sql(query, con)
    df.to_csv(OUT_DIR / f"{name}.csv", index=False)

con.close()

print("Exported KPI CSVs ✅")
print("Folder:", OUT_DIR)
print("Files:", sorted([p.name for p in OUT_DIR.glob('*.csv')]))
