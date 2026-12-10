"""Comparativo Players write requests for one country, from fm27_comparativo_rows.py's
kl.tsv / app.tsv / fmt_ops.json (the Spain recipe of 2026-12-08, made generic).
Reads and writes in work/.

    py -X utf8 scripts/fm27_comparativo_reqs.py <country> <last_row> <row_count> <tmp_sheet_id> [<l_sheet_id>]

last_row   the last filled row of Players before the append (block starts after it)
kl.tsv     "row<TAB>Obs.<TAB>FM27"; an Obs. of "=" leaves that cell alone
row_count  the Players grid's current rowCount (rows are appended to fit)
tmp_sheet  sheetId of the temp tab holding app.tsv (copied in from a Drive upload), or 0
           to write the block's values directly (fine up to a few hundred rows)
l_sheet    optional: sheetId of a temp tab whose column A is the WHOLE new FM27 column
           for rows 1..last_row (a rerun that changes many statuses); it replaces the
           kl.tsv updates with one paste

Writes <country>_f<i>.json chunks of <= 21000 chars: values first, formats, then the
filter and the temp-tab delete in the last one.
"""
import json
import os
import sys

os.chdir(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work"))
from collections import Counter

C, LAST, ROWS, TMP = sys.argv[1].lower(), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
LTAB = int(sys.argv[5]) if len(sys.argv) > 5 else 0
SID = 730985724
app = [l for l in open("app.tsv", encoding="utf-8").read().splitlines() if l.strip()]
N = len(app)
E = LAST + N
g = lambda r0, r1, c0, c1, s=SID: {"sheetId": s, "startRowIndex": r0, "endRowIndex": r1,
                                   "startColumnIndex": c0, "endColumnIndex": c1}
req = []
if E > ROWS:
    req.append({"appendDimension": {"sheetId": SID, "dimension": "ROWS", "length": E - ROWS}})
req.append({"copyPaste": {"source": g(LAST - 1, LAST, 0, 12), "destination": g(LAST, E, 0, 12), "pasteType": "PASTE_FORMAT"}})
if TMP:
    req.append({"copyPaste": {"source": g(0, N, 1, 12, TMP), "destination": g(LAST, E, 1, 12), "pasteType": "PASTE_VALUES"}})
else:
    # no temp tab (tmp_sheet_id 0): the block's values go in directly, CA and PA as numbers
    def cellv(i, v):
        if i in (2, 3) and v.lstrip("-").isdigit():
            return {"userEnteredValue": {"numberValue": int(v)}}
        return {"userEnteredValue": {"stringValue": v}}
    for k in range(0, N, 200):
        part = [l.split("\t")[1:12] for l in app[k:k + 200]]
        req.append({"updateCells": {"range": g(LAST + k, LAST + k + len(part), 1, 12), "fields": "userEnteredValue",
                                    "rows": [{"values": [cellv(i, v) for i, v in enumerate((x + [""] * 11)[:11])]} for x in part]}})
if LTAB:
    req.append({"copyPaste": {"source": g(0, LAST, 0, 1, LTAB), "destination": g(0, LAST, 11, 12), "pasteType": "PASTE_VALUES"}})
for line in ([] if LTAB else open("kl.tsv", encoding="utf-8")):
    if not line.strip():
        continue
    r, k, l = line.rstrip("\n").split("\t")
    r = int(r)
    if k == "=":                       # Obs. unchanged: write the FM27 column only
        req.append({"updateCells": {"range": g(r - 1, r, 11, 12), "rows": [{"values": [
            {"userEnteredValue": {"stringValue": l}}]}], "fields": "userEnteredValue"}})
        continue
    req.append({"updateCells": {"range": g(r - 1, r, 10, 12), "rows": [{"values": [
        {"userEnteredValue": {"stringValue": k}}, {"userEnteredValue": {"stringValue": l}}]}], "fields": "userEnteredValue"}})
ops = json.load(open("fmt_ops.json"))
cp = lambda s, c, r0, r1: {"copyPaste": {"source": g(s, s + 1, c, c + 1), "destination": g(r0, r1, c, c + 1), "pasteType": "PASTE_FORMAT"}}
for c in (6, 7, 8, 9):
    cps = [o for o in ops if o[0] == "cp" and o[2] == c]
    if not cps:
        continue
    top = Counter(o[1] for o in cps).most_common(1)[0][0]
    req.append(cp(top, c, LAST, E))
    req += [cp(o[1], c, o[3], o[4]) for o in cps if o[1] != top]
r3 = lambda v: round(v / 255, 3)
for o in ops:
    if o[0] == "kit":
        _, r0, r1, c, R, G, B, R2, G2, B2 = o
        req.append({"repeatCell": {"range": g(r0, r1, c, c + 1), "cell": {"userEnteredFormat": {
            "backgroundColor": {"red": r3(R), "green": r3(G), "blue": r3(B)},
            "textFormat": {"foregroundColor": {"red": r3(R2), "green": r3(G2), "blue": r3(B2)}, "bold": True}}},
            "fields": "userEnteredFormat.backgroundColor,userEnteredFormat.textFormat.foregroundColor,userEnteredFormat.textFormat.bold"}})
req.append({"setBasicFilter": {"filter": {"range": g(0, E, 0, 12)}}})
if TMP:
    req.append({"deleteSheet": {"sheetId": TMP}})
if LTAB:
    req.append({"deleteSheet": {"sheetId": LTAB}})
chunks, cur, n = [], [], 0
for r in req:
    s = len(json.dumps(r, separators=(",", ":"), ensure_ascii=False))
    if n + s > 21000 and cur:
        chunks.append(cur); cur = []; n = 0
    cur.append(r); n += s
chunks.append(cur)
for i, c in enumerate(chunks):
    open("%s_f%d.json" % (C, i), "w", encoding="utf-8").write(json.dumps(c, separators=(",", ":"), ensure_ascii=False))
print("block rows %d-%d (%d), %d requests in %d chunks" % (LAST + 1, E, N, len(req), len(chunks)))
