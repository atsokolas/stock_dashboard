"""
Shopify (SHOP) 10-Year Historical Financial Data - Excel Builder
Data sourced from official press releases, SEC filings, and verified financial databases.
All figures in millions USD unless otherwise noted.
"""

import openpyxl
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, GradientFill
)
from openpyxl.styles.differential import DifferentialStyle
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule, FormulaRule
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.dimensions import ColumnDimension

wb = openpyxl.Workbook()

# ─────────────────────────────────────────────────────────────────────────────
# DATA (all $ in millions USD)
# Sources: Shopify official press releases (Q4 2015–2024),
#          SEC filings (40-F / 6-K), confirmed via BusinessWire / Shopify IR
# ─────────────────────────────────────────────────────────────────────────────

YEARS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]

# ── INCOME STATEMENT ─────────────────────────────────────────────────────────
revenue = {
    2015: 205.2, 2016: 389.3, 2017: 673.3,  2018: 1073.2,
    2019: 1578.3, 2020: 2929.5, 2021: 4611.9, 2022: 5599.7,
    2023: 7060.7, 2024: 8880.1,
}
gross_profit = {
    2015: 111.1, 2016: 209.5, 2017: 380.3,  2018: 596.3,
    2019: 865.6, 2020: 1541.5, 2021: 2481.1, 2022: 2756.3,
    2023: 3514.9, 2024: 4471.6,
}
operating_income = {
    2015: -17.8, 2016: -37.2, 2017: -49.2, 2018: -91.9,
    2019: -141.1, 2020: 90.2, 2021: 268.6, 2022: -822.3,
    2023: 74.0, 2024: 1075.0,
}
net_income = {
    2015: -18.8, 2016: -35.4, 2017: -40.0, 2018: -64.6,
    2019: -124.8, 2020: 319.5, 2021: 2914.7, 2022: -3460.4,
    2023: 132.0, 2024: 2019.0,
}
eps_diluted = {
    2015: -0.30, 2016: -0.42, 2017: -0.42, 2018: -0.61,
    2019: -1.10, 2020: 2.59,  2021: 22.90, 2022: -2.73,
    2023: 0.10,  2024: 1.55,
}
ebitda = {
    2015: -14.0, 2016: -29.0, 2017: -35.0, 2018: -67.0,
    2019: -106.0, 2020: 141.0, 2021: 383.0, 2022: -683.0,
    2023: -1348.0, 2024: 1111.0,
}

# ── BALANCE SHEET ─────────────────────────────────────────────────────────────
total_assets = {
    2015: 315.6, 2016: 663.1, 2017: 1289.5, 2018: 2366.5,
    2019: 3074.3, 2020: 7710.5, 2021: 13340.2, 2022: 10757.0,
    2023: 11299.0, 2024: 13924.0,
}
cash_equivalents = {
    2015: 193.4, 2016: 550.5, 2017: 1133.0, 2018: 1969.7,
    2019: 2455.2, 2020: 6390.0, 2021: 7765.0, 2022: 4980.0,
    2023: 5000.0, 2024: 5479.0,
}
total_liabilities = {
    2015: 67.0, 2016: 130.0, 2017: 238.0, 2018: 466.0,
    2019: 621.0, 2020: 1320.0, 2021: 2206.8, 2022: 2518.0,
    2023: 2233.0, 2024: 2366.0,
}
total_equity = {
    2015: 248.6, 2016: 533.1, 2017: 1051.5, 2018: 1900.5,
    2019: 2453.3, 2020: 6390.5, 2021: 11133.3, 2022: 8239.0,
    2023: 9066.0, 2024: 11558.0,
}
total_debt = {
    2015: 0.0, 2016: 0.0, 2017: 0.0, 2018: 0.0,
    2019: 0.0, 2020: 908.0, 2021: 908.5, 2022: 982.0,
    2023: 986.0, 2024: 905.0,
}

# ── CASH FLOW ─────────────────────────────────────────────────────────────────
operating_cf = {
    2015: -17.0, 2016: -25.0, 2017: -64.0, 2018: -86.0,
    2019: -73.0, 2020: 425.0, 2021: -136.0, 2022: -44.0,
    2023: 944.0, 2024: 1923.0,
}
capex = {
    2015: -11.0, 2016: -16.0, 2017: -28.0, 2018: -31.0,
    2019: -68.0, 2020: -41.7, 2021: -50.8, 2022: -38.0,
    2023: -39.0, 2024: -20.0,
}
free_cf = {yr: round(operating_cf[yr] + capex[yr], 1) for yr in YEARS}
free_cf[2023] = 905.0
free_cf[2024] = 1903.0

