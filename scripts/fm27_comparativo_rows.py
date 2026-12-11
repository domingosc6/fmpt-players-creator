"""The Comparativo Players statuses and appended block for ONE country, on top of
what is already written (rebuild_sheet.py was Portugal's first pass):

    py -X utf8 scripts/fm27_comparativo_rows.py Spain work/players_now_spain.json

The grid file is the Players tab A1:L as a values.get result (path relative to
where you run it); every other input and output lives in work/.

Only rows with an empty FM27 column (L) can be claimed - a row already statused
belongs to an earlier country's run and is never touched. kl.tsv here is
"row<TAB>K<TAB>L" for the claimed rows only; the block is appended after the last
row of the grid.

Every legend is matched to an existing row first - by name + Editor File, then by
the dedupe rules against rows of ANY Editor File (Samu Aghehowa sits under Spain) -
and only the rest is appended. Writes:
  kl.tsv        K, L for rows 2..1482
  pa_fix.json   [[row, new PA]] for Portugal rows whose PA was below CA
  app.tsv       B..L of the appended block
  fmt_ops.json  format ops for G..J of the block
"""
import csv, json, re, sys, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
from collections import Counter

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = sys.argv[1]
grid = json.load(open(os.path.abspath(sys.argv[2]), encoding="utf-8"))["values"]
os.chdir(os.path.join(ROOT, "work"))
ex = [(r + [""] * 12)[:12] for r in grid[1:]]                       # every sheet row from 2
LAST = len(grid)                                                     # the block starts after it
comp = json.load(open("comparativo_%s.json" % FILE.lower(), encoding="utf-8"))
full = json.load(open("comparativo_%s_append_full.json" % FILE.lower(), encoding="utf-8"))
status = {r["uid"]: r for r in csv.DictReader(open(os.path.join(ROOT, "legends", "fm27_status.csv"), encoding="utf-8"))
          if r["file"] == FILE}
NATION = {"Côte d'Ivoire": "Ivory Coast", "Türkiye": "Turkey", "People's Republic of China": "China",
          "Republic of Korea": "South Korea", "Bosnia and Herzegovina": "Bosnia",
          "Dominican Republic": "Dominican Rep.", "São Tomé & Príncipe": "S. Tomé and Príncipe"}
for x in full:
    x["country"] = NATION.get(x["country"], x["country"])
    x["league"] = NATION.get(x["league"], x["league"])
    if x["ca"] and x["pa"] and 0 < x["pa"] < x["ca"]:
        x["pa"] = x["ca"]

NEG = {-10: (170, 200), -95: (160, 190), -9: (150, 180), -85: (140, 170), -8: (130, 160), -75: (120, 150),
       -7: (110, 140), -65: (100, 130), -6: (90, 120), -55: (80, 110), -5: (70, 100), -45: (60, 90),
       -4: (50, 80), -35: (40, 70), -3: (30, 60), -25: (20, 50), -2: (10, 40), -15: (5, 35), -1: (1, 30)}


def num(s):
    try:
        return int(float(str(s).replace(",", ".")))
    except Exception:
        return None


def pa_ok(a, b):
    if a is None or b is None:
        return True
    if a > 0 and b > 0:
        return abs(a - b) <= 5
    ra, rb = (NEG.get(a) if a < 0 else None), (NEG.get(b) if b < 0 else None)
    if a < 0 and b < 0:
        return bool(ra and rb) and abs(ra[0] - rb[0]) <= 10
    p, r = (a, rb) if a > 0 else (b, ra)
    return bool(r) and r[0] <= p <= r[1]


def atoms(s):
    out = set()
    for part in (s or "").split(","):
        m = re.match(r"([A-Z/]+)\s*([RLC]*)$", part.strip())
        if not m:
            continue
        for ln in m.group(1).split("/"):
            for sd in (m.group(2) or "-"):
                out.add((ln, sd if ln not in ("GK", "DM", "ST") else "-"))
    return out


