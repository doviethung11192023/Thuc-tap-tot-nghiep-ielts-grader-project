"""Excel scoresheet renderer for blind rater evaluations (Round 1 & Round 2).

Creates formatted .xlsx sheets with 1-5 integer validation on the 6 rating criteria
(difficulty omitted), X/Y/Z dropdown on best_in_scenario (row X), frozen headers,
and grey fill on practice rows.
"""
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

COLUMNS = [
    "scenario_no", "label", "relevance", "personalization", "progression",
    "completeness", "feasibility", "goal_alignment", "best_in_scenario", "note",
]
SCORE_COLS = ["C", "D", "E", "F", "G", "H"]
PRACTICE_FILL = PatternFill(start_color="E5E7EB", end_color="E5E7EB", fill_type="solid")
HEADER_FILL = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)


def render_scoresheet_xlsx(entries: list[dict[str, Any]], out_path: str) -> None:
    """Write scoresheet workbook with one row per (scenario_no, X/Y/Z) tuple."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Scoresheet"
    ws.append(COLUMNS)
    for col_idx in range(1, len(COLUMNS) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
    ws.freeze_panes = "A2"

    dv_score = DataValidation(type="whole", operator="between", formula1=1, formula2=5, allow_blank=True)
    dv_score.errorTitle = "Giá trị không hợp lệ"
    dv_score.error = "Chỉ nhập số nguyên từ 1 đến 5."
    ws.add_data_validation(dv_score)

    dv_best = DataValidation(type="list", formula1='"X,Y,Z"', allow_blank=True)
    dv_best.errorTitle = "Giá trị không hợp lệ"
    dv_best.error = "Chỉ chọn X, Y hoặc Z."
    ws.add_data_validation(dv_best)

    row_idx = 2
    for e in entries:
        is_prac = bool(e["scenario"]["spec"]["is_practice"])
        for lbl in ("X", "Y", "Z"):
            ws.append([e["scenario_no"], lbl] + [None] * 8)
            for col in SCORE_COLS:
                dv_score.add(f"{col}{row_idx}")
            if lbl == "X":
                dv_best.add(f"I{row_idx}")
            if is_prac:
                for col_idx in range(1, len(COLUMNS) + 1):
                    ws.cell(row=row_idx, column=col_idx).fill = PRACTICE_FILL
            row_idx += 1

    widths = {"A": 13, "B": 8, "C": 12, "D": 16, "E": 13, "F": 14, "G": 12, "H": 15, "I": 18, "J": 36}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    wb.save(out_path)
