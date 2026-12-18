"""The repairs the user's check of the 29-country probe asked for (2026-12-15), made
on a FINISHED country file: Part 1 and Part 2 stay exactly as they are, so this is
the script to run now that fm27_fix / fm27_purple / fm27_finish must not be rerun.

    py -X utf8 scripts/fm27_repair.py <Country> --dry-run       report only
    py -X utf8 scripts/fm27_repair.py <Country>                 the country file, in place
    py -X utf8 scripts/fm27_repair.py <Country> --out X.xml     a trial copy

The rules are in CLAUDE.md 5j, "Rules settled 2026-12-15". What each kept player gets:
  1. the user's decisions (legends/<country>_decisions.json): "remove" drops every
     change; "repair_shift" {uid: {years, dob}} moves the career, spells and contract,
     and the birth date too unless "dob" is false or the date to set; "career"
     {uid: {rows, now}} replaces his playing history and derives his spells; "now" is
     the day he joined the club he is at, where his rows do not tell
  2. no attributes: filled from the newest FM that has them when he is 21 or more,
     else all his changes out (Portugal's empty skeletons stay)
  3. club spells: manager rows out, one open spell and at his club
  4. blank divisions: his own rows at the club, else the other legends' there
  5. home-grown club and nation, for records that start with none
  6. glued names split
  7. the contract written last, after every club change, and Full Time
  8. a legend FM27 employs at a women's team: his club first, then the change to
     player, then everything else (Sagna) - else the editor refuses the change and
     every attribute after it
The file as it was found stays in work/repair/<c>_prerepair.xml, and a second run
starts from that copy, so a repair is never applied twice. Statuses of removed players
change in legends/fm27_status.csv. Report: work/repair/<c>_repair.md
One country at a time: it shares the names cache with the other writers."""
import argparse
import csv
import datetime as dt
import glob
import json
import os
import pickle
import random
import re
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "creator")]
import convert_edition as c          # noqa: E402
import clean_import as ci            # noqa: E402
import build                         # noqa: E402
import fm_names                      # noqa: E402
import fm27_finish as FN             # noqa: E402
import fm27_fix as F                 # noqa: E402
import name_rebuilt_records as nrr   # noqa: E402
import rebuild_lost_records as rlr   # noqa: E402
import repair_type_change as rtc     # noqa: E402
import paths                         # noqa: E402
import progress                      # noqa: E402

SEASON = 2026
DAY = dt.date(SEASON, 7, 1)
FULL_TIME = 1                        # Pces: 1 full time, 3 youth
USA = {"United States", "United States of America", "USA"}
ADULT = 21
KEEP_EMPTY = {"Portugal"}            # Legends Creator skeletons the user fills by hand
TJOB = str(int.from_bytes(b"tjob", "big"))
prop, uid_of, tup, D, T = FN.prop, FN.uid_of, FN.tup, FN.D, FN.T


# ------------------------------------------------------------------ the rules

def age(born):
    """Whole years on 1 July 2026; None with no date."""
    if not born or not born[0]:
        return None
    return SEASON - born[2] - ((7, 1) < (born[1], born[0]))


# a capital inside a word that belongs there: McManaman, DeMarcus, LuaLua
PREFIX = re.compile(r"\b(Mc|Mac|De|Di|La|Le|Van|Da|Du|Fitz|Del|Lo|Lua|O)$")


def split_glued(name):
    """"AdrianoLeite" -> "Adriano Leite"."""
    out = ""
    for i, ch in enumerate(name or ""):
        if i and ch.isupper() and name[i - 1].islower() and not PREFIX.search(name[:i]):
            out += " "
        out += ch
    return out


def contract_dates(joined, signed, expires, calendar, rng):
    """(signed, expiry) as they must read in 2026/27. The file's own dates stand where
    they are possible. An expiry before mid-2027 is a contract that ends at once, one
    after 2033 a date that drifted with the conversions (Simplicio, 2038): both are
    drawn again, the end of a season two to four years out."""
    if signed and (D(signed) < D(joined) or D(signed) > DAY):
        signed = None
    if not signed:
        lo = max(D(joined), dt.date(SEASON - 3, 7, 1))
        signed = T(lo + dt.timedelta(days=rng.randint(0, (DAY - lo).days))) if lo < DAY else joined
    if not expires or not dt.date(SEASON + 1, 6, 1) <= D(expires) <= dt.date(SEASON + 7, 12, 31) \
            or D(expires) <= D(joined):
        y = SEASON + rng.randint(2, 4)
        expires = (31, 12, y - 1) if calendar else (30, 6, y)
    return signed, expires