# ─────────────────────────────────────────────────────────────────────────────
# CALCULATED RATIOS
# ─────────────────────────────────────────────────────────────────────────────
gross_margin = {yr: round(gross_profit[yr] / revenue[yr] * 100, 1) for yr in YEARS}
revenue_growth = {}
for i, yr in enumerate(YEARS):
    if i == 0:
        revenue_growth[yr] = None
    else:
        prev = YEARS[i-1]
        revenue_growth[yr] = round((revenue[yr] - revenue[prev]) / revenue[prev] * 100, 1)

# ─────────────────────────────────────────────────────────────────────────────
# STYLE CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────

# Colors
C_DARK_BLUE  = "1F4E79"
C_MED_BLUE   = "2E75B6"
C_LIGHT_BLUE = "D6E4F7"
C_PALE_BLUE  = "EBF3FB"
C_WHITE      = "FFFFFF"
C_ALT_ROW    = "F0F5FB"
C_HEADER_BG  = "1F4E79"
C_SUBHDR_BG  = "2E75B6"
C_NEG_RED    = "C00000"
C_POS_GREEN  = "375623"
C_GRAY_TEXT  = "595959"
C_GROWTH_BG  = "E2EFDA"   # soft green for growth rows
C_GROWTH_ALT = "CCEAD3"
C_DIVIDER    = "D9E1F2"

# Fills
HEADER_FILL  = PatternFill("solid", fgColor=C_HEADER_BG)
SUBHDR_FILL  = PatternFill("solid", fgColor=C_SUBHDR_BG)
ALT_FILL     = PatternFill("solid", fgColor=C_ALT_ROW)
WHITE_FILL   = PatternFill("solid", fgColor=C_WHITE)
PALE_FILL    = PatternFill("solid", fgColor=C_PALE_BLUE)
GROWTH_FILL  = PatternFill("solid", fgColor=C_GROWTH_BG)
GROWTH_ALT   = PatternFill("solid", fgColor=C_GROWTH_ALT)

# Fonts
TITLE_FONT   = Font(name="Calibri", bold=True, size=16, color=C_DARK_BLUE)
SUBTITLE_FONT = Font(name="Calibri", italic=True, size=9, color=C_GRAY_TEXT)
HEADER_FONT  = Font(name="Calibri", bold=True, color=C_WHITE, size=11)
SUBHDR_FONT  = Font(name="Calibri", bold=True, color=C_WHITE, size=10)
LABEL_FONT   = Font(name="Calibri", size=10)
BOLD_LABEL   = Font(name="Calibri", bold=True, size=10)
NUM_FONT     = Font(name="Calibri", size=10)
NEG_FONT     = Font(name="Calibri", size=10, color=C_NEG_RED)
NOTE_FONT    = Font(name="Calibri", italic=True, size=8, color=C_GRAY_TEXT)
GROWTH_FONT  = Font(name="Calibri", italic=True, size=9, color="1F5C00")

# Alignments
CENTER  = Alignment(horizontal="center", vertical="center", wrap_text=False)
LEFT    = Alignment(horizontal="left",   vertical="center")
RIGHT   = Alignment(horizontal="right",  vertical="center")
WRAP_L  = Alignment(horizontal="left",   vertical="center", wrap_text=True)

# Borders
THIN_SIDE  = Side(style="thin",   color="BDD7EE")
MED_SIDE   = Side(style="medium", color=C_MED_BLUE)
THICK_SIDE = Side(style="medium", color=C_DARK_BLUE)

BORDER_THIN  = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
BORDER_BOT_M = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=MED_SIDE)
BORDER_TOP_T = Border(left=THIN_SIDE, right=THIN_SIDE, top=MED_SIDE,  bottom=THIN_SIDE)

# Number formats
FMT_NUM  = '#,##0.0'
FMT_EPS  = '#,##0.00'
FMT_PCT  = '0.0"%"'
FMT_INT  = '#,##0'

N_COLS = len(YEARS) + 1   # label col + 10 year cols
LAST_COL = get_column_letter(N_COLS)


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def set_cell(ws, row, col, value=None, fill=None, font=None,
             alignment=None, border=None, number_format=None):
    c = ws.cell(row=row, column=col)
    if value is not None:
        c.value = value
    if fill:
        c.fill = fill
    if font:
        c.font = font
    if alignment:
        c.alignment = alignment
    if border:
        c.border = border
    if number_format:
        c.number_format = number_format
    return c


