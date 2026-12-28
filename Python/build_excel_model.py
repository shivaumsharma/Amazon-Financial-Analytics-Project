"""Write excel/amazon_projection_model.xlsx. Every result cell is a live Excel formula."""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

BASE_DIR = Path(__file__).resolve().parent.parent
YEARS = [2020, 2021, 2022, 2023, 2024]
PROJECTED = [2025, 2026, 2027]
SEGMENTS = [("North America", "North_America"), ("International", "International"), ("AWS", "AWS")]

# Amazon Q4 2025 earnings release, twelve months ended December 31, 2025, USD millions
ACTUAL_2025 = {"North America": (426305, 29619), "International": (161894, 4750), "AWS": (128725, 45606)}

MONEY, PERCENT, POINTS = "$#,##0;($#,##0);-", "0.0%;(0.0%);-", '0.0" pts";(0.0" pts");-'
INPUT, FORMULA, LINK = Font(name="Arial", size=10, color="0000FF"), Font(name="Arial", size=10), Font(name="Arial", size=10, color="008000")
BOLD, WHITE = Font(name="Arial", size=10, bold=True), Font(name="Arial", size=10, bold=True, color="FFFFFF")
NOTE = Font(name="Arial", size=9, italic=True, color="666666")
HEADER, KEY = PatternFill("solid", fgColor="1F3A5F"), PatternFill("solid", fgColor="FFFF00")
TOP = Border(top=Side(style="thin"))


def put(ws, ref, value, font=FORMULA, fmt=None, fill=None):
    cell = ws[ref]
    cell.value, cell.font = value, font
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    return cell


def header(ws, row, labels):
    for offset, label in enumerate(labels):
        cell = put(ws, f"{chr(65 + offset)}{row}", label, WHITE, fill=HEADER)
        cell.alignment = Alignment(horizontal="left" if offset == 0 else "right", wrap_text=True)


def title(ws, text, note):
    put(ws, "A1", text, Font(name="Arial", size=14, bold=True))
    put(ws, "A2", note, NOTE)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 38
    for letter in "BCDEFGHI":
        ws.column_dimensions[letter].width = 16


def history_sheet(wb, annual):
    ws = wb.create_sheet("History")
    title(ws, "Segment history ($ millions)",
          "Source: Amazon Q4 earnings releases, 2020 to 2024 (data/SOURCES.md). Blue cells are inputs.")
    header(ws, 4, ["Revenue"] + [str(y) for y in YEARS])
    header(ws, 10, ["Operating income"] + [str(y) for y in YEARS])
    header(ws, 16, ["Operating margin"] + [str(y) for y in YEARS])
    header(ws, 22, ["Revenue growth"] + [str(y) for y in YEARS])
    header(ws, 28, ["Extra profit per extra $ of sales"] + [str(y) for y in YEARS])
    header(ws, 33, ["Share of 2024 total", "Revenue", "Op. income"])
    for i, (name, key) in enumerate(SEGMENTS):
        for base in (5, 11, 17, 23, 29, 34):
            put(ws, f"A{base + i}", name)
        for j, year in enumerate(YEARS):
            col, prev = "BCDEF"[j], "ABCDE"[j]
            put(ws, f"{col}{5 + i}", int(annual.loc[year, f"{key}_Revenue"]), INPUT, MONEY)
            put(ws, f"{col}{11 + i}", int(annual.loc[year, f"{key}_Operating_Income"]), INPUT, MONEY)
            put(ws, f"{col}{17 + i}", f"={col}{11 + i}/{col}{5 + i}", fmt=PERCENT)
            if j:
                put(ws, f"{col}{23 + i}", f"={col}{5 + i}/{prev}{5 + i}-1", fmt=PERCENT)
                put(ws, f"{col}{29 + i}",
                    f"=IF({col}{5 + i}={prev}{5 + i},0,({col}{11 + i}-{prev}{11 + i})/({col}{5 + i}-{prev}{5 + i}))",
                    fmt='$0.00;($0.00);-')
        put(ws, f"B{34 + i}", f"=F{5 + i}/F$8", fmt=PERCENT)
        put(ws, f"C{34 + i}", f"=F{11 + i}/F$14", fmt=PERCENT)
    for row, text in ((8, "Total"), (14, "Total"), (20, "Total"), (26, "Total")):
        put(ws, f"A{row}", text, BOLD)
    for j in range(len(YEARS)):
        col, prev = "BCDEF"[j], "ABCDE"[j]
        put(ws, f"{col}8", f"=SUM({col}5:{col}7)", BOLD, MONEY).border = TOP
        put(ws, f"{col}14", f"=SUM({col}11:{col}13)", BOLD, MONEY).border = TOP
        put(ws, f"{col}20", f"={col}14/{col}8", BOLD, PERCENT).border = TOP
        if j:
            put(ws, f"{col}26", f"={col}8/{prev}8-1", BOLD, PERCENT).border = TOP
    ws.freeze_panes = "B5"