def one_open_spell(spells, rows, club, same, cal):
    """Spells with one left open, at `club`. spells: dicts club/join/left; rows:
    [(year, club)]. Returns (spells, notes) and leaves the list given alone. An open
    spell at another club ends when the next one begins; one that only opens in the
    season being played, with no season of his there, goes."""
    sp = sorted((dict(s) for s in spells), key=lambda s: D(s["join"]))
    notes = []

    def played(s):
        return sorted({y for y, k in rows if k and same(k, s["club"])})

    def opening(s):
        """Where his latest unbroken run of seasons at the club starts."""
        ys = played(s)
        y = ys[-1] if ys else SEASON
        while y - 1 in ys:
            y -= 1
        return (1, 1, min(y, SEASON)) if cal(s["club"]) else (1, 7, min(y, SEASON))

    for s in sp:
        # a January move belongs to a European season, not to a calendar-year one (Bria)
        if s["left"] is None and D(s["join"]) > (dt.date(SEASON, 12, 31) if cal(s["club"])
                                                 else dt.date(SEASON + 1, 1, 31)):
            s["join"] = opening(s)
            notes.append((s["club"], "opened after the season being played, now %d" % s["join"][2]))
    sp.sort(key=lambda s: D(s["join"]))
    mine = [s for s in sp if same(s["club"], club)]
    opened = [s for s in mine if s["left"] is None]
    others = [s for s in sp if s["left"] is None and not same(s["club"], club)]
    if opened:
        others += opened[:-1]
    else:
        # he left it this very year, or it is the last thing he did: he is still there
        if mine and (mine[-1] is sp[-1] or D(mine[-1]["left"]) >= dt.date(SEASON, 1, 1)):
            mine[-1]["left"] = None
            notes.append((mine[-1]["club"], "reopened, he is there now"))
        else:
            now = opening({"club": club})
            if now[2] == SEASON and not all(cal(o["club"]) for o in others):
                now = (1, 7, SEASON)                          # his European season ends in June
            sp.append({"club": club, "join": now, "left": None})
            notes.append((club, "added from %d, the file has him there" % now[2]))
        sp.sort(key=lambda s: D(s["join"]))
    for s in others:
        later = [o for o in sp if o is not s and D(o["join"]) > D(s["join"])]
        if not later or (not played(s) and D(s["join"]) >= dt.date(SEASON, 1, 1)):
            sp = [o for o in sp if o is not s]
            notes.append((s["club"], "removed, open with no season there"))
        else:
            s["left"] = later[0]["join"]
            notes.append((s["club"], "closed when the next begins"))
    return sp, notes


def club_before_type(rs):
    """[his last club change, his change to player], to go ahead of everything else; []
    where the file lacks either. The editor refuses to make a man on a women's team's
    staff a player while he is still there."""
    club = [r for r in rs if prop(r) == "Pcti"]
    made = [r for r in rs if prop(r) == "Ptyp" and int_of(r.find('*[@id="new_value"]')) == 2]
    return [club[-1], made[0]] if club and made and ref_id(club[-1].find('*[@id="new_value"]')) else []


def usual_division(votes, club):
    """The competition other legends' rows use at this club: 3 rows or more, 60%."""
    t = votes.get(club)
    if not t:
        return None
    comp, n = t.most_common(1)[0]
    return comp if n >= 3 and n >= .6 * sum(t.values()) else None


def youth_club(rows, parent):
    """Where no club has three seasons aged 15-21: the club of most youth rows
    (Adriano, Flamengo), the later one on a tie. rows: [(year, club, youth)]."""
    n, last = Counter(), {}
    for y, k, yt in rows:
        if yt and k:
            k = parent(k) or k
            n[k] += 1
            last[k] = max(y, last.get(k, 0))
    return max(n, key=lambda k: (n[k], last[k])) if n else None


