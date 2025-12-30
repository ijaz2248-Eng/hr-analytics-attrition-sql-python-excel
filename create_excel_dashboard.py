# create_excel_dashboard.py
# Creates/updates: dashboard/HR_Attrition_Dashboard.xlsx
# - Loads the 7 exported CSVs into separate sheets
# - Builds a simple executive Dashboard sheet:
#   KPI cards + charts (Dept, Overtime, Salary Band, Tenure Band, Trend)
#
# Run (from repo root):
#   python create_excel_dashboard.py

from pathlib import Path
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList

BASE_DIR = Path(__file__).resolve().parent
EXPORT_DIR = BASE_DIR / "data" / "exports"
XLSX_PATH = BASE_DIR / "dashboard" / "HR_Attrition_Dashboard.xlsx"

CSV_FILES = [
    "kpi_overall.csv",
    "attrition_by_department.csv",
    "attrition_by_role.csv",
    "attrition_by_salary_band.csv",
    "attrition_overtime.csv",
    "attrition_tenure_band.csv",
    "attrition_trend_estimated.csv",
]

SHEET_MAP = {
    "kpi_overall.csv": "kpi_overall",
    "attrition_by_department.csv": "by_department",
    "attrition_by_role.csv": "by_role",
    "attrition_by_salary_band.csv": "by_salary_band",
    "attrition_overtime.csv": "by_overtime",
    "attrition_tenure_band.csv": "by_tenure_band",
    "attrition_trend_estimated.csv": "trend_estimated",
}

def autosize_columns(ws, max_width=42):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            v = "" if cell.value is None else str(cell.value)
            if len(v) > max_len:
                max_len = len(v)
        ws.column_dimensions[col_letter].width = min(max(10, max_len + 2), max_width)

def write_df_to_sheet(ws, df: pd.DataFrame, table_name: str):
    ws.delete_rows(1, ws.max_row)
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append(list(row))

    # Format header
    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Add as Excel Table
    nrows = ws.max_row
    ncols = ws.max_column
    ref = f"A1:{get_column_letter(ncols)}{nrows}"
    tab = Table(displayName=table_name, ref=ref)
    tab.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium9",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False
    )
    ws.add_table(tab)

    # Freeze header
    ws.freeze_panes = "A2"

    autosize_columns(ws)

def ensure_workbook(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return load_workbook(path)
    wb = Workbook()
    # remove default sheet
    if "Sheet" in wb.sheetnames:
        wb.remove(wb["Sheet"])
    wb.save(path)
    return wb

def get_or_create_sheet(wb, name: str):
    if name in wb.sheetnames:
        ws = wb[name]
        # clear existing content
        ws.delete_rows(1, ws.max_row)
        return ws
    return wb.create_sheet(title=name)

def style_kpi_cell(ws, cell_addr, big=False):
    cell = ws[cell_addr]
    cell.font = Font(bold=True, size=22 if big else 14)
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.fill = PatternFill("solid", fgColor="F2F2F2")
    thin = Side(style="thin", color="BFBFBF")
    cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)