def assumptions_sheet(wb):
    ws = wb.create_sheet("Assumptions")
    title(ws, "Assumptions", "Change the yellow cells. Everything else follows from the History sheet.")
    put(ws, "A4", "Scenario (Bear, Base or Bull)", BOLD)
    put(ws, "B4", "Base", INPUT, fill=KEY)
    choice = DataValidation(type="list", formula1='"Bear,Base,Bull"', allow_blank=False)
    choice.error, choice.showErrorMessage = "Choose Bear, Base or Bull", True
    ws.add_data_validation(choice)
    choice.add("B4")

    header(ws, 6, ["Change against Base", "Bear", "Base", "Bull", "In use"])
    for row, label, values in ((7, "Growth, points a year", (-0.03, 0, 0.03)),
                               (8, "Operating margin, points", (-0.02, 0, 0.02))):
        put(ws, f"A{row}", label)
        for col, value in zip("BCD", values):
            put(ws, f"{col}{row}", value, INPUT, "0.0%;-0.0%;0.0%", KEY)
        put(ws, f"E{row}", f"=INDEX(B{row}:D{row},MATCH($B$4,$B$6:$D$6,0))", fmt="0.0%;-0.0%;0.0%")
    put(ws, "F7", "My own choice of range, not a company forecast.", NOTE)

    header(ws, 11, ["Base case, from history", "Growth", "Margin"])
    header(ws, 17, ["In use after scenario", "Growth", "Margin"])
    for i, (name, _) in enumerate(SEGMENTS):
        put(ws, f"A{12 + i}", name)
        put(ws, f"A{18 + i}", name)
        put(ws, f"B{12 + i}", f"=(History!F{5 + i}/History!D{5 + i})^(1/2)-1", LINK, PERCENT)
        put(ws, f"C{12 + i}", f"=History!F{17 + i}", LINK, PERCENT)
        put(ws, f"B{18 + i}", f"=B{12 + i}+$E$7", fmt=PERCENT)
        put(ws, f"C{18 + i}", f"=C{12 + i}+$E$8", fmt=PERCENT)
    put(ws, "D12", "Growth: yearly average from 2022 to 2024. Margin: 2024, held flat.", NOTE)