def spells_of(rows, cal):
    """Club spells of a career typed in a decision: [(year, club, loan)] in order. A
    loan nests in its parent's spell; the last one stays open."""
    def start(y, k):
        return (1, 1, y) if cal(k) else (1, 7, y)

    def end(y, k):
        return (31, 12, y) if cal(k) else (30, 6, y + 1)
    out, cur, loan = [], None, None
    for y, k, ln in rows:
        if ln:
            if loan and loan["club"] == k:
                loan["left"] = end(y, k)
            else:
                loan = {"club": k, "join": start(y, k), "left": end(y, k)}
                out.append(loan)
            continue
        loan = None
        if cur and cur["club"] == k:
            continue
        s = {"club": k, "join": start(y, k), "left": None}
        if cur:
            if D(s["join"]) <= D(cur["join"]):               # two clubs in one season
                s["join"] = (1, 7, y) if cal(k) else (1, 1, y + 1)
            cur["left"] = s["join"]
        out.append(s)
        cur = s
    return out


# ------------------------------------------------------------------ reading a file

def last_val(rs, p):
    v = None
    for r in rs:
        if prop(r) == p:
            nv = r.find('*[@id="new_value"]')
            v = nv if nv is not None else v
    return v


def ref_id(el):
    """DBID of a club / nation value; None when the change empties it."""
    for e in (el.iter() if el is not None else ()):
        if e.get("id") in ("Ttea", "Nnat", "DBID") and (e.get("value") or "0") not in ("0", "-1"):
            return F.as_dbid(e.get("value"))
    return None


def int_of(el):
    v = (el.get("value") if el is not None else None) or ""
    return int(v) if v.lstrip("-").isdigit() else None


def date_of(el):
    t = tup(el) if el is not None and el.tag == "date" else None
    return t if t and t[0] and t[2] not in (1900, 2100) else None


def whole_list(rs):
    return any(r.find('list[@id="new_value"]') is not None for r in rs)


def staff_clubs(rs):
    """Clubs of the spells the file gives another job than player (11)."""
    out = set()
    for r in rs:
        nv = r.find('record[@id="new_value"]')
        if nv is None:
            continue
        col, v, o = nv.find('unsigned[@id="id"]'), nv.find('*[@id="value"]'), nv.find('record[@id="olvl"]')
        if o is not None and ref_id(o):
            job = o.find('integer[@id="tjob"]')
            if job is not None and job.get("value") not in ("11", "0", "-1"):
                out.add(ref_id(o))
            if col is not None and col.get("value") == TJOB and v is not None and v.get("value") not in ("11", None):
                out.add(ref_id(o))
    return out


def read(path):
    """(tree, the change list, created ids, {record id: its changes})"""
    tree = ET.parse(path)
    lst = tree.getroot().find('list[@id="db_changes"]')
    created, ops = set(), defaultdict(list)
    for r in lst:
        if prop(r) == "ADDR":
            created.add(added_id(r))
        elif uid_of(r) is not None:
            ops[uid_of(r)].append(r)
    return tree, lst, created, ops


def added_id(r):
    e = r.find('record[@id="new_value"]/large[@id="db_unique_id"]')
    return e.get("value") if e is not None else None


def division_votes():
    """{club: Counter(competition)} over the careers of every country file, kept in
    work/repair/division_votes.pkl (delete it to count again)."""
    cp = os.path.join(paths.WORK, "repair", "division_votes.pkl")
    if os.path.exists(cp):
        with open(cp, "rb") as fh:
            return pickle.load(fh)
    votes = defaultdict(Counter)
    for f in sorted(glob.glob(os.path.join(paths.fm27_dir(), "FMPT Legends - * - target2026.xml"))):
        progress.say("counting divisions: %s", os.path.basename(f))
        for rs in read(f)[3].values():
            g = [r for r in rs if prop(r) == "Plhs"]
            for x in ci.replay(g) if g and not whole_list(g) else ():
                ids = [e.get("value") for e in (x["divi"].iter() if x["divi"] is not None else ())
                       if e.get("id") == "competition" and e.get("value")]
                if ci.club_key(x) and ids:
                    votes[F.as_dbid(ci.club_key(x))][F.as_dbid(ids[0])] += 1
    votes = dict(votes)
    with open(cp, "wb") as fh:
        pickle.dump(votes, fh)
    return votes