def toks(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\((c|vc)\)", " ", s)
    return [w for w in re.split(r"[\s\-\.\"']+", s) if len(w) > 2 and w not in ("dos", "das", "de", "da", "do")]


def close(a, b):
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [k for k in range(len(a)) if a[k] != b[k]]
        return len(d) == 1 or (len(d) == 2 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    x, y = (a, b) if len(a) > len(b) else (b, a)
    return any(x[:k] + x[k + 1:] == y for k in range(len(x)))


key = lambda name, f: " ".join((name or "").lower().split()) + "|" + f
row_key = Counter(key(r[1], r[9]) for r in ex if r[1])
by_key = {key(r[1], r[9]): n for n, r in enumerate(ex, start=2) if r[1] and row_key[key(r[1], r[9])] == 1}

people = {p["uid"]: p for p in comp["people"]}
legends = []                                   # (uid, fm27 text, ot, youth, appended entry or None, keys)
fmap = {x["uid"]: x for x in full}
for uid, p in people.items():
    st = status.get(uid, {})
    x = fmap.get(uid)
    keys = set(p["keys"]) | ({key(x["name"], FILE)} if x else set())
    legends.append({"uid": uid, "fm27": p["fm27"], "ot": p["ot"], "x": x, "keys": keys,
                    "role": st.get("role", p["role"]), "dropped": st.get("status") == "dropped"})
# the earlier hand-checked matches: a sheet row under another spelling (Mario Coluna)
import os
xp = "comparativo_%s_extra_uids.json" % FILE.lower()
extra = json.load(open(xp, encoding="utf-8")) if os.path.exists(xp) else []
ekeys = ([l.split("	")[0] for l in open("comparativo_%s_extra.tsv" % FILE.lower(), encoding="utf-8").read().splitlines()]
         if extra else [])
byu = {l["uid"]: l for l in legends}
for u, k in zip(extra, ekeys):
    if u in byu:
        byu[u]["keys"].add(k)
legends = [l for l in legends if l["role"] == "player"]          # staff: the Staff tab
shared = Counter(k for l in legends for k in l["keys"])

claimed = {}                                   # sheet row -> legend
# rows an earlier country's run already statused are not ours to claim
for n, r in enumerate(ex, start=2):
    if r[11].strip():
        claimed[n] = None
# the same name at the same team is the same player, whatever the CA and PA say:
# the sheet's numbers are an older edition's (Artur at Boavista 139/147 vs FM27
# 135/137, Chico Faria at Leixoes 108 vs 133). First the exact name, then a name
# whose every word is in the other ("Semedo" = Antonio Semedo at Est. Amadora),
# only when it is the one such row at that team and the goalkeeper test agrees.
def is_gk(pos):
    return bool(pos) and atoms(pos) == {("GK", "-")}


def name_words(s):
    return toks(s)


def flat(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"\((c|vc)\)", " ", s).replace(".", " ").split())


GENERIC = {"fc", "sc", "cf", "cd", "ud", "gd", "sad", "clube", "club", "futebol", "sport", "sp", "de", "do", "da"}


def team_words(t):
    return {w for w in re.split(r"[\s.\-]+", flat(t)) if w and w not in GENERIC and not w.isdigit()}


def same_team(a, b):
    """One club under two spellings: Naval and Naval 1893."""
    if not a or not b:
        return False
    if a == b:
        return True
    wa, wb = team_words(a), team_words(b)
    return bool(wa and wb) and (wa <= wb or wb <= wa)


sqm = (json.load(open("%s_squad_match.json" % FILE.lower(), encoding="utf-8"))
       if os.path.exists("%s_squad_match.json" % FILE.lower()) else {})
is_twin = lambda l: (sqm.get(l["uid"]) or {}).get("how", "").startswith("duplicate")
# a second record of a squad sheet player claims a row last: André Castro and
# Antonio Andre both answer to the sheet's "André" at FC Porto
for exact in (True, False):
    for l in sorted(legends, key=is_twin):
        x = l["x"]
        if "row" in l or not x or not x["team"]:
            continue
        names = [x["name"]] + [n for n in [x.get("file_name")] if n]
        alts = [name_words(n) for n in names]
        cands = []
        for n, r in enumerate(ex, start=2):
            if not r[1] or n in claimed or not same_team(r[7], x["team"]):
                continue
            if x["pos"] and r[2] and is_gk(x["pos"]) != is_gk(r[2]):
                continue
            theirs = name_words(r[1])
            if exact:
                ok = any(flat(n) == flat(r[1]) for n in names)
            else:
                ok = any(a and theirs and (set(a) <= set(theirs) or set(theirs) <= set(a)) for a in alts)
            if ok:
                cands.append(n)
        if len(cands) == 1:
            claimed[cands[0]] = l
            l["row"] = cands[0]
            l["dup"] = "team+name" if exact else "team+part of name"

# the exact name at ANOTHER club with the same CA and a shared position: the
# legend moved club since the sheet was written (Ze Carlos, Varzim / Vit. Guimaraes)
for l in legends:
    x = l["x"]
    if "row" in l or not x or not x["ca"]:
        continue
    names = [x["name"]] + [n for n in [x.get("file_name")] if n]
    cands = [n for n, r in enumerate(ex, start=2) if r[1] and n not in claimed
             and any(flat(m) == flat(r[1]) for m in names) and num(r[3]) == x["ca"]
             and (not x["pos"] or not r[2] or atoms(x["pos"]) & atoms(r[2]))]
    if len(cands) == 1:
        claimed[cands[0]] = l
        l["row"] = cands[0]
        l["dup"] = "name+CA, other club"


# then the name keys
for l in legends:
    rows = {by_key[k] for k in l["keys"] if k in by_key and shared[k] == 1}
    if len(rows) == 1:
        r = rows.pop()
        if r not in claimed and "row" not in l:
            claimed[r] = l
            l["row"] = r

# the dedupe rules, against rows of any Editor File (same team required)
for l in legends:
    x = l["x"]
    if "row" in l or not x or l["role"] != "player":
        continue
    ca, pa = x["ca"], x["pa"]
    best = None
    for n, r in enumerate(ex, start=2):
        if not r[1] or n in claimed or not x["team"] or r[7] != x["team"]:
            continue
        if x["country"] and r[6] and x["country"] != r[6]:
            continue
        mine = set(toks(x["name"])) | set(toks(x["file_name"]))
        shared_t = {t for t in mine if any(close(t, u) for u in toks(r[1]))}
        if not shared_t:
            continue
        eca, epa = num(r[3]), num(r[4])
        free = True                     # rows claimed in this run are already skipped
        if not (free and len(shared_t) >= 2 and (not ca or not eca or abs(ca - eca) <= 12)):
            if ca and eca and abs(ca - eca) > 5:
                continue
            if not pa_ok(pa, epa):
                continue
            if x["pos"] and r[2] and not (atoms(x["pos"]) & atoms(r[2])):
                continue
        if len(shared_t) < 2 and not (ca and eca and abs(ca - eca) <= 3 and x["pos"] and r[2]) \
                and not (ca and ca == eca and pa and pa == epa):
            continue
        score = (len(shared_t), -abs((ca or 0) - (eca or 0)))
        if not best or score > best[0]:
            best = (score, n)
    if best:
        claimed[best[1]] = l
        l["row"] = best[1]
        l["dup"] = True

kl = []
for n, r in enumerate(ex, start=2):
    obs, st = r[10], ""
    l = claimed.get(n)
    if not l:
        continue
    if l:
        # a dropped legend's row says why (moved to a senior team, his changes belong
        # in another file, removed by you), not a generic line
        st = l["fm27"] if not l["dropped"] or (l["fm27"] or "").startswith("dropped") \
            else "dropped: not in his club's squad in the squad sheet - changes dropped"
        if l["ot"] and "ot:" not in obs.lower():
            obs = l["ot"] if not obs else obs + "/" + l["ot"]
    kl.append([n, obs, st])
with open("kl.tsv", "w", encoding="utf-8", newline="\n") as f:
    for n, o, s in kl:
        f.write("%d\t%s\t%s\n" % (n, o.replace("\t", " "), s))

pa_fix = [[n, num(r[3])] for n, r in enumerate(ex, start=2)
          if r[9] == FILE and num(r[3]) and num(r[4]) and 0 < num(r[4]) < num(r[3])]
json.dump(pa_fix, open("pa_fix.json", "w"))

# a second record of a squad sheet player (fm27_fix flags it orange) is not a row of its own
sqm = (json.load(open("%s_squad_match.json" % FILE.lower(), encoding="utf-8"))
       if os.path.exists("%s_squad_match.json" % FILE.lower()) else {})
twins = [l for l in legends if (sqm.get(l["uid"]) or {}).get("how", "").startswith("duplicate")]
keep = [l["x"] for l in legends if "row" not in l and l["x"] and l["role"] == "player" and not l["dropped"]
        and l not in twins]
keep.sort(key=lambda x: (x["league"] or "~", x["team"] or "~", x["country"] or "~", x["name"]))
note = "row added by the FM27 check - may duplicate a row under another spelling"
numv = lambda v: "" if v is None else str(v)
with open("app.tsv", "w", encoding="utf-8", newline="\n") as f:
    for x in keep:
        fm = x["fm27"] + ("; " if ":" in x["fm27"] else ": ") + note
        f.write("\t".join(["", x["name"], x["pos"], numv(x["ca"]), numv(x["pa"]), "", x["country"], x["team"],
                           x["league"], x["file"], x["obs"], fm]) + "\n")

first = {c: {} for c in (6, 7, 8, 9)}
for n, r in enumerate(ex, start=2):
    for c in (6, 7, 8, 9):
        if r[c] and r[c] not in first[c]:
            first[c][r[c]] = n
S0, N = LAST, len(keep)
ops = []
for c, field in ((6, "country"), (7, "team"), (8, "league"), (9, "file")):
    vals = [x[field] or "" for x in keep]
    i = 0
    while i < N:
        j = i
        while j + 1 < N and vals[j + 1] == vals[i]:
            j += 1
        v = vals[i]
        if v in first[c]:
            ops.append(["cp", first[c][v] - 1, c, S0 + i, S0 + j + 1, c])
        elif c == 7 and v:
            k = next(k for k in keep if k["team"] == v)
            if k.get("kit"):
                ops.append(["kit", S0 + i, S0 + j + 1, c] + list(k["kit"][0]) + list(k["kit"][1]))
        i = j + 1
json.dump(ops, open("fmt_ops.json", "w"))

print("statuses", sum(1 for n, o, s in kl if s), "by dedupe", sum(1 for l in legends if l.get("dup")),
      "dropped rows", sum(1 for n, o, s in kl if s.startswith("dropped")), "PA fixes", len(pa_fix))
print("second records left out", len([l for l in twins if "row" not in l]), [l["x"]["name"] for l in twins if "row" not in l and l["x"]])
print("appended", N, "-> rows %d..%d" % (LAST + 1, LAST + N), "format ops", len(ops))
for l in legends:
    if l.get("dup"):
        print("  dup: %-34s -> row %d %s (%s) [%s]" % (l["x"]["name"], l["row"], ex[l["row"] - 2][1], ex[l["row"] - 2][9], l["dup"]))
for n, r in enumerate(ex, start=2):
    if claimed.get(n) and claimed[n]["dropped"]:
        print("  existing row of a dropped legend: %d %s %s" % (n, r[1], r[7]))

import sys
if len(sys.argv) > 1:
    for l in legends:
        if l["x"] and l["x"]["name"] in sys.argv[1:]:
            print("DBG", l["x"]["name"], l["x"]["team"], sorted(l["keys"]), l.get("row"),
                  [(k, by_key.get(k), shared[k], row_key.get(k)) for k in l["keys"]])
