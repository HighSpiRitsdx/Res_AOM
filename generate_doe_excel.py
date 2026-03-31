from pathlib import Path
import sys

ROOT = Path(r"D:\Codex\workspace\reserve_AoM")
sys.path.insert(0, str(ROOT / ".vendor"))

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.properties import CalcProperties


OUTPUT_PATH = ROOT / "DOE_profit_attribution_template.xlsx"

CN = {
    "title": "DOE 三因素利润归因模板",
    "note": (
        "用法：在左侧 Input 区域输入情景与统计区间。主 DOE 只归因到死亡、重疾、退保三因素；"
        "memo 口径采用按月锁定的 P&L memo，因此在本产品设定下保费/年金通常为 0，"
        "事件对未来保费与年金的影响通过当月准备金释放进入 Reserve memo。"
    ),
    "input": "Input 区域",
    "assumptions": "产品假设",
    "selected_main": "Selected Interval 主 DOE",
    "selected_memo": "Selected Interval Memo",
    "ytd_main": "YTD 到统计终止月",
    "ytd_memo": "YTD Memo 到统计终止月",
    "detail": "月度明细（展示前 N 月）",
    "event_type": "事件类型",
    "event_month": "事件月份",
    "report_start": "统计起始月",
    "report_end": "统计终止月",
    "display_months": "展示月份数",
    "input_note": "说明",
    "event_note": "none 表示无事故；若有事件，则事件发生后本保单退出后续 DOE。",
    "annual_mort": "年死亡率",
    "annual_ci": "年重疾率",
    "annual_lapse": "年退保率",
    "annual_premium": "年度保费",
    "annual_annuity": "年金给付",
    "pay_term": "缴费年限",
    "cover_years": "保障期(年)",
    "annual_interest": "年折现率",
    "driver": "Driver",
    "interval_profit": "区间利润",
    "note_col": "备注",
    "memo_premium": "Premium memo",
    "memo_annuity": "Annuity memo",
    "memo_benefit": "Benefit memo",
    "memo_reserve": "Reserve memo",
    "memo_total": "Total",
    "death": "死亡",
    "ci": "重疾",
    "lapse": "退保",
    "total": "合计",
    "main_doe": "主 DOE",
    "memo_note": "本模板按月末事件假设建模，因此保费/年金 memo 为 0；未来影响通过准备金释放体现。",
    "month": "月份",
    "actual_state": "实际状态",
    "start_reserve": "月初单位准备金",
    "actual_end_reserve": "月末实际准备金",
    "mtd_death": "月度死亡",
    "mtd_ci": "月度重疾",
    "mtd_lapse": "月度退保",
    "mtd_total": "月度合计",
    "ytd_death": "累计死亡",
    "ytd_ci": "累计重疾",
    "ytd_lapse": "累计退保",
    "ytd_total": "累计合计",
    "survive": "survive",
    "inactive": "inactive",
    "none": "none",
}


def section_title(ws, cell, text):
    ws[cell] = text
    ws[cell].font = Font(size=13, bold=True, color="FFFFFF")
    ws[cell].fill = PatternFill("solid", fgColor="135D66")
    ws[cell].alignment = Alignment(horizontal="left", vertical="center")


def apply_range_style(ws, cell_range, *, fill=None, font=None, border=None, alignment=None):
    for row in ws[cell_range]:
        for cell in row:
            if fill is not None:
                cell.fill = fill
            if font is not None:
                cell.font = font
            if border is not None:
                cell.border = border
            if alignment is not None:
                cell.alignment = alignment


def sum_between(calc_col, start_ref, end_ref):
    return (
        f"=SUM(INDEX(Calc!${calc_col}$4:${calc_col}$723,{start_ref}):"
        f"INDEX(Calc!${calc_col}$4:${calc_col}$723,{end_ref}))"
    )


def ytd_index(calc_col, end_ref):
    return f"=INDEX(Calc!${calc_col}$4:${calc_col}$723,{end_ref})"


def ytd_sum(calc_col, end_ref):
    return f"=SUM(Calc!${calc_col}$4:INDEX(Calc!${calc_col}$4:${calc_col}$723,{end_ref}))"