def ref_el(name, key, dbid):
    r = ET.Element("record", id=name)
    ET.SubElement(r, "integer", id=key, value=str(dbid))
    return r


def at_womens_teams(dbids):
    """Those of `dbids` whose club in FM27 is a women's team, by the name index. No
    answer stops the run: a missed one loses all his attributes."""
    team = {}
    for d, doc in F.index_docs(sorted(dbids)).items():
        t = (doc.get("team") or {}).get("fm_id")
        if t:
            team[int(d)] = int(t)
    womens, ids = set(), sorted(set(team.values()))
    for i in range(0, len(ids), fm_names.BATCH):
        body = {"searches": [{"collection": "detailed_game_items", "q": "*", "query_by": "",
                              "filter_by": "type_id:=team && gender:=womens && fm_id:=%d" % t}
                             for t in ids[i:i + fm_names.BATCH]]}
        req = urllib.request.Request(fm_names.HOST + "/multi_search?x-typesense-api-key=" + fm_names.KEY,
                                     data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "fmpt-legends/1.0"})
        for t, res in zip(ids[i:], json.load(urllib.request.urlopen(req, timeout=30))["results"]):
            if "hits" not in res:
                raise SystemExit("the name index did not answer for club %d" % t)
            if res["hits"]:
                womens.add(t)
    return {d for d, t in team.items() if t in womens}


# ------------------------------------------------------------------ the run

