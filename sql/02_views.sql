PRAGMA foreign_keys = ON;

-- Overall KPI
DROP VIEW IF EXISTS v_kpi_attrition_overall;
CREATE VIEW v_kpi_attrition_overall AS
SELECT
  COUNT(*) AS headcount,
  SUM(attrition_flag) AS leavers,
  ROUND(1.0 * SUM(attrition_flag) / COUNT(*), 4) AS attrition_rate,
  ROUND(SUM(estimated_attrition_cost), 2) AS total_estimated_attrition_cost
FROM fact_attrition;

-- Attrition by department
DROP VIEW IF EXISTS v_attrition_by_department;
CREATE VIEW v_attrition_by_department AS
SELECT
  d.department_name,
  COUNT(*) AS headcount,
  SUM(f.attrition_flag) AS leavers,
  ROUND(1.0 * SUM(f.attrition_flag) / COUNT(*), 4) AS attrition_rate
FROM fact_attrition f
JOIN dim_employee e ON e.employee_id = f.employee_id
JOIN dim_department d ON d.department_id = e.department_id
GROUP BY d.department_name;

-- Attrition by role
DROP VIEW IF EXISTS v_attrition_by_role;
CREATE VIEW v_attrition_by_role AS
SELECT
  r.job_role_name,
  COUNT(*) AS headcount,
  SUM(f.attrition_flag) AS leavers,
  ROUND(1.0 * SUM(f.attrition_flag) / COUNT(*), 4) AS attrition_rate
FROM fact_attrition f
JOIN dim_employee e ON e.employee_id = f.employee_id
JOIN dim_job_role r ON r.job_role_id = e.job_role_id
GROUP BY r.job_role_name;

-- Attrition by salary band
DROP VIEW IF EXISTS v_attrition_by_salary_band;
CREATE VIEW v_attrition_by_salary_band AS
SELECT
  b.band_name,
  COUNT(*) AS headcount,
  SUM(f.attrition_flag) AS leavers,
  ROUND(1.0 * SUM(f.attrition_flag) / COUNT(*), 4) AS attrition_rate
FROM fact_attrition f
JOIN dim_employee e ON e.employee_id = f.employee_id
JOIN dim_salary_band b ON b.salary_band_id = e.salary_band_id
GROUP BY b.band_name;

-- Overtime vs attrition
DROP VIEW IF EXISTS v_attrition_overtime;
CREATE VIEW v_attrition_overtime AS
SELECT
  e.overtime,
  COUNT(*) AS headcount,
  SUM(f.attrition_flag) AS leavers,
  ROUND(1.0 * SUM(f.attrition_flag) / COUNT(*), 4) AS attrition_rate
FROM fact_attrition f
JOIN dim_employee e ON e.employee_id = f.employee_id
GROUP BY e.overtime;

-- Tenure bands
DROP VIEW IF EXISTS v_attrition_tenure_band;
CREATE VIEW v_attrition_tenure_band AS
SELECT
  CASE
    WHEN e.years_at_company < 1 THEN '<1'
    WHEN e.years_at_company BETWEEN 1 AND 2 THEN '1-2'
    WHEN e.years_at_company BETWEEN 3 AND 5 THEN '3-5'
    WHEN e.years_at_company BETWEEN 6 AND 10 THEN '6-10'
    ELSE '10+'
  END AS tenure_band,
  COUNT(*) AS headcount,
  SUM(f.attrition_flag) AS leavers,
  ROUND(1.0 * SUM(f.attrition_flag) / COUNT(*), 4) AS attrition_rate
FROM fact_attrition f
JOIN dim_employee e ON e.employee_id = f.employee_id
GROUP BY tenure_band;

-- Estimated trend (ONLY for visuals; dataset is snapshot)
DROP VIEW IF EXISTS v_attrition_trend_estimated;
CREATE VIEW v_attrition_trend_estimated AS
SELECT
  t.month_start_date,
  COUNT(*) AS leavers
FROM fact_attrition f
JOIN dim_time_month t ON t.month_key = f.estimated_exit_month
WHERE f.attrition_flag = 1
GROUP BY t.month_start_date
ORDER BY t.month_start_date;