def build_dashboard(wb):
    ws = wb.active
    ws.title = "Dashboard"

    thin = Side(style="thin", color="D8D1C4")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    fill_input = PatternFill("solid", fgColor="E7F1F2")
    fill_assumption = PatternFill("solid", fgColor="F5EBDD")
    fill_output = PatternFill("solid", fgColor="F8F6F1")
    fill_note = PatternFill("solid", fgColor="FFF4D8")
    fill_title = PatternFill("solid", fgColor="182126")

    ws.merge_cells("A1:P1")
    ws["A1"] = CN["title"]
    ws["A1"].font = Font(size=18, bold=True, color="FFFFFF")
    ws["A1"].fill = fill_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells("A2:P2")
    ws["A2"] = CN["note"]
    ws["A2"].fill = fill_note
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 44

    section_title(ws, "A4", CN["input"])
    ws.merge_cells("A4:C4")
    input_rows = [
        (5, CN["event_type"], CN["none"]),
        (6, CN["event_month"], ""),
        (7, CN["report_start"], 1),
        (8, CN["report_end"], 12),
        (9, CN["display_months"], 24),
        (10, CN["input_note"], CN["event_note"]),
    ]
    for row, label, value in input_rows:
        ws[f"A{row}"] = label
        ws[f"B{row}"] = value
    ws["B10"].alignment = Alignment(wrap_text=True)
    apply_range_style(ws, "A5:B10", fill=fill_input, border=border)

    section_title(ws, "D4", CN["assumptions"])
    ws.merge_cells("D4:F4")
    assumption_rows = [
        (5, CN["annual_mort"], 0.0005),
        (6, CN["annual_ci"], 0.0002),
        (7, CN["annual_lapse"], 0.1),
        (8, CN["annual_premium"], 1000),
        (9, CN["annual_annuity"], 100),
        (10, CN["pay_term"], 20),
        (11, CN["cover_years"], 60),
        (12, CN["annual_interest"], 0),
    ]
    for row, label, value in assumption_rows:
        ws[f"D{row}"] = label
        ws[f"E{row}"] = value
    apply_range_style(ws, "D5:E12", fill=fill_assumption, border=border)

    section_title(ws, "H4", CN["selected_main"])
    ws.merge_cells("H4:J4")
    ws["H5"] = CN["driver"]
    ws["I5"] = CN["interval_profit"]
    ws["J5"] = CN["note_col"]
    driver_rows = [
        (6, CN["death"], sum_between("AD", "$B$7", "$B$8")),
        (7, CN["ci"], sum_between("AE", "$B$7", "$B$8")),
        (8, CN["lapse"], sum_between("AF", "$B$7", "$B$8")),
        (9, CN["total"], "=SUM(I6:I8)"),
    ]
    for row, label, formula in driver_rows:
        ws[f"H{row}"] = label
        ws[f"I{row}"] = formula
        ws[f"J{row}"] = CN["main_doe"]
    apply_range_style(ws, "H5:J9", fill=fill_output, border=border)

    section_title(ws, "H11", CN["selected_memo"])
    ws.merge_cells("H11:M11")
    memo_headers = [CN["driver"], CN["memo_premium"], CN["memo_annuity"], CN["memo_benefit"], CN["memo_reserve"], CN["memo_total"]]
    for idx, label in enumerate(memo_headers, start=8):
        ws.cell(row=12, column=idx, value=label)
    selected_memo_rows = {
        13: (CN["death"], "AH", "AI", "AJ", "AK"),
        14: (CN["ci"], "AM", "AN", "AO", "AP"),
        15: (CN["lapse"], "AR", "AS", "AT", "AU"),
    }
    for row, (label, c1, c2, c3, c4) in selected_memo_rows.items():
        ws[f"H{row}"] = label
        ws[f"I{row}"] = sum_between(c1, "$B$7", "$B$8")
        ws[f"J{row}"] = sum_between(c2, "$B$7", "$B$8")
        ws[f"K{row}"] = sum_between(c3, "$B$7", "$B$8")
        ws[f"L{row}"] = sum_between(c4, "$B$7", "$B$8")
        ws[f"M{row}"] = f"=SUM(I{row}:L{row})"
    ws["H16"] = CN["total"]
    for col in "IJKLM":
        ws[f"{col}16"] = f"=SUM({col}13:{col}15)"
    apply_range_style(ws, "H12:M16", fill=fill_output, border=border)
    ws["H17"] = CN["memo_note"]
    ws.merge_cells("H17:M17")
    ws["H17"].alignment = Alignment(wrap_text=True)
    ws["H17"].fill = fill_note

    section_title(ws, "H19", CN["ytd_main"])
    ws.merge_cells("H19:J19")
    ws["H20"] = CN["driver"]
    ws["I20"] = CN["interval_profit"]
    ws["J20"] = CN["note_col"]
    ytd_rows = [
        (21, CN["death"], ytd_index("Y", "$B$8")),
        (22, CN["ci"], ytd_index("Z", "$B$8")),
        (23, CN["lapse"], ytd_index("AA", "$B$8")),
        (24, CN["total"], ytd_index("AB", "$B$8")),
    ]
    for row, label, formula in ytd_rows:
        ws[f"H{row}"] = label
        ws[f"I{row}"] = formula
        ws[f"J{row}"] = "YTD"
    apply_range_style(ws, "H20:J24", fill=fill_output, border=border)

    section_title(ws, "H26", CN["ytd_memo"])
    ws.merge_cells("H26:M26")
    for idx, label in enumerate(memo_headers, start=8):
        ws.cell(row=27, column=idx, value=label)
    ytd_memo_rows = {
        28: (CN["death"], "AH", "AI", "AJ", "AK"),
        29: (CN["ci"], "AM", "AN", "AO", "AP"),
        30: (CN["lapse"], "AR", "AS", "AT", "AU"),
    }
    for row, (label, c1, c2, c3, c4) in ytd_memo_rows.items():
        ws[f"H{row}"] = label
        ws[f"I{row}"] = ytd_sum(c1, "$B$8")
        ws[f"J{row}"] = ytd_sum(c2, "$B$8")
        ws[f"K{row}"] = ytd_sum(c3, "$B$8")
        ws[f"L{row}"] = ytd_sum(c4, "$B$8")
        ws[f"M{row}"] = f"=SUM(I{row}:L{row})"
    ws["H31"] = CN["total"]
    for col in "IJKLM":
        ws[f"{col}31"] = f"=SUM({col}28:{col}30)"
    apply_range_style(ws, "H27:M31", fill=fill_output, border=border)

    section_title(ws, "A33", CN["detail"])
    ws.merge_cells("A33:L33")
    detail_headers = [
        CN["month"],
        CN["actual_state"],
        CN["start_reserve"],
        CN["actual_end_reserve"],
        CN["mtd_death"],
        CN["mtd_ci"],
        CN["mtd_lapse"],
        CN["mtd_total"],
        CN["ytd_death"],
        CN["ytd_ci"],
        CN["ytd_lapse"],
        CN["ytd_total"],
    ]
    for idx, label in enumerate(detail_headers, start=1):
        ws.cell(row=34, column=idx, value=label)
    apply_range_style(ws, "A34:L34", fill=fill_output, border=border, font=Font(bold=True))

    first_detail_row = 35
    detail_rows = 36
    for offset in range(detail_rows):
        row = first_detail_row + offset
        display_index = offset + 1
        ws[f"A{row}"] = f"=IF({display_index}<=$B$9,{display_index},\"\")"
        for col, calc_col in {
            "B": "T",
            "C": "N",
            "D": "AY",
            "E": "U",
            "F": "V",
            "G": "W",
            "H": "X",
            "I": "Y",
            "J": "Z",
            "K": "AA",
            "L": "AB",
        }.items():
            ws[f"{col}{row}"] = (
                f'=IF($A{row}="","",INDEX(Calc!${calc_col}$4:${calc_col}$723,$A{row}))'
            )
    apply_range_style(ws, f"A{first_detail_row}:L{first_detail_row + detail_rows - 1}", border=border)

    ws["N4"] = "当前情景"
    ws["O4"] = '=IF(B5="none","无事故",CONCAT("第 ",B6," 月发生 ",B5))'
    ws["N5"] = "统计区间"
    ws["O5"] = '=CONCAT("第 ",B7," 月至第 ",B8," 月")'
    ws["N6"] = "模型说明"
    ws["O6"] = "事件发生后，月度 DOE 锁定，后续月份退出。"
    apply_range_style(ws, "N4:O6", fill=fill_output, border=border)

    for col, width in {
        "A": 12, "B": 16, "C": 16, "D": 16, "E": 13, "F": 13, "G": 13, "H": 13,
        "I": 13, "J": 13, "K": 13, "L": 13, "M": 13, "N": 12, "O": 32, "P": 12,
    }.items():
        ws.column_dimensions[col].width = width

    dv = DataValidation(type="list", formula1="=Lists!$A$1:$A$4", allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(ws["B5"])

    ws.freeze_panes = "A4"

    return ws


def build_calc_sheet(wb):
    ws = wb["Calc"]
    headers = [
        "Month", "PolicyYear", "MonthInYear", "MortMonthly", "CIMonthly", "LapseMonthly",
        "qDeath", "qCI", "qLapse", "qSurvive", "PremiumStart", "AnnuityStart", "Benefit",
        "ReserveStart", "ReserveEndSurvive", "Profit_S", "Profit_Death", "Profit_CI",
        "Profit_Lapse", "ActualState", "MTD_Death", "MTD_CI", "MTD_Lapse", "MTD_Total",
        "YTD_Death", "YTD_CI", "YTD_Lapse", "YTD_Total", "InInterval", "Sel_Death",
        "Sel_CI", "Sel_Lapse", "Sel_Total", "MemoPrem_Death", "MemoAnn_Death",
        "MemoBen_Death", "MemoRes_Death", "MemoTot_Death", "MemoPrem_CI", "MemoAnn_CI",
        "MemoBen_CI", "MemoRes_CI", "MemoTot_CI", "MemoPrem_Lapse", "MemoAnn_Lapse",
        "MemoBen_Lapse", "MemoRes_Lapse", "MemoTot_Lapse", "ActualProfit",
        "ExpectedProfit", "ActualEndReserve",
    ]
    for idx, label in enumerate(headers, start=1):
        ws.cell(row=3, column=idx, value=label)
    apply_range_style(
        ws,
        "A3:AY3",
        fill=PatternFill("solid", fgColor="182126"),
        font=Font(color="FFFFFF", bold=True),
        alignment=Alignment(horizontal="center"),
    )

    start_row = 4
    end_row = 723
    last_month = 720

    for row in range(start_row, end_row + 1):
        month_num = row - 3
        next_row = row + 1
        ws[f"A{row}"] = month_num
        ws[f"B{row}"] = f"=INT((A{row}-1)/12)+1"
        ws[f"C{row}"] = f"=MOD(A{row}-1,12)+1"
        ws[f"D{row}"] = f'=IF(B{row}<=Dashboard!$E$11,1-(1-Dashboard!$E$5)^(1/12),0)'
        ws[f"E{row}"] = f'=IF(B{row}<=Dashboard!$E$11,1-(1-Dashboard!$E$6)^(1/12),0)'
        ws[f"F{row}"] = f'=IF(B{row}<=Dashboard!$E$11,1-(1-Dashboard!$E$7)^(1/12),0)'
        ws[f"G{row}"] = f"=D{row}*(1-0.5*(E{row}+F{row})+(E{row}*F{row})/3)"
        ws[f"H{row}"] = f"=E{row}*(1-0.5*(D{row}+F{row})+(D{row}*F{row})/3)"
        ws[f"I{row}"] = f"=F{row}*(1-0.5*(D{row}+E{row})+(D{row}*E{row})/3)"
        ws[f"J{row}"] = f"=1-G{row}-H{row}-I{row}"
        ws[f"K{row}"] = f'=IF(AND(C{row}=1,B{row}<=Dashboard!$E$10),Dashboard!$E$8,0)'
        ws[f"L{row}"] = f'=IF(AND(C{row}=1,B{row}>1,B{row}<=Dashboard!$E$11),Dashboard!$E$9,0)'
        ws[f"M{row}"] = f"=MIN(B{row},Dashboard!$E$10)*Dashboard!$E$8"
        ws[f"O{row}"] = "0" if month_num == last_month else f"=N{next_row}"
        ws[f"N{row}"] = (
            f"=((J{row}*O{row})+(G{row}*M{row})+(H{row}*M{row})+(I{row}*M{row}))"
            f"/((1+Dashboard!$E$12)^(1/12))-K{row}+L{row}"
        )
        ws[f"P{row}"] = f"=N{row}+K{row}-L{row}-0-O{row}"
        ws[f"Q{row}"] = f"=N{row}+K{row}-L{row}-M{row}-0"
        ws[f"R{row}"] = f"=N{row}+K{row}-L{row}-M{row}-0"
        ws[f"S{row}"] = f"=N{row}+K{row}-L{row}-M{row}-0"
        ws[f"T{row}"] = (
            f'=IF(OR(Dashboard!$B$5="none",Dashboard!$B$6="",A{row}<Dashboard!$B$6),"survive",'
            f'IF(A{row}=Dashboard!$B$6,Dashboard!$B$5,"inactive"))'
        )
        ws[f"U{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="death"))-G{row})*(Q{row}-P{row}))'
        ws[f"V{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="ci"))-H{row})*(R{row}-P{row}))'
        ws[f"W{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="lapse"))-I{row})*(S{row}-P{row}))'
        ws[f"X{row}"] = f"=U{row}+V{row}+W{row}"
        if row == start_row:
            ws[f"Y{row}"] = f"=U{row}"
            ws[f"Z{row}"] = f"=V{row}"
            ws[f"AA{row}"] = f"=W{row}"
            ws[f"AB{row}"] = f"=X{row}"
        else:
            ws[f"Y{row}"] = f"=Y{row-1}+U{row}"
            ws[f"Z{row}"] = f"=Z{row-1}+V{row}"
            ws[f"AA{row}"] = f"=AA{row-1}+W{row}"
            ws[f"AB{row}"] = f"=AB{row-1}+X{row}"
        ws[f"AC{row}"] = f"=IF(AND(A{row}>=Dashboard!$B$7,A{row}<=Dashboard!$B$8),1,0)"
        ws[f"AD{row}"] = f"=AC{row}*U{row}"
        ws[f"AE{row}"] = f"=AC{row}*V{row}"
        ws[f"AF{row}"] = f"=AC{row}*W{row}"
        ws[f"AG{row}"] = f"=AC{row}*X{row}"
        ws[f"AH{row}"] = "0"
        ws[f"AI{row}"] = "0"
        ws[f"AJ{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="death"))-G{row})*(0-M{row}))'
        ws[f"AK{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="death"))-G{row})*(O{row}-0))'
        ws[f"AL{row}"] = f"=SUM(AH{row}:AK{row})"
        ws[f"AM{row}"] = "0"
        ws[f"AN{row}"] = "0"
        ws[f"AO{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="ci"))-H{row})*(0-M{row}))'
        ws[f"AP{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="ci"))-H{row})*(O{row}-0))'
        ws[f"AQ{row}"] = f"=SUM(AM{row}:AP{row})"
        ws[f"AR{row}"] = "0"
        ws[f"AS{row}"] = "0"
        ws[f"AT{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="lapse"))-I{row})*(0-M{row}))'
        ws[f"AU{row}"] = f'=IF(T{row}="inactive",0,((--(T{row}="lapse"))-I{row})*(O{row}-0))'
        ws[f"AV{row}"] = f"=SUM(AR{row}:AU{row})"
        ws[f"AW{row}"] = (
            f'=IF(T{row}="inactive",0,IF(T{row}="survive",P{row},'
            f'IF(T{row}="death",Q{row},IF(T{row}="ci",R{row},S{row}))))'
        )
        ws[f"AX{row}"] = f"=(J{row}*P{row})+(G{row}*Q{row})+(H{row}*R{row})+(I{row}*S{row})"
        ws[f"AY{row}"] = f'=IF(T{row}="inactive",0,IF(T{row}="survive",O{row},0))'

    for col in range(1, 52):
        ws.column_dimensions[get_column_letter(col)].width = 13
    ws.freeze_panes = "A4"
    return ws


def build_lists_sheet(wb):
    ws = wb["Lists"]
    ws["A1"] = "none"
    ws["A2"] = "death"
    ws["A3"] = "ci"
    ws["A4"] = "lapse"
    ws.sheet_state = "hidden"
    return ws


def add_charts(dashboard):
    line = LineChart()
    line.title = "累计 DOE（前 N 月）"
    line.y_axis.title = "累计利润"
    line.x_axis.title = "月份"
    data = Reference(dashboard, min_col=9, max_col=12, min_row=34, max_row=34 + 36)
    cats = Reference(dashboard, min_col=1, min_row=35, max_row=35 + 35)
    line.add_data(data, titles_from_data=True)
    line.set_categories(cats)
    line.height = 8
    line.width = 14
    line.anchor = "N9"
    dashboard.add_chart(line)

    bar = BarChart()
    bar.type = "col"
    bar.style = 10
    bar.title = "Selected Interval 主 DOE"
    bar.y_axis.title = "区间利润"
    bar.x_axis.title = "Driver"
    data_bar = Reference(dashboard, min_col=9, max_col=9, min_row=5, max_row=8)
    cats_bar = Reference(dashboard, min_col=8, min_row=6, max_row=8)
    bar.add_data(data_bar, titles_from_data=True)
    bar.set_categories(cats_bar)
    bar.height = 8
    bar.width = 10
    bar.anchor = "N24"
    dashboard.add_chart(bar)


def main():
    wb = Workbook()
    wb.calculation = CalcProperties(calcMode="auto", fullCalcOnLoad=True, forceFullCalc=True)
    wb.active.title = "Dashboard"
    wb.create_sheet("Calc")
    wb.create_sheet("Lists")
    dashboard = build_dashboard(wb)
    build_calc_sheet(wb)
    build_lists_sheet(wb)
    add_charts(dashboard)
    wb.save(OUTPUT_PATH)
    print(f"Created workbook: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
