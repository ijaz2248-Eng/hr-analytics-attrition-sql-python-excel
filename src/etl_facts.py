from pathlib import Path
import sqlite3
import pandas as pd
import numpy as np
from datetime import date

BASE_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = BASE_DIR / "data" / "raw" / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
DB_PATH  = BASE_DIR / "data" / "processed" / "hr_analytics.db"

COST_MULTIPLIER = 0.30  # document this in docs/assumptions.md

def salary_band_for_income(con: sqlite3.Connection, income: int) -> int:
    # find band where min<=income<=max
    row = con.execute(
        """
        SELECT salary_band_id
        FROM dim_salary_band
        WHERE ? BETWEEN min_monthly_income AND max_monthly_income
        ORDER BY min_monthly_income
        LIMIT 1;
        """,
        (income,)
    ).fetchone()
    return int(row[0]) if row else 1

def main():
    df = pd.read_csv(CSV_PATH)

    # Clean essentials
    df = df.dropna(subset=["EmployeeNumber", "Department", "JobRole", "MonthlyIncome", "Attrition"])
    df["MonthlyIncome"] = pd.to_numeric(df["MonthlyIncome"], errors="coerce")
    df = df.dropna(subset=["MonthlyIncome"])

    df["Attrition_flag"] = (df["Attrition"].str.strip().str.lower() == "yes").astype(int)

    # Estimated exit month (ONLY for attrition=1)
    today = date.today()
    cur_month_index = today.year * 12 + (today.month - 1)
    years = pd.to_numeric(df["YearsAtCompany"], errors="coerce").fillna(0).clip(lower=0)
    months_back = (years * 12).round().astype(int)
    exit_month_index = cur_month_index - months_back
    exit_year = (exit_month_index // 12).astype(int)
    exit_month = (exit_month_index % 12 + 1).astype(int)
    df["EstimatedExitMonthKey"] = (exit_year * 100 + exit_month).astype("Int64")
    df.loc[df["Attrition_flag"] == 0, "EstimatedExitMonthKey"] = pd.NA

    # Estimated attrition cost
    df["AnnualSalary"] = df["MonthlyIncome"] * 12
    df["EstimatedAttritionCost"] = np.where(df["Attrition_flag"] == 1,
                                            df["AnnualSalary"] * COST_MULTIPLIER,
                                            0.0)

    con = sqlite3.connect(DB_PATH)

    # Lookups
    dept_map = dict(con.execute("SELECT department_name, department_id FROM dim_department;").fetchall())
    role_map = dict(con.execute("SELECT job_role_name, job_role_id FROM dim_job_role;").fetchall())

    # Clear target tables for rerun
    con.execute("DELETE FROM fact_attrition;")
    con.execute("DELETE FROM dim_employee;")
    con.execute("DELETE FROM dim_time_month;")

    # Insert employees + facts
    emp_rows = []
    fact_rows = []
    month_keys = set()

    for _, r in df.iterrows():
        emp_id = int(r["EmployeeNumber"])
        dept_id = int(dept_map[r["Department"]])
        role_id = int(role_map[r["JobRole"]])
        income = int(r["MonthlyIncome"])
        band_id = salary_band_for_income(con, income)

        emp_rows.append((
            emp_id,
            int(r.get("Age")) if pd.notna(r.get("Age")) else None,
            r.get("Gender"),
            r.get("MaritalStatus"),
            int(r.get("Education")) if pd.notna(r.get("Education")) else None,
            r.get("EducationField"),
            r.get("BusinessTravel"),
            int(r.get("DistanceFromHome")) if pd.notna(r.get("DistanceFromHome")) else None,

            dept_id,
            role_id,
            band_id,

            income,
            int(r.get("JobLevel")) if pd.notna(r.get("JobLevel")) else None,
            str(r.get("OverTime")).strip().title() if pd.notna(r.get("OverTime")) else None,

            int(r.get("TotalWorkingYears")) if pd.notna(r.get("TotalWorkingYears")) else None,
            int(r.get("YearsAtCompany")) if pd.notna(r.get("YearsAtCompany")) else None,
            int(r.get("YearsInCurrentRole")) if pd.notna(r.get("YearsInCurrentRole")) else None,
            int(r.get("YearsSinceLastPromotion")) if pd.notna(r.get("YearsSinceLastPromotion")) else None,
            int(r.get("YearsWithCurrManager")) if pd.notna(r.get("YearsWithCurrManager")) else None,
            int(r.get("NumCompaniesWorked")) if pd.notna(r.get("NumCompaniesWorked")) else None,
            int(r.get("TrainingTimesLastYear")) if pd.notna(r.get("TrainingTimesLastYear")) else None,

            int(r.get("EnvironmentSatisfaction")) if pd.notna(r.get("EnvironmentSatisfaction")) else None,
            int(r.get("JobSatisfaction")) if pd.notna(r.get("JobSatisfaction")) else None,
            int(r.get("RelationshipSatisfaction")) if pd.notna(r.get("RelationshipSatisfaction")) else None,
            int(r.get("WorkLifeBalance")) if pd.notna(r.get("WorkLifeBalance")) else None
        ))

        exit_key = r["EstimatedExitMonthKey"]
        if pd.notna(exit_key):
            month_keys.add(int(exit_key))

        fact_rows.append((
            emp_id,
            int(r["Attrition_flag"]),
            str(r["Attrition"]).strip().title(),
            int(exit_key) if pd.notna(exit_key) else None,
            float(r["EstimatedAttritionCost"])
        ))

    con.executemany("""
        INSERT INTO dim_employee(
          employee_id, age, gender, marital_status, education, education_field, business_travel, distance_from_home,
          department_id, job_role_id, salary_band_id,
          monthly_income, job_level, overtime,
          total_working_years, years_at_company, years_in_current_role, years_since_last_promotion, years_with_curr_manager,
          num_companies_worked, training_times_last_year,
          environment_satisfaction, job_satisfaction, relationship_satisfaction, work_life_balance
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);
    """, emp_rows)

    con.executemany("""
        INSERT INTO fact_attrition(
          employee_id, attrition_flag, attrition_text, estimated_exit_month, estimated_attrition_cost
        ) VALUES (?,?,?,?,?);
    """, fact_rows)

    # Insert time months (estimated)
    months_sorted = sorted(month_keys)
    con.executemany("""
        INSERT INTO dim_time_month(month_key, month_start_date)
        VALUES(?, ?);
    """, [(m, f"{m//100:04d}-{m%100:02d}-01") for m in months_sorted])

    con.commit()

    # Quick validation
    emp_n = con.execute("SELECT COUNT(*) FROM dim_employee;").fetchone()[0]
    leavers = con.execute("SELECT SUM(attrition_flag) FROM fact_attrition;").fetchone()[0]
    con.close()

    print("Loaded employees + facts ✅")
    print("dim_employee rows:", emp_n)
    print("leavers (attrition=1):", leavers)

if __name__ == "__main__":
    main()