def projection_sheet(wb):
    ws = wb.create_sheet("Projection")
    title(ws, "Three-year projection ($ millions)", "Starts from 2024 actuals and uses the scenario on the Assumptions sheet.")
    put(ws, "D1", '="Scenario: "&Assumptions!B4', BOLD)
    labels = ["2024 actual"] + [f"{y} projected" for y in PROJECTED]
    header(ws, 4, ["Revenue"] + labels)
    header(ws, 10, ["Operating income"] + labels)
    header(ws, 16, ["Operating margin"] + labels)
    header(ws, 22, ["Key results"] + labels)
    for i, (name, _) in enumerate(SEGMENTS):
        for base in (5, 11, 17):
            put(ws, f"A{base + i}", name)
        put(ws, f"B{5 + i}", f"=History!F{5 + i}", LINK, MONEY)
        put(ws, f"B{11 + i}", f"=History!F{11 + i}", LINK, MONEY)
        for prev, col in zip("BCD", "CDE"):
            put(ws, f"{col}{5 + i}", f"={prev}{5 + i}*(1+Assumptions!$B{18 + i})", fmt=MONEY)
            put(ws, f"{col}{11 + i}", f"={col}{5 + i}*Assumptions!$C{18 + i}", fmt=MONEY)
        for col in "BCDE":
            put(ws, f"{col}{17 + i}", f"={col}{11 + i}/{col}{5 + i}", fmt=PERCENT)
    for row in (8, 14, 20):
        put(ws, f"A{row}", "Total", BOLD)
    put(ws, "A23", "Total revenue growth")
    put(ws, "A24", "AWS share of revenue")
    put(ws, "A25", "AWS share of operating income")
    for col in "BCDE":
        put(ws, f"{col}8", f"=SUM({col}5:{col}7)", BOLD, MONEY).border = TOP
        put(ws, f"{col}14", f"=SUM({col}11:{col}13)", BOLD, MONEY).border = TOP
        put(ws, f"{col}20", f"={col}14/{col}8", BOLD, PERCENT).border = TOP
        put(ws, f"{col}24", f"={col}7/{col}8", fmt=PERCENT)
        put(ws, f"{col}25", f"={col}13/{col}14", fmt=PERCENT)
    put(ws, "B23", "=History!F26", LINK, PERCENT)
    for prev, col in zip("BCD", "CDE"):
        put(ws, f"{col}23", f"={col}8/{prev}8-1", fmt=PERCENT)
    ws.freeze_panes = "B5"


def sensitivity_sheet(wb):
    ws = wb.create_sheet("Sensitivity")
    title(ws, "2027 total operating margin: AWS growth against AWS margin",
          "North America and International stay on the chosen scenario. Every cell is a formula.")
    put(ws, "A4", "Step between growth columns", BOLD)
    put(ws, "B4", 0.03, INPUT, "0.0%", KEY)
    put(ws, "A5", "Step between margin rows", BOLD)
    put(ws, "B5", 0.03, INPUT, "0.0%", KEY)
    for top, label in ((7, "Total operating margin, 2027"), (16, "Total operating income, 2027 ($ millions)")):
        put(ws, f"A{top}", label, WHITE, fill=HEADER)
        put(ws, f"B{top}", "AWS growth a year", WHITE, fill=HEADER)
        for col in "CDEF":
            ws[f"{col}{top}"].fill = HEADER
        put(ws, f"A{top + 1}", "AWS operating margin", BOLD)
        for j, col in enumerate("BCDEF"):
            put(ws, f"{col}{top + 1}", f"=Assumptions!$B$20+({j - 2})*$B$4", BOLD, PERCENT)
        for i in range(5):
            row = top + 2 + i
            put(ws, f"A{row}", f"=Assumptions!$C$20+({i - 2})*$B$5", BOLD, PERCENT).alignment = Alignment(horizontal="right")
            for col in "BCDEF":
                aws = f"Projection!$B$7*(1+{col}${top + 1})^3"
                income = f"(Projection!$E$11+Projection!$E$12+{aws}*$A{row})"
                formula = f"={income}/(Projection!$E$5+Projection!$E$6+{aws})" if top == 7 else f"={income}"
                put(ws, f"{col}{row}", formula, fmt=PERCENT if top == 7 else MONEY)
    for ref in ("D11", "D20"):
        ws[ref].font = BOLD
        ws[ref].border = Border(*(Side(style="medium"),) * 4)
    put(ws, "A24", "The boxed middle cell equals the Projection sheet.", NOTE)


