-- =========================================
-- HR ANALYTICS | ATTRITION PROJECT
-- DATABASE: SQLite / PostgreSQL compatible
-- =========================================

PRAGMA foreign_keys = ON;

-- ======================
-- DIMENSION TABLES
-- ======================

CREATE TABLE IF NOT EXISTS dim_department (
    department_id INTEGER PRIMARY KEY,
    department_name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_job_role (
    job_role_id INTEGER PRIMARY KEY,
    job_role_name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_salary_band (
    salary_band_id INTEGER PRIMARY KEY,
    band_name TEXT UNIQUE NOT NULL,
    min_monthly_income INTEGER,
    max_monthly_income INTEGER
);

CREATE TABLE IF NOT EXISTS dim_employee (
    employee_id INTEGER PRIMARY KEY,       -- EmployeeNumber
    age INTEGER,
    gender TEXT,
    marital_status TEXT,
    education INTEGER,
    education_field TEXT,
    business_travel TEXT,
    distance_from_home INTEGER,

    department_id INTEGER,
    job_role_id INTEGER,
    salary_band_id INTEGER,

    monthly_income INTEGER,
    job_level INTEGER,
    overtime TEXT,

    total_working_years INTEGER,
    years_at_company INTEGER,
    years_in_current_role INTEGER,
    years_since_last_promotion INTEGER,
    years_with_curr_manager INTEGER,
    num_companies_worked INTEGER,
    training_times_last_year INTEGER,

    environment_satisfaction INTEGER,
    job_satisfaction INTEGER,
    relationship_satisfaction INTEGER,
    work_life_balance INTEGER,

    FOREIGN KEY (department_id) REFERENCES dim_department(department_id),
    FOREIGN KEY (job_role_id) REFERENCES dim_job_role(job_role_id),
    FOREIGN KEY (salary_band_id) REFERENCES dim_salary_band(salary_band_id)
);

-- ======================
-- FACT TABLE
-- ======================

CREATE TABLE IF NOT EXISTS fact_attrition (
    employee_id INTEGER PRIMARY KEY,
    attrition_flag INTEGER NOT NULL,        -- 1 = Yes, 0 = No
    attrition_text TEXT NOT NULL,
    estimated_exit_month INTEGER,           -- YYYYMM (estimated)
    estimated_attrition_cost REAL,

    FOREIGN KEY (employee_id) REFERENCES dim_employee(employee_id)
);

-- ======================
-- TIME DIMENSION (MONTH)
-- ======================

CREATE TABLE IF NOT EXISTS dim_time_month (
    month_key INTEGER PRIMARY KEY,           -- YYYYMM
    month_start_date TEXT
);
