"""A tiny spreadsheet task for an agent, plus the answer key.

The agent gets a workbook with inputs filled in and must build a 3-year
revenue / profit projection and an NPV using formulas.

Layout (sheet "Model"):
    A2:B5   inputs   (base revenue, growth, operating margin, discount rate)
    B7:D7   headers  Year 1..3
    B8:D8   revenue            <- agent fills
    B9:D9   operating profit   <- agent fills
    B11     NPV of profit      <- agent fills
"""
from openpyxl import Workbook

INPUTS = {"B2": 1000.0, "B3": 0.10, "B4": 0.20, "B5": 0.08}
LABELS = {
    "A2": "Base revenue", "A3": "Annual growth", "A4": "Operating margin",
    "A5": "Discount rate", "A7": "Year", "A8": "Revenue",
    "A9": "Operating profit", "A11": "NPV of operating profit",
}
OUTPUT_REVENUE = ["B8", "C8", "D8"]
OUTPUT_PROFIT = ["B9", "C9", "D9"]
OUTPUT_NPV = "B11"
ALL_OUTPUTS = OUTPUT_REVENUE + OUTPUT_PROFIT + [OUTPUT_NPV]

PROMPT = (
    "Open the workbook. Using formulas that refer to the input cells, fill in: "
    "revenue for years 1-3 (row 8; year 1 is base revenue grown once), "
    "operating profit for years 1-3 (row 9; revenue times operating margin), "
    "and the NPV of the three profits discounted at the discount rate (B11; "
    "year 1 profit is discounted one period). Do not change the inputs."
)


def make_template(path, inputs=None):
    inputs = inputs or INPUTS
    wb = Workbook()
    ws = wb.active
    ws.title = "Model"
    for cell, text in LABELS.items():
        ws[cell] = text
    for cell, val in inputs.items():
        ws[cell] = val
    for col, y in zip("BCD", (1, 2, 3)):
        ws[f"{col}7"] = f"Year {y}"
    wb.save(path)


def expected(inputs=None):
    """Answer key computed independently of any spreadsheet."""
    i = inputs or INPUTS
    base, g, m, r = i["B2"], i["B3"], i["B4"], i["B5"]
    rev = [base * (1 + g) ** t for t in (1, 2, 3)]
    prof = [x * m for x in rev]
    npv = sum(p / (1 + r) ** t for p, t in zip(prof, (1, 2, 3)))
    return {"revenue": rev, "profit": prof, "npv": npv}


def wrong_npv_variants(inputs=None):
    """Common wrong methods, used by the tagger to name the failure."""
    i = inputs or INPUTS
    e = expected(i)
    r = i["B5"]
    prof = e["profit"]
    return {
        "ignored_discounting": sum(prof),
        "off_by_one_period": sum(p / (1 + r) ** (t - 1) for p, t in zip(prof, (1, 2, 3))),
        "discounted_revenue_not_profit": sum(x / (1 + r) ** t for x, t in zip(e["revenue"], (1, 2, 3))),
    }