class Repair:
    def __init__(self, country, src):
        self.country = country
        self.dec = F.decisions(country)
        self.tree, self.lst, self.created, self.ops = read(src)
        self.votes = division_votes()
        self.namer = fm_names.Names()
        self.nation_of = build.nation_resolver({})
        self.rng = random.Random(20261215 ^ sum(map(ord, country)))
        self.remove, self.gone, self.put, self.tail = set(), {}, {}, []
        self.log, self.count, self.hand = defaultdict(list), Counter(), []
        self._eds, self._cal, self._same = {}, {}, {}
        self.womens = set()                                    # DBIDs, filled by main

    def ed(self, n):
        if n not in self._eds:
            self._eds[n] = F.Edition(n)
        return self._eds[n]

    def cal(self, k):
        if k not in self._cal:
            try:
                self._cal[k] = bool(build.is_calendar_club(k))
            except Exception:
                self._cal[k] = False
        return self._cal[k]

    def season_in(self, t, k):
        return t[2] if self.cal(k) or t[1] >= 7 else t[2] - 1

    def parent(self, k):
        p = self.namer.parent_of(k)
        return F.as_dbid(p) if p else None

    def same(self, x, y):
        if (x, y) not in self._same:
            self._same[x, y] = (x == y or self.parent(x) == y or self.parent(y) == x
                                or F.club_family(x, y, self.namer))
        return self._same[x, y]

    def drop(self, u, why):
        # a record created in one edition and edited in a later one sits under two ids
        twins = [v for v in self.ops if v != u and u in self.created and int(v) >= 2 ** 60
                 and v not in self.created and int(v) % 2 ** 32 == int(u) % 2 ** 32]
        for v in [u] + twins:
            self.gone[v] = why
            self.remove |= {id(r) for r in self.ops.get(v, [])}
        self.count["all changes removed"] += 1

    def swap(self, old, new):
        """`new` where the first of `old` stood."""
        self.remove |= {id(r) for r in old}
        if old:
            self.put.setdefault(id(old[0]), []).extend(new)
        else:
            self.tail.extend(new)

    def shift(self, rs, d):
        dob = d.get("dob", True)
        keep = [r for r in rs if prop(r) == "Pdob"] if dob is not True else []
        FN.shift_record([r for r in rs if not any(r is x for x in keep)], int(d["years"]))
        if isinstance(dob, str):
            day, mon, yr = dob.split("/")
            for r in keep:
                nv = r.find('date[@id="new_value"]')
                if nv is not None:
                    nv.set("day", day)
                    nv.set("month", mon)
                    nv.set("year", yr)

    def attributes(self, u, d, new, rs, old):
        """(changes to add, keep him?)"""
        props = {prop(r) for r in rs}
        if props & set(F.ATTRIBUTES) or (d and not new and self.ed(27).player_block(d)):
            return [], True
        have = next((n for n in (26, 24, 17) if d and self.ed(n).player_block(d)), None)
        if have and old is not None and old >= ADULT:
            e = self.ed(have)
            out = F.player_block_ops(u, e.player_block(d), props, self.rng)
            if e.height(d) and "Phes" not in props:
                out.append(build.int_op(u, "Phes", e.height(d), self.rng))
            for p, v in zip(("PCAB", "PPAB"), e.ca_pa(d)):
                if v and int_of(last_val(rs, p)) is None and not (p == "PPAB" and "PPAR" in props):
                    out.append(build.int_op(u, p, v, self.rng))
            self.count["attributes filled from an older FM"] += 1
            self.log[u].append("attributes from FM%d" % have)
            return out, True
        if have:
            self.drop(u, "no attributes; only FM%d has them and he is %s here" % (have, old))
            return [], False
        if self.country in KEEP_EMPTY:
            self.count["no attributes, kept for the user to fill"] += 1
            return [], True
        self.drop(u, "no attributes in the file or in any FM")
        return [], False

    def grids(self, u, name, rs, new, club):
        """Career, spells and divisions. Returns (rows, spells, spells changed);
        None for a grid that cannot be read from the file alone."""
        plhs = [r for r in rs if prop(r) == "Plhs"]
        pnph = [r for r in rs if prop(r) == "Pnph"]

        def own(xs):
            return xs and not whole_list(xs) and (new or any(c.parse_op(r)[0] == "3" for r in xs))

        def key(r):
            return F.as_dbid(ci.club_key(r)) if ci.club_key(r) else None
        rows = ci.replay(plhs) if own(plhs) else None
        spells, log = None, self.log[u]
        if own(pnph):
            raw = c.replay_spells(pnph)
            if raw and all(tup(s["join"]) for s in raw):
                spells = [{"club": F.as_dbid(s["team"][1]), "join": tup(s["join"]),
                           "left": tup(s["left"]) if s["left"] is not None else None} for s in raw]
        rows_new = spells_new = False
        car = self.dec.get("career", {}).get(u)
        if car:
            was = {key(r): r["divi"] for r in rows or [] if r["divi"] is not None}
            rows = []
            for y, k, comp, apps, gols, yt, *ln in car["rows"]:
                comp = comp or usual_division(self.votes, k)
                r = ci.new_row()
                r.update(year=y, apps=apps, gols=gols, ytht=bool(yt), onln=bool(ln and ln[0]),
                         club=ref_el("team", "Ttea", k),
                         divi=ref_el("divi", "competition", comp) if comp else was.get(k))
                rows.append(r)
            spells = spells_of([(x[0], x[1], len(x) > 6 and x[6]) for x in car["rows"]], self.cal)
            if car.get("now"):                                 # the day he joined the club he is at
                now = tuple(int(x) for x in car["now"].split("/"))
                for s in spells:
                    s["left"] = s["left"] or now
                spells.append({"club": club, "join": now, "left": None})
            rows_new = spells_new = True
            self.count["careers written from the decisions"] += 1
            log.append("career from the decisions file")
        elif rows and any((r["year"] or 0) < 1950 for r in rows):
            self.hand.append((name, u, "career with no years (%d rows)" % len(rows)))
        self.namer.fetch([("team", x) for x in {key(r) for r in rows or []} | {s["club"] for s in spells or []}
                          | {club} if x])
        if spells and not car:
            jobs = staff_clubs(pnph)
            if jobs:
                out = []
                # the grid holds another man's spells, or his own as a manager: what stays is
                # the clubs he played at, each stay once (Simplicio: Fusignano, Bellaria and
                # Milan go, and one of two Parmas)
                for s in spells:
                    if s["club"] != club and not any(key(r) == s["club"] for r in rows or []) or s in out:
                        log.append("manager spell removed: %s" % self.namer.club(s["club"]))
                        self.count["manager spells removed"] += 1
                        spells_new = True
                        continue
                    out.append(s)
                spells = out
        if new and spells and rows and max(r["year"] or 0 for r in rows) == SEASON and any(
                s["left"] is None and s["join"][2] == SEASON + 1
                and not any(r["year"] == SEASON and key(r) == s["club"] for r in rows) for s in spells):
            self.hand.append((name, u, "a season ahead (joins his last club in %d): needs a repair_shift "
                                       "decision, with his real birth date checked" % (SEASON + 1)))
        if spells and club and not ref_id(last_val(rs, "PLcl")):
            fixed, notes = one_open_spell(spells, [(r["year"], key(r)) for r in rows or []],
                                          club, self.same, self.cal)
            if notes:
                spells, spells_new = fixed, True
                self.count["open spell made to follow his club"] += 1
                log += ["%s spell: %s" % (self.namer.club(k), why) for k, why in notes]
        if spells_new:
            self.swap(pnph, build.emit_pnph(u, spells, self.rng))
            for r in rows or []:                       # the rows carry their spell's dates
                if any(s["club"] == key(r) for s in spells):
                    r["join"] = r["leaving"] = None
            for s in spells:
                lo, hi = self.season_in(s["join"], s["club"]), 9999
                if s["left"]:
                    hi = max(lo, self.season_in(T(D(s["left"]) - dt.timedelta(days=1)), s["club"]))
                at = sorted((r for r in rows or [] if key(r) == s["club"] and lo <= r["year"] <= hi),
                            key=lambda r: (r["year"], r["yror"] or 0))
                if at:
                    at[0]["join"] = FN.date_el(s["join"])
                    at[-1]["leaving"] = FN.date_el(s["left"]) if s["left"] else None
                    rows_new = True
        if rows:
            n = c.fill_blank_divisions(rows)
            for r in rows:
                comp = usual_division(self.votes, key(r)) if r["divi"] is None and key(r) else None
                if comp:
                    r["divi"] = ref_el("divi", "competition", comp)
                    n += 1
            if n:
                rows_new = True
                self.count["blank divisions filled (rows)"] += n
                log.append("%d division(s) filled" % n)
            if rows_new:
                self.swap(plhs, ci.emit_rows(u, rows, int(build.BUILD)))
        career = [(r["year"], key(r), r["ytht"]) for r in rows or [] if key(r) and r["year"]]
        return career, spells, spells_new

    def home_grown(self, u, d, rs, career, born):
        props = {prop(r) for r in rs}
        if {"Phgc", "Phgn"} <= props:
            return []
        nat = ref_id(last_val(rs, "Pnti"))
        for n in (27, 26):
            if nat is None and d and self.ed(n).has(d):
                nat = (self.ed(n).birth_block(d) or {}).get("nation")
        if nat:
            self.namer.fetch([("nation", nat)])
        nat_name = self.namer.get("nation", nat) if nat else None
        clubs, nats, _ = rtc.home_grown([{"club": k, "year": y} for y, k, _ in career],
                                        born, self.namer, nat_name)
        kept = []
        for k in clubs:                                          # one club under two ids (Hertha BSC)
            if not any(self.same(k, o) for o in kept):
                kept.append(k)
        clubs, out = kept, []
        if "Phgc" not in props:
            if not clubs:
                k = youth_club(career, self.parent)
                if k:
                    clubs = [k]
                    self.log[u].append("under three seasons, so his youth club counts")
            if clubs:
                out += rtc.hg_ops(str(u), "Phgc", rtc.HG_CLUB_COL, "Cclu", clubs, build.BUILD, self.rng)
                self.log[u].append("home-grown at %s" % ", ".join(self.namer.club(k) or str(k) for k in clubs))
            else:
                self.log[u].append("no home-grown club: %s" % ("no youth season, and no three seasons aged 15-21"
                                                                if career else "his career is the database's own"))
            self.count["home-grown club" if clubs else "home-grown club: none to give"] += 1
        if "Phgn" not in props:
            ids = [nat if n == nat_name else rtc.nation_ids([n]).get(n) for n in nats]
            ids = [x for x in ids if x]
            if ids:
                out += rtc.hg_ops(str(u), "Phgn", rtc.HG_NATION_COL, "Nnat", ids, build.BUILD, self.rng)
                self.count["home-grown nation"] += 1
        return out

    def contract(self, u, name, rs, club, spells, spells_new):
        here = [s for s in spells or [] if s["left"] is None and self.same(s["club"], club)]
        joined = here[-1]["join"] if here else date_of(last_val(rs, "Pcjd"))
        was = date_of(last_val(rs, "Pcex"))
        if not joined:
            # his spells are the database's own and the file gives no date (Casco):
            # the end of the contract is all that can be written
            _, expires = contract_dates((1, 7, SEASON), None, was, self.cal(club), self.rng)
            self.remove |= {id(r) for r in rs if prop(r) == "Pcex"}
            self.count["contract end alone (no date joined in the file)"] += 1
            self.log[u].append("contract to %d/%d/%d, date joined left to the game" % expires)
            return [build.date_op(u, "Pcex", expires, self.rng)]
        signed, expires = contract_dates(joined, date_of(last_val(rs, "Pcsd")), was, self.cal(club), self.rng)
        nation = date_of(last_val(rs, "PCNj"))
        if here and (spells_new or not nation):
            nation = build.nation_join(spells, here[-1]["club"], joined, self.nation_of)
        if not nation or D(nation) > D(joined):
            nation = joined
        self.remove |= {id(r) for r in rs if prop(r) in ("Pcjd", "PCNj", "Pcsd", "Pcex")}
        self.count["contract written after the club"] += 1
        if was != expires:
            self.count["new contract end"] += 1
            self.log[u].append("contract to %d/%d/%d (was %s)" % (expires + ("%d/%d/%d" % was if was else "none",)))
        return [build.date_op(u, p, v, self.rng) for p, v in
                (("Pcjd", joined), ("PCNj", nation), ("Pcsd", signed), ("Pcex", expires))]

    def player(self, st):
        u, name = st["uid"], st["name"] or st["uid"]
        rs = self.ops.get(u, [])
        if not rs:
            return
        if u in self.dec.get("remove", {}):
            return self.drop(u, self.dec["remove"][u])
        d, new = int(st["dbid"]) if st["dbid"] else None, u in self.created
        in27 = bool(d and not new and self.ed(27).has(d))
        made = new or (in27 and self.ed(27).type(d) == 1)      # starts with nothing a player has
        sh = self.dec.get("repair_shift", {}).get(u)
        if sh:
            self.shift(rs, sh)
            self.count["records moved by your decision"] += 1
            self.log[u].append("career moved %+d" % int(sh["years"]))
        born = date_of(last_val(rs, "Pdob")) or (self.ed(27).dob(d) if in27 else None)
        old = age(born)
        mine, keep = self.attributes(u, d, new, rs, old)       # his changes for the end of the file
        if not keep:
            return
        sets_club = any(prop(r) == "Pcti" for r in rs)
        club = ref_id(last_val(rs, "Pcti"))
        free = sets_club and club is None
        career, spells, spells_new = self.grids(u, name, rs, new, club)
        if made:
            mine += self.home_grown(u, d, rs, career, born)
        for p in ("Pfna", "Psna", "Pcna", "Pfln"):
            el = last_val(rs, p)
            v = (el.get("value") if el is not None else None) or ""
            if split_glued(v) != v:
                mine.append(nrr.string_op(u, p, split_glued(v), self.rng))
                self.count["glued names split"] += 1
                self.log[u].append("%s -> %s" % (v, split_glued(v)))
        if not club and not free:
            club = next((s["club"] for s in spells or [] if s["left"] is None), None)
        if club and (sets_club or made):
            mine += self.contract(u, name, rs, club, spells, spells_new)
        if d in self.womens and not new:
            head = club_before_type(rs)
            if head:
                self.remove |= {id(r) for r in rs if prop(r) in ("Pcti", "Ptyp")}
                self.put.setdefault(id(rs[0]), [])[:0] = head
                self.count["club set before the change to player"] += 1
                self.log[u].append("at a women's team in FM27: club set before the change to player")
            else:
                self.hand.append((name, u, "at a women's team in FM27 and the file sets no club: he stays a non-player"))
        if club:
            country = self.namer.nation(club)
        else:                                                   # FM27's own club: the index files him under its nation
            if in27:
                self.namer.fetch([("person", d)])
            country = self.namer.person_nation(d) if in27 else None
        if not free and (club or country) and old is not None and old > ADULT and country not in USA:
            self.remove |= {id(r) for r in rs if prop(r) == "Pces"}
            mine.append(build.int_op(u, "Pces", FULL_TIME, self.rng))
            self.count["full-time contract"] += 1
        self.tail += mine

    def write(self, dest):
        out = []
        for r in list(self.lst):
            if prop(r) == "ADDR" and added_id(r) in self.gone:
                continue
            out += self.put.get(id(r), [])
            if id(r) not in self.remove:
                out.append(r)
        self.lst[:] = out + self.tail
        self.tree.write(dest, encoding="utf-8", xml_declaration=False)
        return len(self.lst)


