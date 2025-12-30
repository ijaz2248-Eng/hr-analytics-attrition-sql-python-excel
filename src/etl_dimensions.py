from pathlib import Path
import sqlite3
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = BASE_DIR / "data" / "raw" / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
DB_PATH  = BASE_DIR / "data" / "processed" / "hr_analytics.db"

def build_salary_bands(df: pd.DataFrame) -> pd.DataFrame:
    # Quantile-based bands (robust)
    q = df["MonthlyIncome"].quantile([0, 0.25, 0.50, 0.75, 1.0]).values
    q = np.unique(q)
    if len(q) < 5:
        q = np.array([0, 3000, 6000, 9000, df["MonthlyIncome"].max() + 1])

    labels = ["Low", "Mid", "High", "Very High"][: len(q) - 1]
    df["SalaryBand"] = pd.cut(df["MonthlyIncome"], bins=q, labels=labels, include_lowest=True).astype(str)
    df["SalaryBand"] = df["SalaryBand"].replace("nan", "Mid")

    band_stats = (df.groupby("SalaryBand")["MonthlyIncome"]
                    .agg(["min", "max"])
                    .reset_index()
                    .rename(columns={"SalaryBand":"band_name","min":"min_monthly_income","max":"max_monthly_income"}))
    return band_stats.sort_values("min_monthly_income").reset_index(drop=True)

def main():
    df = pd.read_csv(CSV_PATH)

    # Basic clean
    df = df.dropna(subset=["Department", "JobRole", "MonthlyIncome"])
    df["MonthlyIncome"] = pd.to_numeric(df["MonthlyIncome"], errors="coerce")
    df = df.dropna(subset=["MonthlyIncome"])

    dim_department = pd.DataFrame({"department_name": sorted(df["Department"].unique())})
    dim_job_role   = pd.DataFrame({"job_role_name": sorted(df["JobRole"].unique())})
    dim_salary_band = build_salary_bands(df)

    con = sqlite3.connect(DB_PATH)

    # Clear dims (safe rerun)
    con.execute("DELETE FROM dim_department;")
    con.execute("DELETE FROM dim_job_role;")
    con.execute("DELETE FROM dim_salary_band;")

    # Insert with explicit ids (stable)
    con.executemany(
        "INSERT INTO dim_department(department_id, department_name) VALUES(?, ?);",
        [(i+1, name) for i, name in enumerate(dim_department["department_name"].tolist())]
    )
    con.executemany(
        "INSERT INTO dim_job_role(job_role_id, job_role_name) VALUES(?, ?);",
        [(i+1, name) for i, name in enumerate(dim_job_role["job_role_name"].tolist())]
    )
    con.executemany(
        "INSERT INTO dim_salary_band(salary_band_id, band_name, min_monthly_income, max_monthly_income) VALUES(?, ?, ?, ?);",
        [(i+1, r["band_name"], int(r["min_monthly_income"]), int(r["max_monthly_income"]))
         for i, r in dim_salary_band.iterrows()]
    )

    con.commit()

    # Quick counts
    dept_n = con.execute("SELECT COUNT(*) FROM dim_department;").fetchone()[0]
    role_n = con.execute("SELECT COUNT(*) FROM dim_job_role;").fetchone()[0]
    band_n = con.execute("SELECT COUNT(*) FROM dim_salary_band;").fetchone()[0]
    con.close()

    print("Loaded dimensions ✅")
    print("dim_department:", dept_n)
    print("dim_job_role:", role_n)
    print("dim_salary_band:", band_n)

if __name__ == "__main__":
    main()