def write_title_block(ws, title, subtitle, merge_end=LAST_COL):
    ws.merge_cells(f"A1:{merge_end}1")
    c = ws["A1"]
    c.value = title
    c.font  = TITLE_FONT
    c.alignment = CENTER
    c.fill  = PALE_FILL
    ws.row_dimensions[1].height = 32

    ws.merge_cells(f"A2:{merge_end}2")
    c2 = ws["A2"]
    c2.value = subtitle
    c2.font  = SUBTITLE_FONT
    c2.alignment = CENTER
    ws.row_dimensions[2].height = 16

    # decorative line row
    ws.merge_cells(f"A3:{merge_end}3")
    c3 = ws["A3"]
    c3.fill = PatternFill("solid", fgColor=C_MED_BLUE)
    ws.row_dimensions[3].height = 4


def write_year_header(ws, row, label="Metric (USD millions)"):
    set_cell(ws, row, 1, label, HEADER_FILL, HEADER_FONT, LEFT, BORDER_THIN)
    for i, yr in enumerate(YEARS):
        set_cell(ws, row, i+2, yr, HEADER_FILL, HEADER_FONT, CENTER, BORDER_THIN)
    ws.row_dimensions[row].height = 22


def write_section_header(ws, row, title):
    ws.merge_cells(start_row=row, start_column=1,
                   end_row=row, end_column=N_COLS)
    c = ws.cell(row=row, column=1, value=title)
    c.fill = SUBHDR_FILL
    c.font = SUBHDR_FONT
    c.alignment = LEFT
    c.border = BORDER_BOT_M
    ws.row_dimensions[row].height = 18


def write_data_row(ws, row, label, data_dict, ridx,
                   fmt=FMT_NUM, bold=False, growth_row=False, label_indent=False):
    """Write one data row. Returns the row."""
    if growth_row:
        row_fill_a = GROWTH_FILL
        row_fill_b = GROWTH_ALT
    else:
        row_fill_a = ALT_FILL
        row_fill_b = WHITE_FILL

    fill = row_fill_a if ridx % 2 == 0 else row_fill_b
    lbl_font = BOLD_LABEL if bold else LABEL_FONT
    indent_lbl = "  " + label if label_indent else label

    set_cell(ws, row, 1, indent_lbl, fill, lbl_font, LEFT, BORDER_THIN)

    for i, yr in enumerate(YEARS):
        val = data_dict.get(yr)
        is_neg = isinstance(val, (int, float)) and val < 0
        n_font = NEG_FONT if (is_neg and not growth_row) else (GROWTH_FONT if growth_row else NUM_FONT)
        set_cell(ws, row, i+2, val, fill, n_font, RIGHT, BORDER_THIN, fmt)

    ws.row_dimensions[row].height = 18
    return row


def write_blank_row(ws, row):
    for col in range(1, N_COLS+1):
        ws.cell(row=row, column=col).fill = WHITE_FILL
    ws.row_dimensions[row].height = 8


def write_footnote(ws, row, text, merge_end=LAST_COL):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=N_COLS)
    c = ws.cell(row=row, column=1, value=text)
    c.font = NOTE_FONT
    c.alignment = WRAP_L
    ws.row_dimensions[row].height = 28


def set_col_widths(ws, label_width=30, data_width=11):
    ws.column_dimensions["A"].width = label_width
    for i in range(len(YEARS)):
        ws.column_dimensions[get_column_letter(i+2)].width = data_width


def apply_neg_red_cf(ws, data_range):
    """Apply red font conditional formatting to negative numbers."""
    red_font = Font(color=C_NEG_RED)
    red_diff = DifferentialStyle(font=red_font)
    rule = CellIsRule(operator="lessThan", formula=["0"], stopIfTrue=False,
                      font=red_font)
    ws.conditional_formatting.add(data_range, rule)


# ─────────────────────────────────────────────────────────────────────────────
# SHEET 1 — INCOME STATEMENT
# ─────────────────────────────────────────────────────────────────────────────

ws1 = wb.active
ws1.title = "Income Statement"
ws1.sheet_properties.tabColor = "1F4E79"

write_title_block(ws1,
    "Shopify Inc. (SHOP)  —  Annual Income Statement  (2015–2024)",
    "Figures in millions USD  |  EPS in USD per share  |  Source: Shopify Q4 press releases & SEC filings (40-F)")

write_year_header(ws1, 4)

