"""FM27 finishing pass over one country file, run after fm27_purple (user's checks of
ten Spain players, 2026-12-10). Per kept player:

1. Careers written in the file (a created record, or a Clear on both grids):
   - a B-team spell followed by the first team's spell inside its last season (the
     same-season spread): the first team's spell starts when he joined the B team and
     the B spell runs to the end of its last season (Etxeberria, Real Sociedad B);
   - a spell nested inside another club's spell is a loan, except a B team of that
     club: its rows get On Loan (Enrique Montero at San Fernando);
   - the spell wins: the first row of each spell carries its Date Joined, the last
     row its Date Left, the rows in between neither (Caceres at Valencia). A B side
     with no spell of its own belongs to its parent's spell.
   Both grids are Cleared and rewritten only when something changed.
2. Days at club and nation (Pdcn) and Date When Moved To Based Nation (PCNj) from the
   final spells, as of the season's first day: the latest unbroken stay in the nation
   of his club (Caceres: Valencia, not Zaragoza).
3. Names by custom: Second Name = the first surname for a Spanish-speaking nationality,
   the last surname otherwise, for every record whose Second Name holds more than one
   surname (Javi Guerrero, Francisco / Javier Garcia Guerrero). The full name is kept.
4. Youth players (born 2005 or later, or listed in a squad sheet's youth tab):
   international caps, goals, youth caps and goals 0, debut and first-goal dates
   cleared, a positive PA turned into its negative code (Iban Salvador, Diego Llorente).
0. Records the user found built a season ahead (`legends/<country>_decisions.json`
   "shift": {uid: {"years": -1, "why": ...}}): every date of birth, contract and loan
   date and every playing-history and club-spell year moves by that many years, before
   anything else reads the record (Jorge and Daniel Bravo, France, 2026-12-11).
   "dob": {uid: {"date": "28/3/1996", "why": ...}} then sets the date of birth itself,
   on every Pdob change of the record, where the author's own does not fit the career
   (Jorge: 2007 against youth seasons from 2009, user 2026-12-11).
5. Achievements (real records, FM27's own): never shifted; one won in a season at or
   after the legend's shifted prime (2026 - career shift) is removed (Gabi).

The file as fm27_purple left it is kept in work/finish/<c>_prefinish.xml, so a rerun
never finishes twice. Report: work/finish/<c>_finish.md.
Usage: py -X utf8 scripts/fm27_finish.py Spain [--dry-run] [--only uid,uid]"""
import argparse, csv, datetime as dt, json, os, random, shutil, sys, unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "creator"))
import convert_edition as c          # noqa: E402
import clean_import as ci            # noqa: E402
import build                         # noqa: E402
import fm_names                      # noqa: E402
import fm26_install                  # noqa: E402
import paths                         # noqa: E402
import fm26_achievements as fa       # noqa: E402
import name_rebuilt_records as nrr   # noqa: E402
import progress                      # noqa: E402
import rebuild_lost_records as rlr   # noqa: E402

SEASON = 2026
YOUNG_FROM = 2005
S = 4294967297
fa.CACHE = os.path.join(ROOT, "creator", "cache", "fm27_achievements.json.gz")
fa.DB_DIR = fm26_install.db_dir(27)

# nationalities whose people carry the father's surname FIRST (user, 2026-12-10)
SPANISH = {"spain", "argentina", "mexico", "uruguay", "colombia", "chile", "peru", "paraguay",
           "bolivia", "ecuador", "venezuela", "costa rica", "honduras", "guatemala", "el salvador",
           "nicaragua", "panama", "cuba", "dominican republic", "puerto rico", "equatorial guinea"}
PARTICLES = {"de", "del", "la", "las", "los", "da", "das", "do", "dos", "di", "van", "von", "der", "y", "e",
             "san", "santa"}          # Isidoro San Jose: "San Jose" is one surname
SUFFIXES = {"junior", "jr", "jr.", "filho", "neto", "sobrinho", "segundo"}


def fold(s):
    return "".join(ch for ch in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(ch)).lower()


def units(full):
    """Name units: a particle joins the word after it, a suffix (Junior, Filho) the
    word before it - "Fernandez de la Pena" is two units, "Andrade Junior" one."""
    out, pend = [], []
    for w in full.split():
        if fold(w) in PARTICLES:
            pend.append(w)
            continue
        if fold(w) in SUFFIXES and out and not pend:
            out[-1] += " " + w
            continue
        out.append(" ".join(pend + [w]))
        pend = []
    if pend and out:
        out[-1] += " " + " ".join(pend)
    return out