def build_dashboard(wb):
    # Recreate Dashboard sheet cleanly
    if "Dashboard" in wb.sheetnames:
        wb.remove(wb["Dashboard"])
    ws = wb.create_sheet("Dashboard", 0)

    ws["A1"] = "HR Analytics — Employee Attrition (SQL + Python + Excel)"
    ws["A1"].font = Font(size=16, bold=True)
    ws.merge_cells("A1:H1")

    ws["A2"] = "Executive Dashboard (data source: data/exports/*.csv)"
    ws["A2"].font = Font(size=10, color="666666")
    ws.merge_cells("A2:H2")

    # KPI labels
    ws["A4"] = "Headcount"
    ws["C4"] = "Leavers"
    ws["E4"] = "Attrition Rate"
    ws["G4"] = "Est. Attrition Cost"

    for addr in ["A4","C4","E4","G4"]:
        ws[addr].font = Font(bold=True, size=11)
        ws[addr].alignment = Alignment(horizontal="center")

    # KPI values (from kpi_overall sheet)
    # kpi_overall columns: headcount, leavers, attrition_rate, total_estimated_attrition_cost
    ws.merge_cells("A5:B6")
    ws.merge_cells("C5:D6")
    ws.merge_cells("E5:F6")
    ws.merge_cells("G5:H6")

    ws["A5"] = "=kpi_overall!A2"
    ws["C5"] = "=kpi_overall!B2"
    ws["E5"] = "=kpi_overall!C2"
    ws["G5"] = "=kpi_overall!D2"

    style_kpi_cell(ws, "A5", big=True)
    style_kpi_cell(ws, "C5", big=True)
    style_kpi_cell(ws, "E5", big=True)
    style_kpi_cell(ws, "G5", big=True)

    ws["E5"].number_format = "0.0%"
    ws["G5"].number_format = "#,##0"

    # Section titles
    ws["A8"] = "Attrition Rate by Department"
    ws["E8"] = "Overtime vs Attrition Rate"
    ws["A18"] = "Attrition Rate by Salary Band"
    ws["E18"] = "Attrition Rate by Tenure Band"
    ws["A28"] = "Estimated Attrition Trend (visual only)"
    for t in ["A8","E8","A18","E18","A28"]:
        ws[t].font = Font(bold=True, size=12)

    # --- Charts ---
    def add_bar_chart(sheet_name, cat_col, val_col, title, anchor):
        src = wb[sheet_name]
        chart = BarChart()
        chart.title = title
        chart.y_axis.title = "Attrition Rate"
        chart.x_axis.title = ""
        chart.legend = None

        # data range (exclude header)
        data = Reference(src, min_col=val_col, min_row=1, max_row=src.max_row)
        cats = Reference(src, min_col=cat_col, min_row=2, max_row=src.max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        chart.dLbls = DataLabelList()
        chart.dLbls.showVal = True

        ws.add_chart(chart, anchor)

    def add_line_chart(sheet_name, cat_col, val_col, title, anchor):
        src = wb[sheet_name]
        chart = LineChart()
        chart.title = title
        chart.y_axis.title = "Leavers"
        chart.x_axis.title = ""
        chart.legend = None

        data = Reference(src, min_col=val_col, min_row=1, max_row=src.max_row)
        cats = Reference(src, min_col=cat_col, min_row=2, max_row=src.max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        ws.add_chart(chart, anchor)

    # by_department: department_name, headcount, leavers, attrition_rate
    add_bar_chart("by_department", cat_col=1, val_col=4,
                  title="Department Attrition Rate", anchor="A9")

    # by_overtime: overtime, headcount, leavers, attrition_rate
    add_bar_chart("by_overtime", cat_col=1, val_col=4,
                  title="Overtime Attrition Rate", anchor="E9")

    # by_salary_band: band_name, headcount, leavers, attrition_rate
    add_bar_chart("by_salary_band", cat_col=1, val_col=4,
                  title="Salary Band Attrition Rate", anchor="A19")

    # by_tenure_band: tenure_band, headcount, leavers, attrition_rate
    add_bar_chart("by_tenure_band", cat_col=1, val_col=4,
                  title="Tenure Band Attrition Rate", anchor="E19")

    # trend_estimated: month_start_date, leavers
    add_line_chart("trend_estimated", cat_col=1, val_col=2,
                   title="Estimated Attrition Trend", anchor="A29")

    # Layout tweaks
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["E"].width = 18
    ws.column_dimensions["F"].width = 18
    ws.column_dimensions["G"].width = 18
    ws.column_dimensions["H"].width = 18

    for r in range(4, 40):
        ws.row_dimensions[r].height = 18
    ws.row_dimensions[5].height = 34
    ws.row_dimensions[6].height = 34

def main():
    # Validate CSVs exist
    missing = [f for f in CSV_FILES if not (EXPORT_DIR / f).exists()]
    if missing:
        raise SystemExit(f"Missing exports in {EXPORT_DIR}: {missing}")

    wb = ensure_workbook(XLSX_PATH)

    # Load each CSV into its own sheet (stable + easy to reference)
    for csv_name in CSV_FILES:
        df = pd.read_csv(EXPORT_DIR / csv_name)
        sheet_name = SHEET_MAP[csv_name]
        ws = get_or_create_sheet(wb, sheet_name)

        # Make numeric columns numeric when possible (helps Excel formatting)
        for c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="ignore")

        # Table names must be unique and start with letter
        table_name = f"tbl_{sheet_name}"
        write_df_to_sheet(ws, df, table_name=table_name)

        # Basic number formats for attrition_rate columns
        if "attrition_rate" in df.columns:
            # find column index
            col_idx = list(df.columns).index("attrition_rate") + 1
            for r in range(2, ws.max_row + 1):
                ws.cell(row=r, column=col_idx).number_format = "0.0%"

    build_dashboard(wb)

    wb.save(XLSX_PATH)
    print("Excel dashboard created/updated ✅")
    print("File:", XLSX_PATH)

if __name__ == "__main__":
    main()