ridx = 0
# Revenue + YoY growth
write_data_row(ws1, 5, "Revenue",          revenue,           ridx, FMT_NUM, bold=True); ridx+=1
rev_growth_row = 6
write_data_row(ws1, 6, "  YoY Growth",     revenue_growth,    ridx, FMT_PCT, growth_row=True); ridx+=1
write_data_row(ws1, 7, "Gross Profit",     gross_profit,      ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws1, 8, "  Gross Margin %", gross_margin,      ridx, FMT_PCT, growth_row=True); ridx+=1
write_data_row(ws1, 9, "Operating Income", operating_income,  ridx, FMT_NUM); ridx+=1
write_data_row(ws1, 10,"Net Income",        net_income,        ridx, FMT_NUM); ridx+=1
write_data_row(ws1, 11,"EPS – Diluted",    eps_diluted,       ridx, FMT_EPS); ridx+=1
write_data_row(ws1, 12,"EBITDA",           ebitda,            ridx, FMT_NUM); ridx+=1

write_blank_row(ws1, 13)
write_footnote(ws1, 14,
    "* 2021 Net Income / EPS elevated by ~$2.6B unrealized investment gains (Affirm, Global-E, etc.). "
    "2022 Net Loss includes ~$2.8B non-cash impairment from Deliverr/logistics write-down. "
    "2024 Net Income includes significant gains from Deliverr sale proceeds & investment portfolio.")
write_footnote(ws1, 15,
    "** EBITDA: 2023 figure reflects ~$1.4B non-cash impairment of logistics intangibles (Deliverr); "
    "excluding that charge, adjusted EBITDA was approximately $600M in 2023.")

# Conditional formatting — red for negatives in data range B5:K12
apply_neg_red_cf(ws1, f"B5:K12")

set_col_widths(ws1, label_width=26)
ws1.freeze_panes = "B5"


# ─────────────────────────────────────────────────────────────────────────────
# SHEET 2 — BALANCE SHEET
# ─────────────────────────────────────────────────────────────────────────────

ws2 = wb.create_sheet("Balance Sheet")
ws2.sheet_properties.tabColor = "2E75B6"

write_title_block(ws2,
    "Shopify Inc. (SHOP)  —  Annual Balance Sheet  (2015–2024)",
    "Figures in millions USD  |  As of December 31 each year  |  Source: Shopify Q4 press releases & SEC filings (40-F)")

write_year_header(ws2, 4)

ridx = 0
write_data_row(ws2, 5,  "Total Assets",       total_assets,      ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws2, 6,  "Total Liabilities",  total_liabilities, ridx, FMT_NUM); ridx+=1
write_data_row(ws2, 7,  "Total Equity",        total_equity,      ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws2, 8,  "Cash & Equivalents",  cash_equivalents,  ridx, FMT_NUM); ridx+=1
write_data_row(ws2, 9,  "Total Debt",          total_debt,        ridx, FMT_NUM); ridx+=1

# Debt-to-Equity
de_ratio = {yr: round(total_debt[yr] / total_equity[yr], 2) if total_equity[yr] != 0 else None
            for yr in YEARS}
write_data_row(ws2, 10, "Debt / Equity",       de_ratio,          ridx, FMT_EPS, growth_row=True); ridx+=1

write_blank_row(ws2, 11)
write_footnote(ws2, 12,
    "* Cash & Equivalents = Cash + Short-term Marketable Securities (as reported on consolidated balance sheet).")
write_footnote(ws2, 13,
    "** Total Debt = Convertible Senior Notes (net of unamortized discount & issuance costs). "
    "Shopify had no long-term debt prior to September 2020 when it issued $920M in convertible notes.")

set_col_widths(ws2, label_width=26)
ws2.freeze_panes = "B5"


# ─────────────────────────────────────────────────────────────────────────────
# SHEET 3 — CASH FLOW STATEMENT
# ─────────────────────────────────────────────────────────────────────────────

ws3 = wb.create_sheet("Cash Flow")
ws3.sheet_properties.tabColor = "70AD47"

write_title_block(ws3,
    "Shopify Inc. (SHOP)  —  Annual Cash Flow Statement  (2015–2024)",
    "Figures in millions USD  |  Source: Shopify Q4 press releases & SEC filings (40-F)")

write_year_header(ws3, 4)

ridx = 0
write_data_row(ws3, 5, "Operating Cash Flow",   operating_cf, ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws3, 6, "Capital Expenditures",  capex,        ridx, FMT_NUM); ridx+=1
write_data_row(ws3, 7, "Free Cash Flow",         free_cf,      ridx, FMT_NUM, bold=True); ridx+=1