def check_sheet(wb):
    ws = wb.create_sheet("Check vs 2025")
    title(ws, "First projected year against what Amazon reported ($ millions)",
          "Actuals: Amazon Q4 2025 earnings release. They are not used anywhere else in the model.")
    header(ws, 4, ["Revenue", "Projected", "Reported", "Error"])
    header(ws, 10, ["Operating income", "Projected", "Reported", "Error"])
    header(ws, 16, ["Operating margin", "Projected", "Reported", "Error, points"])
    for i, (name, _) in enumerate(SEGMENTS):
        for base in (5, 11, 17):
            put(ws, f"A{base + i}", name)
        put(ws, f"B{5 + i}", f"=Projection!C{5 + i}", LINK, MONEY)
        put(ws, f"B{11 + i}", f"=Projection!C{11 + i}", LINK, MONEY)
        put(ws, f"C{5 + i}", ACTUAL_2025[name][0], INPUT, MONEY)
        put(ws, f"C{11 + i}", ACTUAL_2025[name][1], INPUT, MONEY)
    for row in (8, 14, 20):
        put(ws, f"A{row}", "Total", BOLD)
    for col in "BC":
        put(ws, f"{col}8", f"=SUM({col}5:{col}7)", BOLD, MONEY).border = TOP
        put(ws, f"{col}14", f"=SUM({col}11:{col}13)", BOLD, MONEY).border = TOP
        for i in range(4):
            put(ws, f"{col}{17 + i}", f"={col}{11 + i}/{col}{5 + i}", fmt=PERCENT)
    for i in range(4):
        put(ws, f"D{5 + i}", f"=B{5 + i}/C{5 + i}-1", fmt=PERCENT)
        put(ws, f"D{11 + i}", f"=B{11 + i}/C{11 + i}-1", fmt=PERCENT)
        put(ws, f"D{17 + i}", f"=(B{17 + i}-C{17 + i})*100", fmt=POINTS)
    header(ws, 23, ["Model checks", "Result"])
    checks = [
        ("Segments add up to reported 2024 revenue", "=IF(History!F8=637959,\"OK\",\"CHECK\")"),
        ("Segments add up to reported 2024 operating income", "=IF(History!F14=68593,\"OK\",\"CHECK\")"),
        ("Sensitivity middle cell equals the projection", "=IF(ABS(Sensitivity!D11-Projection!E20)<0.000001,\"OK\",\"CHECK\")"),
    ]
    for i, (label, formula) in enumerate(checks):
        put(ws, f"A{24 + i}", label)
        put(ws, f"B{24 + i}", formula, BOLD)
    ws.conditional_formatting.add("B24:B26", FormulaRule(formula=['B24="CHECK"'], font=Font(color="C00000", bold=True)))
    ws.column_dimensions["A"].width = 48


def guide_sheet(wb):
    ws = wb.active
    ws.title = "Guide"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 100
    lines = [
        ("Amazon segment projection, 2025 to 2027", Font(name="Arial", size=14, bold=True)),
        ("How to use it", BOLD),
        ("1. Pick Bear, Base or Bull in Assumptions, cell B4. The whole workbook updates.", FORMULA),
        ("2. Read the result in Projection.", FORMULA),
        ("3. Sensitivity shows how AWS growth and AWS margin move the total operating margin.", FORMULA),
        ("4. Check vs 2025 compares the first projected year with the reported result.", FORMULA),
        ("Colours", BOLD),
        ("Blue text is an input. Black is a formula. Green is a link to another sheet. Yellow cells are yours to change.", FORMULA),
        ("Limits", BOLD),
        ("Growth and margin stay flat each year. The model has no tax, interest or currency effects.", FORMULA),
        ("The Bear and Bull ranges are my own choice. This is a learning model, not investment advice.", FORMULA),
    ]
    for row, (text, font) in enumerate(lines, start=1):
        put(ws, f"A{row}", text, font).alignment = Alignment(wrap_text=True)


def build(path):
    quarterly = pd.read_csv(BASE_DIR / "data" / "amazon_quarterly.csv")
    annual = quarterly.groupby("Year").sum(numeric_only=True)
    wb = Workbook()
    guide_sheet(wb)
    history_sheet(wb, annual)
    assumptions_sheet(wb)
    projection_sheet(wb)
    sensitivity_sheet(wb)
    check_sheet(wb)
    for ws in wb:
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    path.parent.mkdir(exist_ok=True)
    wb.save(path)


if __name__ == "__main__":
    target = BASE_DIR / "excel" / "amazon_projection_model.xlsx"
    build(target)
    print(f"Wrote {target}. Open and save it once in Excel to store the calculated values.")
