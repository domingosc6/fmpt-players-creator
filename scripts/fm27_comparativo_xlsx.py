"""The Comparativo block of one country as a formatted .xlsx, for a big append.

fm27_comparativo_reqs.py copies the Country / Team / League / Editor File colours
of every appended row one request at a time (a copyPaste from an existing row with
the same value, or a repeatCell with the club's kit colours). For a few hundred
rows that is a few hundred requests. This writes the block once, values AND those
formats, into an .xlsx: uploaded to Drive (it converts to a Google sheet with the
formats kept) and copied into the Comparativo as a temp tab, the whole block then
goes in with one paste of values and one paste of formats.

    py -X utf8 scripts/fm27_comparativo_xlsx.py <Country> work/players_fmt_GJ.json

Inputs, all in work/: app.tsv and fmt_ops.json (fm27_comparativo_rows.py), and the
G:J formats of the Players tab as a spreadsheets.get answer with grid data
(fields sheets.data.rowData.values.userEnteredFormat.backgroundColor and
...textFormat, range Players!G1:J<last row>). Writes work/<country>_block.xlsx:
the block's B..L values from row 1, formats on G..J. Needs openpyxl.

Then, with the temp tab's sheetId T, the block's first row index S (0-based, the
last filled row) and N rows, the requests are: appendDimension; copyPaste the last
row's format A:L over the block; copyPaste T!B1:L<N> values -> block B:L; copyPaste
T!G1:J<N> formats -> block G:J; setBasicFilter A1:L<S+N>; deleteSheet T.
"""
import json
import os
import sys
from collections import Counter

import openpyxl
from openpyxl.styles import Font, PatternFill

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
country = sys.argv[1]
fmt_path = os.path.abspath(sys.argv[2])
os.chdir(os.path.join(ROOT, "work"))

app = [l.split("\t") for l in open("app.tsv", encoding="utf-8").read().splitlines() if l.strip()]
ops = json.load(open("fmt_ops.json"))
rows = json.load(open(fmt_path, encoding="utf-8"))["content"]["sheets"][0]["data"][0]["rowData"]
N = S0 = None
N = len(app)
# the block's first sheet row index, as fmt_ops numbers it
starts = [o[3] for o in ops if o[0] == "cp"] + [o[1] for o in ops if o[0] == "kit"]
S0 = min(starts) if starts else 0


def src_fmt(row, col):
    """Format of sheet row index `row`, column index `col` (6..9) from the dump."""
    vals = (rows[row].get("values") or []) if row < len(rows) else []
    c = vals[col - 6] if col - 6 < len(vals) else {}
    return (c or {}).get("userEnteredFormat") or {}


def hexrgb(c):
    if c is None:
        return None
    return "FF%02X%02X%02X" % tuple(round(255 * float(c.get(k, 0))) for k in ("red", "green", "blue"))


fmt = {}                                     # (block row i, col) -> format dict
for c in (6, 7, 8, 9):
    cps = [o for o in ops if o[0] == "cp" and o[2] == c]
    if cps:
        top = Counter(o[1] for o in cps).most_common(1)[0][0]
        for i in range(N):
            fmt[(i, c)] = src_fmt(top, c)
        for o in cps:
            for r in range(o[3], o[4]):
                fmt[(r - S0, c)] = src_fmt(o[1], c)
for o in ops:
    if o[0] == "kit":
        _, r0, r1, c, R, G, B, R2, G2, B2 = o
        for r in range(r0, r1):
            fmt[(r - S0, c)] = {"backgroundColor": {"red": R / 255, "green": G / 255, "blue": B / 255},
                                "textFormat": {"bold": True, "foregroundColor":
                                               {"red": R2 / 255, "green": G2 / 255, "blue": B2 / 255}}}

# a country with no row yet has no Editor File cell to copy: its League cells give the look
own = next((fmt[(i, 8)] for i, r in enumerate(app) if len(r) > 8 and r[8] == country and (i, 8) in fmt), None)
if own and not any((i, 9) in fmt for i in range(N)):
    fmt.update({(i, 9): own for i in range(N)})

wb = openpyxl.Workbook()
ws = wb.active
for i, a in enumerate(app, start=1):
    a = (a + [""] * 12)[:12]
    for col in range(1, 12):                  # B..L
        v = a[col]
        if col in (3, 4) and v.lstrip("-").isdigit():
            v = int(v)
        if v != "":
            ws.cell(row=i, column=col + 1, value=v)
    for c in (6, 7, 8, 9):
        f = fmt.get((i - 1, c))
        if not f:
            continue
        cell = ws.cell(row=i, column=c + 1)
        bg = hexrgb(f.get("backgroundColor"))
        if bg:
            cell.fill = PatternFill("solid", fgColor=bg)
        t = f.get("textFormat") or {}
        cell.font = Font(name=t.get("fontFamily"), size=t.get("fontSize"), bold=bool(t.get("bold")),
                         italic=bool(t.get("italic")), color=hexrgb(t.get("foregroundColor")))
out = "%s_block.xlsx" % country.lower()
wb.save(out)
print(os.path.join(os.getcwd(), out), N, "rows, block starts at row index", S0)
