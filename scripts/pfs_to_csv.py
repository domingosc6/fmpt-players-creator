"""Players-for-script xlsx -> one creator CSV per tab (work/pfs/<tab>.csv).

Numbers lose their .0, dates (real dates, d/m/y text or sheet serials) become d/m/yyyy.
Usage: py -X utf8 scripts/pfs_to_csv.py work/pfs/players_for_script.xlsx [out_dir]
"""
import csv
import datetime
import os
import sys

import openpyxl

src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(src))
EPOCH = datetime.date(1899, 12, 30)


def cell(v, col):
    if v is None:
        return ""
    if isinstance(v, datetime.datetime):
        return "%d/%d/%d" % (v.day, v.month, v.year)
    if isinstance(v, float):
        if col == "dob":
            d = EPOCH + datetime.timedelta(days=int(v))
            return "%d/%d/%d" % (d.day, d.month, d.year)
        return str(int(v)) if v == int(v) else str(v)
    return str(v).strip()


wb = openpyxl.load_workbook(src, data_only=True)
for ws in wb:
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h).strip() if h else "" for h in rows[0]]
    keep = [i for i, h in enumerate(head) if h]
    body = []
    for r in rows[1:]:
        vals = [cell(r[i] if i < len(r) else None, head[i].lower()) for i in keep]
        if any(vals):
            body.append(vals)
    path = os.path.join(out, ws.title + ".csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([head[i] for i in keep])
        w.writerows(body)
    print("%4d  %s" % (len(body), path))