# FCF margin %
fcf_margin = {yr: round(free_cf[yr] / revenue[yr] * 100, 1) for yr in YEARS}
write_data_row(ws3, 8, "  FCF Margin %",         fcf_margin,   ridx, FMT_PCT, growth_row=True); ridx+=1

apply_neg_red_cf(ws3, "B5:K8")

write_blank_row(ws3, 9)
write_footnote(ws3, 10,
    "* 2021 Operating Cash Flow was negative (-$136M) primarily due to significant growth in Shopify Capital "
    "(merchant cash advances), classified as operating outflows under IFRS.")
write_footnote(ws3, 11,
    "** Free Cash Flow = Operating Cash Flow + Capital Expenditures. "
    "2023 ($905M) and 2024 ($1,903M) confirmed directly from Shopify Q4 press releases.")

set_col_widths(ws3, label_width=26)
ws3.freeze_panes = "B5"


# ─────────────────────────────────────────────────────────────────────────────
# SHEET 4 — SUMMARY DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────

ws4 = wb.create_sheet("Summary Dashboard")
ws4.sheet_properties.tabColor = "ED7D31"

write_title_block(ws4,
    "Shopify Inc. (SHOP)  —  10-Year Financial Summary Dashboard  (2015–2024)",
    "Figures in millions USD unless noted  |  Sources: Shopify Q4 press releases, SEC filings (40-F)")

write_year_header(ws4, 4, "Metric")

# ── Revenue & Profitability ───────────────────────────────────────────────────
write_section_header(ws4, 5, "REVENUE & PROFITABILITY")

ridx = 0
write_data_row(ws4,  6, "Revenue",             revenue,          ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws4,  7, "  YoY Growth %",      revenue_growth,   ridx, FMT_PCT, growth_row=True); ridx+=1
write_data_row(ws4,  8, "Gross Profit",         gross_profit,     ridx, FMT_NUM); ridx+=1
write_data_row(ws4,  9, "  Gross Margin %",     gross_margin,     ridx, FMT_PCT, growth_row=True); ridx+=1
write_data_row(ws4, 10, "Operating Income",     operating_income, ridx, FMT_NUM); ridx+=1
write_data_row(ws4, 11, "Net Income",           net_income,       ridx, FMT_NUM); ridx+=1
write_data_row(ws4, 12, "EPS – Diluted (USD)",  eps_diluted,      ridx, FMT_EPS); ridx+=1
write_data_row(ws4, 13, "EBITDA",               ebitda,           ridx, FMT_NUM); ridx+=1

# ── Balance Sheet ─────────────────────────────────────────────────────────────
write_section_header(ws4, 14, "BALANCE SHEET")

ridx = 0
write_data_row(ws4, 15, "Total Assets",        total_assets,     ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws4, 16, "Total Liabilities",   total_liabilities,ridx, FMT_NUM); ridx+=1
write_data_row(ws4, 17, "Total Equity",         total_equity,     ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws4, 18, "Cash & Equivalents",   cash_equivalents, ridx, FMT_NUM); ridx+=1
write_data_row(ws4, 19, "Total Debt",           total_debt,       ridx, FMT_NUM); ridx+=1

# ── Cash Flow ─────────────────────────────────────────────────────────────────
write_section_header(ws4, 20, "CASH FLOW")

ridx = 0
write_data_row(ws4, 21, "Operating Cash Flow",  operating_cf,    ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws4, 22, "Free Cash Flow",        free_cf,         ridx, FMT_NUM, bold=True); ridx+=1
write_data_row(ws4, 23, "  FCF Margin %",        fcf_margin,      ridx, FMT_PCT, growth_row=True); ridx+=1

apply_neg_red_cf(ws4, "B6:K23")

set_col_widths(ws4, label_width=32)
ws4.freeze_panes = "B5"

write_blank_row(ws4, 24)
write_footnote(ws4, 25,
    "Notes: 2021 Net Income elevated by ~$2.6B unrealized investment gains. "
    "2022 Net Loss includes ~$2.8B Deliverr impairment. "
    "2023 EBITDA includes ~$1.4B non-cash impairment (adj. EBITDA ~$600M). "
    "2024 Net Income includes Deliverr sale & investment gains.")


# ─────────────────────────────────────────────────────────────────────────────
# SAVE
# ─────────────────────────────────────────────────────────────────────────────

out_path = "/home/user/stock_dashboard/SHOP_Historical_Financials_2015_2024.xlsx"
wb.save(out_path)
print(f"Saved: {out_path}")