def second_name(full, spanish):
    u = units(full)
    if len(u) < 2:
        return None
    if spanish:
        return u[-2] if len(u) >= 4 else u[1]
    return u[-1]


def D(t):
    return dt.date(t[2], t[1], t[0])


def T(d):
    return (d.day, d.month, d.year)


def tup(el):
    if el is None or el.tag != "date":
        return None
    t = tuple(int(x) for x in c.dtup(el))
    return None if t[2] <= 1901 else t


def date_el(t):
    return ET.Element("date", day=str(t[0]), month=str(t[1]), year=str(t[2]), time="0")


def as_dbid(x):
    x = int(x)
    return x // S if x >= 2 ** 32 else x


def prop(r):
    return c.rec_prop(r)


def uid_of(r):
    u = r.find('large[@id="db_unique_id"]')
    return u.get("value") if u is not None else None


def shift_record(rs, off):
    """Move one record's changes by `off` years, as the converter would have: the top
    dates (birth, contract, loan) and the grids under the ordered-produced rule, so a
    snapshot of a real database row stays where it is. Retirements, achievements and
    old values never move, and an expiry is not pulled back to the season being played
    (he would load as a free agent)."""
    for r in rs:
        p = prop(r)
        nv = r.find('*[@id="new_value"]')
        if p in c.TOP_DATE_PROPS and nv is not None and nv.tag == "date":
            if p == "Pcex" and int(nv.get("year")) + off <= SEASON:
                continue
            c.shift_top_date(nv, off)
    for gp in sorted(c.GRID_PROPS):
        c.convert_grid([r for r in rs if prop(r) == gp], off)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("country")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", type=lambda v: set(v.split(",")))
    a = ap.parse_args(argv)
    import writer_lock
    writer_lock.hold('fm27_finish')
    country = a.country
    lc = country.lower()
    path = paths.fm27_file(country)
    wd = os.path.join(ROOT, "work", "finish")
    os.makedirs(wd, exist_ok=True)
    pre, stamp = os.path.join(wd, "%s_prefinish.xml" % lc), os.path.join(wd, "%s.stamp" % lc)

    def stamp_of(p):
        s_ = os.stat(p)
        return "%d %d" % (s_.st_size, int(s_.st_mtime))
    if not (os.path.exists(stamp) and open(stamp).read() == stamp_of(path)):
        shutil.copyfile(path, pre)          # a new input: fm27_fix / fm27_purple ran since
    rng = random.Random(20261210 ^ sum(map(ord, country)))

    status = [r for r in csv.DictReader(open(os.path.join(ROOT, "legends", "fm27_status.csv"), encoding="utf-8"))
              if r["file"] == country and r["role"] == "player" and r["status"] != "dropped"]
    if a.only:
        status = [r for r in status if r["uid"] in a.only]
    mp = os.path.join(ROOT, "work", "%s_membership.json" % lc)
    mem = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
    tree = ET.parse(pre)
    lst = tree.getroot().find('list[@id="db_changes"]')
    changes = list(lst)
    created = set()
    ops = defaultdict(list)
    for r in changes:
        if prop(r) == "ADDR":
            for el in r.iter("large"):
                if el.get("id") == "db_unique_id":
                    created.add(el.get("value"))
        u = uid_of(r)
        if u is not None:
            ops[u].append(r)

    remove = set()                 # id() of ops dropped
    count = Counter()
    # ---- 0. records built a season ahead, by the user's decision ---------------
    dp = os.path.join(ROOT, "legends", "%s_decisions.json" % lc)
    shifts = (json.load(open(dp, encoding="utf-8")) if os.path.exists(dp) else {}).get("shift", {})
    for u, d in shifts.items():
        if ops.get(u):
            shift_record(ops[u], int(d["years"]))
            count["records moved by your decision"] += 1
    dobs = (json.load(open(dp, encoding="utf-8")) if os.path.exists(dp) else {}).get("dob", {})
    for u, d in dobs.items():
        day, mon, yr = (int(x) for x in d["date"].split("/"))
        hit = [r for r in ops.get(u, []) if prop(r) == "Pdob"
               and r.find('*[@id="new_value"]') is not None
               and r.find('*[@id="new_value"]').tag == "date"]
        for r in hit:
            nv = r.find('*[@id="new_value"]')
            nv.set("day", str(day)); nv.set("month", str(mon)); nv.set("year", str(yr))
        count["dates of birth set by your decision" if hit
              else "date of birth decisions with no Pdob change (not applied)"] += 1

    namer = fm_names.Names()
    import fm27_fix as F
    fm27 = F.Edition(27)
    nation_of = build.nation_resolver({})
    cal_cache = {}

    def cal(club):
        if club not in cal_cache:
            try:
                cal_cache[club] = build.is_calendar_club(club)
            except Exception:
                cal_cache[club] = False
        return cal_cache[club]

    def season_in(t, club):
        return t[2] if cal(club) or t[1] >= 7 else t[2] - 1

    def season_end(y, club):
        return (31, 12, y) if cal(club) else (30, 6, y + 1)

    put = {}                       # id() of an op -> ops written in its place
    tail = []
    log = defaultdict(list)
    name_changes, youth_done, ach_done, odd_names = [], [], [], []

    def last(rs, p):
        v = None
        for r in rs:
            if prop(r) == p:
                nv = r.find('*[@id="new_value"]')
                if nv is not None:
                    v = nv
        return v

    for k, st in enumerate(status, 1):
        u = st["uid"]
        rs = ops.get(u, [])
        name = st["name"] or u
        progress.say("(%d/%d) finishing %s", k, len(status), name)
        if not rs:
            continue
        d = int(st["dbid"]) if st["dbid"] else None
        new_rec = u in created
        plhs = [r for r in rs if prop(r) == "Plhs"]
        pnph = [r for r in rs if prop(r) == "Pnph"]
        cleared = lambda xs: any(c.parse_op(r)[0] == "3" for r in xs)
        spells = None

        # ---- 1. career grids ---------------------------------------------------
        if plhs and pnph and (new_rec or (cleared(plhs) and cleared(pnph))):
            rows = ci.replay(plhs)
            raw = c.replay_spells(pnph)
            ok = all(sp.get("team") and tup(sp.get("join")) for sp in raw) and rows
            if ok:
                spells = [{"club": as_dbid(sp["team"][1]), "join": tup(sp["join"]),
                           "left": tup(sp["left"]) if sp.get("left") is not None else None, "loan": False}
                          for sp in raw]
                if any(sp["left"] is not None and sp["left"] == (0, 0, 0) for sp in spells):
                    spells = None
        if spells:
            namer.fetch([("team", sp["club"]) for sp in spells]
                        + [("team", as_dbid(ci.club_key(r))) for r in rows if ci.club_key(r)])
            spells.sort(key=lambda s_: D(s_["join"]))
            orig = [dict(s_) for s_ in spells]
            parent = {}
            for cl in {sp["club"] for sp in spells} | {as_dbid(ci.club_key(r)) for r in rows if ci.club_key(r)}:
                p_ = namer.parent_of(cl)
                parent[cl] = as_dbid(p_) if p_ else None
            rclub = lambda r: as_dbid(ci.club_key(r)) if ci.club_key(r) else None
            # B team then first team inside the B team's last season
            for b in spells:
                pc = parent.get(b["club"])
                if not pc:
                    continue
                for f in spells:
                    if f["club"] != pc or not (D(f["join"]) > D(b["join"])):
                        continue
                    if b["left"] is not None and D(f["join"]) > D(b["left"]) + dt.timedelta(days=1):
                        continue
                    b_rows = [r for r in rows if rclub(r) == b["club"] and r["year"]
                              and season_in(b["join"], b["club"]) <= r["year"]]
                    if not b_rows:
                        continue
                    end = season_end(max(r["year"] for r in b_rows), b["club"])
                    if f["left"] is not None and D(end) > D(f["left"]):
                        end = f["left"]
                    f["join"] = b["join"]
                    b["left"] = end
                    log[u].append("B team: %s spell from %d/%d/%d, %s spell to %d/%d/%d"
                                  % ((namer.club(f["club"]),) + f["join"] + (namer.club(b["club"]),) + end))
            # loans: a spell inside another club's spell, B teams aside
            for s_ in spells:
                for p_ in spells:
                    # two sides of one club - B in A, or B and C in each other
                    # (Javi Guerrero's Real Madrid C inside Real Madrid B)
                    if p_ is s_ or p_["club"] == s_["club"] or parent.get(s_["club"]) == p_["club"] \
                            or parent.get(p_["club"]) == s_["club"] \
                            or (parent.get(s_["club"]) and parent.get(s_["club"]) == parent.get(p_["club"])):
                        continue
                    inside = D(p_["join"]) <= D(s_["join"]) and (
                        p_["left"] is None or (s_["left"] is not None and D(s_["left"]) <= D(p_["left"])))
                    same = p_["join"] == s_["join"] and p_["left"] == s_["left"]
                    if inside and not same:
                        s_["loan"] = True
            # rows take their spell's dates
            def window(sp):
                a_ = season_in(sp["join"], sp["club"])
                b_ = season_in(T(D(sp["left"]) - dt.timedelta(days=1)), sp["club"]) if sp["left"] else 9999
                return a_, max(a_, b_)
            own = defaultdict(list)
            for i, sp in enumerate(spells):
                own[sp["club"]].append(i)
            members = defaultdict(list)
            for r in rows:
                cl = rclub(r)
                cands = own.get(cl) or (own.get(parent.get(cl)) if cl else None) or []
                best = None
                for i in cands:
                    lo, hi = window(spells[i])
                    dist = 0 if lo <= r["year"] <= hi else min(abs(r["year"] - lo), abs(r["year"] - hi))
                    if dist <= 1 and (best is None or dist < best[0]):
                        best = (dist, i)
                if best:
                    members[best[1]].append(r)
            changed_rows = False
            for i, rs_ in members.items():
                sp = spells[i]
                rs_.sort(key=lambda r: (r["year"], r["yror"] or 0))
                for j, r in enumerate(rs_):
                    want_j = date_el(sp["join"]) if j == 0 else None
                    want_l = date_el(sp["left"]) if (j == len(rs_) - 1 and sp["left"]) else None
                    for f, want in (("join", want_j), ("leaving", want_l)):
                        have = tup(r[f]) if r[f] is not None else None
                        if have != (tup(want) if want is not None else None):
                            r[f] = want
                            changed_rows = True
                    if sp["loan"] and not r["onln"] and rclub(r) == sp["club"]:
                        r["onln"] = True
                        changed_rows = True
                        log[u].append("on loan: %s %d" % (namer.club(sp["club"]), r["year"]))
            changed_spells = [(s_["club"], s_["join"], s_["left"]) for s_ in spells] != \
                             [(s_["club"], s_["join"], s_["left"]) for s_ in orig]
            if changed_rows:
                new = ci.emit_rows(u, rows, int(build.BUILD))
                for r in plhs:
                    remove.add(id(r))
                put.setdefault(id(plhs[0]), []).extend(new)
                count["playing history rewritten"] += 1
                log[u].append("row dates from the spells")
            if changed_spells:
                new = build.emit_pnph(u, [dict(s_) for s_ in spells], rng)
                for r in pnph:
                    remove.add(id(r))
                put.setdefault(id(pnph[0]), []).extend(new)
                count["club spells rewritten"] += 1

            # ---- 2. days at club / nation, date moved to the nation -------------
            opened = [s_ for s_ in spells if s_["left"] is None and not s_["loan"]] or \
                     [s_ for s_ in spells if s_["left"] is None]
            if opened:
                cur = opened[-1]
                until = (1, 1, SEASON) if cal(cur["club"]) else (1, 7, SEASON)
                nd = lambda t: T(D(t) + dt.timedelta(days=1))
                cdays, ndays, _unk = build.days_at([dict(s_, left=nd(s_["left"]) if s_["left"] else None)
                                                    for s_ in spells], until, nation_of)
                for r in rs:
                    if prop(r) == "Pdcn":
                        remove.add(id(r))
                tail.extend(build.emit_pdcn(u, list(cdays.items()) + list(ndays.items()), rng))
                cnj = build.nation_join(spells, cur["club"], cur["join"], nation_of)
                tail.append(build.date_op(u, "PCNj", cnj, rng))
                count["days at club/nation"] += 1
                log[u].append("days: %s; moved to nation %d/%d/%d" % (
                    ", ".join("%s %d" % (namer.club(k_) or k_, v) for k_, v in cdays.items()), *cnj))

        # ---- 3. names by custom -------------------------------------------------
        sna, fna, fln = last(rs, "Psna"), last(rs, "Pfna"), last(rs, "Pfln")
        sna = sna.get("value") if sna is not None else None
        fna = fna.get("value") if fna is not None else None
        fln = fln.get("value") if fln is not None else None
        if sna and fna and len(units(sna)) > 1:      # no first name: the second is his whole name (Lopez Ufarte)
            nat = None
            pn = last(rs, "Pnti")
            if pn is not None:
                ids_ = [e.get("value") for e in pn.iter() if e.get("id") in ("DBID", "Nnat") and e.get("value")]
                nat = as_dbid(ids_[0]) if ids_ else None
            if nat is None and d and fm27.has(d):
                nat = (fm27.birth_block(d) or {}).get("nation")
            nname = None
            if nat:
                namer.fetch([("nation", nat)])
                nname = (namer.entry("nation", nat) or {}).get("n")
            full = fln or " ".join(x for x in (fna, sna) if x)
            # the surname he is KNOWN by wins: his common name names it (Albano
            # Bizzarri, not Benjamin; Diego Costa, not da Silva; Javi Guerrero).
            # Only with no common name to read does the custom decide, and an
            # unknown nationality takes the file's own country's custom.
            cna = last(rs, "Pcna")
            known = cna.get("value") if cna is not None else None
            if not known and d:
                for ed_ in (fm27, F.Edition(26)):
                    if ed_.has(d):
                        known = ed_.names(d).get("Pcna")
                        break
            if not known and d and not new_rec:
                known = namer.person(d)
            kw = {fold(w) for w in (known or "").replace("-", " ").split()}
            hit = [x for x in units(sna) if fold(x.split()[-1]) in kw]
            spanish = fold(nname or country) in SPANISH
            want = hit[-1] if hit else second_name(" ".join(x for x in (fna, sna) if x), spanish)
            # left alone: a surname his common name holds whole (Lopez Ufarte), and a
            # field that is not a name at all - a joke or note the author typed
            # ("Menos pantara que Nuha Marong", "(Oscar gonzalez marcos)")
            if len(hit) == len(units(sna)) or "(" in sna or len(units(sna)) > 3 or any(
                    w[:1].islower() and fold(w) not in PARTICLES for w in sna.split()):
                want = None
                if not len(hit) == len(units(sna)):
                    odd_names.append((name, fna, sna))
            if want and want != sna:
                tail.append(nrr.string_op(u, "Psna", want, rng))
                if not fln:
                    tail.append(nrr.string_op(u, "Pfln", full, rng))
                name_changes.append((name, fna, sna, want, nname or "?"))
                count["second name by custom"] += 1

        # ---- 4. youth players ---------------------------------------------------
        born = tup(last(rs, "Pdob"))
        if born is None and d and fm27.has(d):
            born = fm27.dob(d)
        youth_tab = (mem.get(u) or {}).get("how") == "youth"
        if (born and born[2] >= YOUNG_FROM) or youth_tab:
            caps = fm27.intl_caps(d) if (d and not new_rec and fm27.has(d)) else None
            vals = {p_: (int(last(rs, p_).get("value")) if last(rs, p_) is not None
                         and (last(rs, p_).get("value") or "").lstrip("-").isdigit() else None)
                    for p_ in ("Piap", "Pigl", "Puia", "Puig")}
            for p_, i in zip(("Piap", "Pigl", "Puia", "Puig"), range(4)):
                if vals[p_] is None and caps:
                    vals[p_] = caps[i]
            dates = [tup(last(rs, p_)) for p_ in ("Pidd", "Pigd")]
            if any(v for v in vals.values()) or any(dates):
                for p_, v in vals.items():
                    tail.append(build.int_op(u, p_, 0, rng, odvl=v or 0))
                for p_ in ("Pidd", "Pigd"):
                    tail.append(build.scalar_op(u, p_, ET.Element("null"), rng))
                youth_done.append((name, vals))
                count["youth: international data cleared"] += 1
            pa = None
            for r in rs:
                if prop(r) in ("PPAB", "PPAR"):
                    nv = r.find('*[@id="new_value"]')
                    if nv is not None and (nv.get("value") or "").lstrip("-").isdigit():
                        pa = int(nv.get("value"))
            if pa is None and d and fm27.has(d):
                pa = fm27.ca_pa(d)[1]
            if pa and pa > 0:
                code = F.negative_pa(pa)
                tail.append(build.int_op(u, "PPAB", code, rng, odvl=pa))
                log[u].append("youth: PA %d -> %d" % (pa, code))
                count["youth: negative PA"] += 1

        # ---- 5. achievements after the shifted prime -----------------------------
        if d and not new_rec and fm27.has(d) and not any(prop(r) == "Pacl" and c.parse_op(r)[0] == "3"
                                                       for r in rs):
            b27 = fm27.dob(d)
            if born and b27:
                shift = born[2] - b27[2]
                rows_a = fa.rows(d)
                prime = SEASON - shift
                seas = lambda x: fa.season_of(x, bool(x["team"]) and cal(x["team"]))
                gone = [x for x in rows_a if seas(x) >= prime]
                if gone:
                    import fix as cfix
                    for r in rs:
                        if prop(r) == "Pacl":
                            remove.add(id(r))
                    tail.extend(cfix.achievement_ops(int(u), [x for x in rows_a if seas(x) < prime], rng))
                    ach_done.append((name, shift, len(gone), len(rows_a)))
                    count["achievements after the prime removed"] += 1

    # ---- 6. changes FM27 can never take (user's probe, 2026-12-10) -------------
    # weight: FM26/27 have no such field (the FM24 Pwes shows as a failed "Created")
    for r in changes:
        if prop(r) == "Pwes":
            remove.add(id(r))
            count["weight changes dropped (no such field in FM27)"] += 1
    # a record this file creates holds no rows the old editions' deletes and cell
    # edits could find: an edit of a grid nothing in the file has added a row to yet
    # always fails (Victor Munoz's FM15 favourite people and clubs)
    for u in created:
        rows_in = set()
        for r in ops.get(u, []):
            p_ = prop(r)
            if p_ in ("ADDR", None):
                continue
            nv = r.find('*[@id="new_value"]')
            ls = nv.find('integer[@id="lsop"]') if nv is not None and nv.tag == "record" else None
            if nv is not None and nv.tag == "list":
                rows_in.add(p_)
            if ls is None:
                continue
            if ls.get("value") in ("0", "3"):
                rows_in.add(p_)
            elif p_ not in rows_in and ls.get("value") in ("1", "2", "4"):
                remove.add(id(r))
                count["grid edits with no row to land on dropped (created records)"] += 1
    # FM27 made him a non-player and the author's own type change sits after his
    # attribute edits, which then land on a staff record and fail (Gabi): one type
    # change at the head of his changes, the author's dropped
    for st in status:
        u, d = st["uid"], (int(st["dbid"]) if st["dbid"] else None)
        rs = ops.get(u, [])
        if not d or u in created or not rs or not fm27.has(d) or fm27.type(d) != 1:
            continue
        ty = [i for i, r in enumerate(rs) if prop(r) == "Ptyp"]
        if not ty or ty[0] == 0:
            continue
        if not any((prop(r) or "").startswith(("PD", "PM")) or prop(r) in ("PCAB", "PPAB", "Psnu")
                   for r in rs[:ty[0]] if id(r) not in remove):
            continue
        first = next(r for r in rs if id(r) not in remove)
        for i in ty:
            remove.add(id(rs[i]))
        put.setdefault(id(first), []).insert(0, rlr.type_change(int(u), rng))
        log[u].append("type change moved before his attribute edits")
        count["type change moved first"] += 1

    print("%s: %d players; %s" % (country, len(status), dict(count)))
    rep = ["# %s - FM27 finishing pass" % country, "", "Counts: %s" % dict(count), "",
           "## Second names changed (nationality decides the custom)", "",
           "| player | first | second was | second now | nation |", "|---|---|---|---|---|"]
    rep += ["| %s | %s | %s | %s | %s |" % x for x in name_changes]
    rep += ["", "## Names left alone - not a name, fix by hand", ""]
    rep += ["- %s: first %s, second %s" % x for x in odd_names]
    rep += ["", "## Youth players: international data cleared", ""]
    rep += ["- %s: was %s" % (n, v) for n, v in youth_done]
    rep += ["", "## Achievements removed (season at or after 2026 - shift)", ""]
    rep += ["- %s: shift %+d, %d of %d removed" % x for x in ach_done]
    rep += ["", "## Per player", ""]
    by_uid = {s_["uid"]: s_["name"] for s_ in status}
    for u, xs in log.items():
        rep.append("- %s (%s): %s" % (by_uid.get(u) or u, u, "; ".join(xs)))
    open(os.path.join(wd, "%s_finish.md" % lc), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    if a.dry_run:
        return
    out = []
    for r in changes:
        if id(r) in put:
            out.extend(put[id(r)])
        if id(r) in remove:
            continue
        out.append(r)
    out.extend(tail)
    for r in list(lst):
        lst.remove(r)
    lst.extend(out)
    tree.write(path, encoding="unicode", xml_declaration=False)
    open(stamp, "w").write(stamp_of(path))
    print("finished in place: %s (%d -> %d changes); report work/finish/%s_finish.md"
          % (path, len(changes), len(out), lc))


if __name__ == "__main__":
    main()