def stamp_of(p):
    s = os.stat(p)
    return "%d %d" % (s.st_size, int(s.st_mtime))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("country")
    ap.add_argument("--dry-run", action="store_true", help="report, write nothing")
    ap.add_argument("--out", help="write a copy here; the country file and the statuses stay untouched")
    ap.add_argument("--only", type=lambda v: set(v.split(",")), help="these record ids alone (with --out or --dry-run)")
    a = ap.parse_args(argv)
    import writer_lock
    writer_lock.hold('fm27_repair')
    if a.only and not (a.out or a.dry_run):
        ap.error("--only needs --out or --dry-run: a partial repair of the country file would mark it done")
    trial = bool(a.dry_run or a.out)
    live, lc = paths.fm27_file(a.country), a.country.lower()
    wd = os.path.join(paths.WORK, "repair")
    os.makedirs(wd, exist_ok=True)
    pre, stamp = os.path.join(wd, "%s_prerepair.xml" % lc), os.path.join(wd, "%s.stamp" % lc)
    src = live
    if os.path.exists(stamp):
        if open(stamp).read() != stamp_of(live):
            raise SystemExit("%s changed since it was repaired. If that change must stay, delete %s and the "
                             "file is repaired as it is now." % (os.path.basename(live), stamp))
        src = pre                                               # repaired before: start from the copy
    elif not trial:
        shutil.copyfile(live, pre)

    with open(F.STATUS, encoding="utf-8") as fh:
        every = list(csv.DictReader(fh))
    people = [r for r in every if r["file"] == a.country and r["role"] == "player"
              and (not a.only or r["uid"] in a.only)
              # a player an earlier run of this script removed is judged again, from the copy
              and (r["status"] != "dropped" or r["obs"].startswith(MARK))]
    w = Repair(a.country, src)
    w.womens = at_womens_teams({int(r["dbid"]) for r in people if r["dbid"] and w.ed(27).has(int(r["dbid"]))
                                and w.ed(27).type(int(r["dbid"])) == 1})
    for k, st in enumerate(people, 1):
        progress.say("(%d/%d) repairing %s", k, len(people), st["name"] or st["uid"])
        w.player(st)
    w.namer.save()
    print("%s: %d players; %s" % (a.country, len(people), dict(w.count)))
    names = {r["uid"]: r["name"] for r in people}
    rep = ["# %s - repairs of 2026-12-15" % a.country, "", "Counts: %s" % dict(w.count), "", "## Removed", ""]
    rep += ["- %s (%s): %s" % (names.get(u, "second id of one above"), u, x) for u, x in w.gone.items()]
    rep += ["", "## For the user", ""] + ["- %s (%s): %s" % x for x in w.hand] + ["", "## Per player", ""]
    rep += ["- %s (%s): %s" % (names.get(u, u), u, "; ".join(x)) for u, x in w.log.items() if x and u not in w.gone]
    with open(os.path.join(wd, "%s_repair%s.md" % (lc, "_trial" if trial else "")), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rep) + "\n")
    if a.dry_run:
        return
    print("%d changes -> %s" % (w.write(a.out or live), a.out or live))
    if trial:
        return
    with open(stamp, "w") as fh:
        fh.write(stamp_of(live))
    for r in every:
        if r["file"] == a.country and r["uid"] in w.gone:
            r["status"], r["obs"] = "dropped", MARK + w.gone[r["uid"]]
    with open(F.STATUS, "w", encoding="utf-8", newline="") as fh:
        out = csv.DictWriter(fh, fieldnames=F.STATUS_COLS, lineterminator="\n", extrasaction="ignore")
        out.writeheader()
        out.writerows(every)


MARK = "removed by the 2026-12-15 repair: "

if __name__ == "__main__":
    main()
