"""The full sheet: a players-for-script workbook that also carries everything the editor's
person panel holds - names, looks, personality, position ratings, attributes, one Yes/No column
per preferred move, job preferences - and a Relations tab (clubs, people, languages).

`create_legends.py` reads it as .xlsx (or as a CSV of its Players tab, without the relations).
The career still comes from Season and Website, exactly as for the simple sheet; what is typed
here is written after it and wins over what the sources gave. An EMPTY cell writes nothing.

Codes and lists: the FM27 editor's own field definitions (editor.fmf, 2026-12-24). Shapes: the
changes of the Legends files. Job preferences and U21 figures follow the definitions only.
"""
import datetime
import re
import xml.etree.ElementTree as ET

NAMES = {
    "First Name": "Pfna", "Second Name": "Psna", "Common Name": "Pcna", "Full Name": "Pfln"}
PERSONALITY = {
    "Adaptability": "Pada", "Ambition": "Pamb", "Controversy": "Pcvy", "Loyalty": "Ploy",
    "Pressure": "Ppre", "Professionalism": "Ppro", "Sportsmanship": "Pspo", "Temperament": "Ptem"}
POSITIONS = {
    "GK": "Pgoa", "DL": "Pdls", "DC": "Pdce", "DR": "Pdrs", "WBL": "Pwbl", "WBR": "Pwbr", "DM": "Pdmc",
    "ML": "Pmls", "MC": "Pmce", "MR": "Pmrs", "AML": "Paml", "AMC": "Pamc", "AMR": "Pamr", "ST": "Pace"}
# written as strings, the shape the Legends files carry
ATTRIBUTES = {
    "Left Foot": "PDlf", "Right Foot": "PDri", "Corners": "PDcs", "Crossing": "PDcr", "Dribbling": "PDdr",
    "Finishing": "PDfn", "First Touch": "PDft", "Free Kicks": "PDfk", "Heading": "PDhd",
    "Long Shots": "PDls", "Long Throws": "PDlt", "Marking": "PDmr", "Passing": "PDps",
    "Penalty Taking": "PDpn", "Tackling": "PDtk", "Technique": "PDtc", "Aggression": "PDag",
    "Anticipation": "PDan", "Bravery": "PDbr", "Composure": "PDcp", "Concentration": "PDcc",
    "Decisions": "PDdc", "Determination": "PDde", "Flair": "PDfl", "Leadership": "PDld",
    "Off The Ball": "PDmv", "Positioning": "PDpt", "Team Work": "PDtm", "Vision": "PDvs",
    "Work Rate": "PDwr", "Acceleration": "PDac", "Agility": "PDal", "Balance": "PDbl",
    "Jumping Reach": "PDjm", "Natural Fitness": "PDnf", "Pace": "PDpc", "Stamina": "PDsm",
    "Strength": "PDst", "Aerial Ability": "PDae", "Command Of Area": "PDca", "Communication": "PDcm",
    "Eccentricity": "PDec", "Handling": "PDhn", "Kicking": "PDkc", "One On Ones": "PDoo",
    "Reflexes": "PDrf", "Rushing Out (Tendency)": "PDro", "Tendency To Punch": "PDtp", "Throwing": "PDth",
    "Consistency": "PDcy", "Dirtiness": "PDdt", "Important Matches": "PDim", "Injury Proneness": "PDij",
    "Versatility": "PDvt"}
MOVES = {
    "Runs With Ball Down Left": "PMrl", "Runs With Ball Down Right": "PMrr",
    "Runs With Ball Through The Centre": "PMrc", "Gets Into Opposition Area": "PMoa",
    "Moves Into Channels": "PMmc", "Gets Forward Whenever Possible": "PMgf",
    "Plays Short Simple Passes": "PMss", "Tries Killer Balls Often": "PMkb", "Shoots From Distance": "PMsl",
    "Shoots With Power": "PMsp", "Places Shots": "PMps", "Curls Ball": "PMcb",
    "Likes To Round Keeper": "PMrk", "Likes To Try To Break Offside Trap": "PMot",
    "Argues With Officials": "PMao", "Likes To Lob Keeper": "PMlk", "Plays No Through Balls": "PMnt",
    "Dwells On Ball": "PMdb", "Arrives Late In Opposition Area": "PMaa",
    "Tries To Play Way Out Of Trouble": "PMpw", "Stays Back At All Times": "PMsb",
    "Dives Into Tackles": "PMdt", "Does Not Dive Into Tackles": "PMnd",
    "Hits Free Kicks With Power": "PMfp", "Runs With Ball Often": "PMro", "Runs With Ball Rarely": "PMbr",
    "Tries Long Range Free Kicks": "PMlr", "Cuts Inside From Both Wings": "PMci",
    "Comes Deep To Get Ball": "PMcd", "Hugs Line": "PMhl",
    "Looks For Pass Rather Than Attempting To Score": "PMlp", "Marks Opponent Tightly": "PMmt",
    "Plays With Back To Goal": "PMbg", "Possesses Long Flat Throw": "PMlf", "Stops Play": "PMst",
    "Tries First Time Shots": "PMft", "Plays One-Twos": "PM12", "Dictates Tempo": "PMdi",
    "Attempts Overhead Kicks": "PMok", "Knocks Ball Past Opponent": "PMpo",
    "Avoids Using Weaker Foot": "PMaw", "Tries Long Range Passes": "PMrp",
    "Likes To Switch Ball To Wide Areas": "PMof", "Penalty Box Player": "PMbp",
    "Uses Long Throw To Start Counter Attacks": "PMul", "Refrains From Taking Long Shots": "PMrf",
    "Cuts Inside From Left Wing": "PMcl", "Cuts Inside From Right Wing": "PMcr",
    "Likes Ball Played Into Feet": "PMb2", "Crosses Early": "PMce", "Bring Ball Out of Defence": "PMbb",
    "Uses Outside Of Foot": "PMoo", "Winds Up Opponents": "PMWu",
    "Moves Ball To Right Foot Before Dribble Attempt": "PMMR",
    "Moves Ball To Left Foot Before Dribble Attempt": "PMML", "Tries Tricks": "PMtt",
    "Gets Crowd Going": "PMGc", "Likes To Beat Opponent Repeatedly": "PMBM",
    "Demands to Take Free Kicks": "PMdf", "Demands to Take Penalties": "PMdp",
    "Plays Ball With Feet": "PMpf"}
JOBS = {
    "Job: Manager": "PPmn", "Job: Assistant Manager": "PPam", "Job: Coach": "PPco",
    "Job: Goalkeeping Coach": "PPgk", "Job: Fitness Coach": "PPfc", "Job: Physio": "PPph",
    "Job: Scout": "PPsc", "Job: Head of Youth Development": "PPhy", "Job: Director of Football": "PPdf",
    "Job: Technical Director": "PPtd", "Job: Chairperson": "PPch", "Job: Draft Allocations": "PPda",
    "Job: Sports Scientist": "PPss", "Job: Set Piece Coach": "PPpc", "Job: Loan Manager": "PPpd"}
ETHNICITY = {
    "Northern European": 0, "Mediterranean/Hispanic": 1, "North African/Middle Eastern": 2,
    "African/Caribbean": 3, "Asian": 4, "South East Asian": 5, "Pacific Islander": 6, "Native American": 7,
    "Native Australian": 8, "Mixed Race": 9, "East Asian": 10}
HAIR_COLOUR = {
    "Black": 0, "Blond(e)": 1, "Brown": 2, "Grey": 3, "Light Blond(e)": 4, "Light Brown": 5, "Red": 6}
HAIR_LENGTH = {
    "Bald": 0, "Short": 1, "Medium": 2, "Long": 3}
BODY_TYPE = {
    "Ectomorph": 1, "Ecto-Mesomorph": 2, "Mesomorph": 3, "Meso-Endomorph": 4, "Endomorph": 5}
SKIN_TONE = {"Skin Tone %d" % (i + 1): i for i in range(20)}       # the editor shows the code plus one

# header -> (code, lowest, highest) or (code, {option: value})
FIGURES = {"Height": ("Phes", 100, 230), "Preferred Number": ("Ppsq", 1, 99), "Wage": ("Pcwg", 0, 3500000),
           "Int Apps": ("Piap", 0, 255), "Int Goals": ("Pigl", 0, 255),
           "U21 Apps": ("Puia", 0, 255), "U21 Goals": ("Puig", 0, 255),
           "Body Type": ("Pbdt", BODY_TYPE), "Ethnicity": ("Peth", ETHNICITY), "Skin Tone": ("Pskt", SKIN_TONE),
           "Hair Colour": ("Phcl", HAIR_COLOUR), "Hair Length": ("Phln", HAIR_LENGTH)}
FIGURES.update({h: (code, 0, 20) for t in (PERSONALITY, JOBS) for h, code in t.items()})
SECOND_NATIONS, CITY = "Second Nations", "City Of Birth"
# the simple sheet's columns, the two the workbook calculates, and its notes on each row
SIMPLE = {"position", "name", "nation", "team", "team id", "season", "website", "exists", "alternatewebsite",
          "ca", "pa", "cr", "hr", "wr", "dob", "id", "rca", "ca - rca",
          "created", "country tab", "profile from", "xml file"}
YES, NO = {"yes", "y", "s", "sim", "true", "1", "x"}, {"no", "n", "nao", "não", "false", "0"}

CLUB_REASONS = {"Supporter": 1, "Player": 2, "Manager": 3, "Backroom Staff": 4}
PERSON_REASONS = {"Parent": 1, "Sibling": 2, "Child": 3, "Relation": 4, "Teammate": 5, "Manager": 6,
                  "Player": 7, "Backroom Staff": 8, "Idol": 9, "Friend": 10}
# kind -> (grid, column name, column id, reference key, reasons)
KINDS = {"favourite club": ("Pfvc", "club", "1668052322", "Cclu", CLUB_REASONS),
         "disliked club": ("Pdsc", "club", "1668052322", "Cclu", None),
         "favourite person": ("Pfvp", "pers", "1885696627", "Pers", PERSON_REASONS),
         "disliked person": ("Pdsp", "pers", "1885696627", "Pers", None)}
ROW_ID, VAL_ID, OLVL_ID = "1853322860", "1986096245", "1869379180"
LEVEL_COL, REASON_COL = "1818588773", "1920099681"
UNIQUE = 4294967297                      # a database record's unique id is its DBID times this


# ------------------------------------------------------------ reading ------

def cell(v):
    """A workbook cell as the text a CSV would hold: 14.0 -> 14, a date -> d/m/yyyy."""
    if v is None:
        return ""
    if isinstance(v, datetime.datetime):
        return "%d/%d/%d" % (v.day, v.month, v.year)
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v).strip()


def table(ws):
    rows = list(ws.iter_rows(values_only=True))
    head = [cell(h) for h in rows[0]] if rows else []
    out = [{h: cell(v) for h, v in zip(head, r) if h} for r in rows[1:]]
    return [r for r in out if any(r.values())]


def read_workbook(path):
    """(players, relations) of the workbook: its Players tab, or the first one, and Relations."""
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    players = table(wb["Players"] if "Players" in wb.sheetnames else wb.worksheets[0])
    # the RCA formulas run down to row 500: a row counts only with a name
    players = [r for r in players if next((v for k, v in r.items() if k.strip().lower() == "name"), "")]
    return players, table(wb["Relations"]) if "Relations" in wb.sheetnames else []


def attach_relations(raw_rows, relations):
    """Each Relations row put on its player, by name. Returns what matches nobody, or two people."""
    lost = []
    for rel in relations:
        name = rel.get("Player", "")
        mine = [r for r in raw_rows if r.get("Name", "") == name]
        if len(mine) != 1:
            lost.append("Relations: %r (%s) %s - not written."
                        % (name, rel.get("Kind", ""), "matches %d players" % len(mine) if mine else "is not a player of this sheet"))
        else:
            mine[0].setdefault("_relations", []).append(rel)
    return lost


def parse(raw):
    """{"set": {code: value}, "positions", "attributes", "moves", "names", "second_nations",
    "city", "relations", "problems"} from a sheet row, or None for a row of the simple sheet.
    A value off its scale is a problem to report and is not written."""
    by = {str(k or "").strip().lower(): cell(v) for k, v in raw.items() if k != "_relations"}
    relations = raw.get("_relations") or []
    known = set(SIMPLE)
    problems = []
    full = {"set": {}, "positions": {}, "attributes": {}, "moves": {}, "names": {}, "second_nations": [],
            "city": "", "relations": relations, "problems": problems}

    def get(header):
        known.add(header.lower())
        return by.get(header.lower(), "")

    def number(header, lo, hi):
        v = get(header)
        if not v:
            return None
        if not re.fullmatch(r"-?\d+", v) or not lo <= int(v) <= hi:
            problems.append("%s %r is not a whole number from %d to %d - not written." % (header, v, lo, hi))
            return None
        return int(v)

    for header, spec in FIGURES.items():
        if isinstance(spec[1], dict):
            v = get(header)
            option = next((o for k, o in spec[1].items() if k.lower() == v.lower()), None)
            if v and option is None:
                problems.append("%s %r is not one of the editor's options - not written." % (header, v))
        else:
            option = number(header, *spec[1:])
        if option is not None:
            full["set"][spec[0]] = option
    for part, columns in (("positions", POSITIONS), ("attributes", ATTRIBUTES)):
        for header, code in columns.items():
            v = number(header, 0, 20)
            if v is not None:
                full[part][code] = v
    for header, code in MOVES.items():
        v = get(header).lower()
        if v in YES or v in NO:
            full["moves"][code] = v in YES
        elif v:
            problems.append("%s %r is neither Yes nor No - not written." % (header, v))
    for header, code in NAMES.items():
        if get(header):
            full["names"][code] = get(header)
    full["second_nations"] = [x.strip() for x in get(SECOND_NATIONS).split(",") if x.strip()]
    full["city"] = get(CITY)
    if not any(full[k] for k in full if k != "problems") and not problems:
        return None
    # a mistyped header would otherwise lose its whole column in silence
    problems += ["Column %r is not one the creator knows - not read." % k for k in by
                 if k and k not in known and by[k] and not re.search(r"website|link|\burls?\b", k)]
    return full


# ------------------------------------------------------------ writing ------

def ref_id(text):
    """The unique id of a club or person given by DBID or by its long id."""
    n = int(text)
    return n if n >= 2 ** 32 else n * UNIQUE


def relation_ops(uid, kind, ref, level, reason, rng):
    """One row of a relations grid: insert, set who, then reason and level. Every cell change cites
    the row as it then stands (a new one reads level 100, reason 1), or the editor drops it."""
    import build
    grid, col, col_id, key, reasons = KINDS[kind]
    state = {"leve": 100, "ref": None, "rrea": 1}

    def wrap(nv):
        return build.grid_wrap(uid, grid, nv, rng)

    def change(column, value_el):
        nv = ET.Element("record", id="new_value")
        ET.SubElement(nv, "unsigned", id="id", value=column)
        nv.append(value_el)
        ET.SubElement(nv, "integer", id="lsop", value="1")
        o = ET.SubElement(nv, "record", id="olvl")
        ET.SubElement(o, "unsigned", id="id", value=OLVL_ID)
        ET.SubElement(o, "integer", id="leve", value=str(state["leve"]))
        if state["ref"] is None:
            ET.SubElement(o, "null", id=col)
        else:
            r = ET.SubElement(o, "record", id=col)
            ET.SubElement(r, "unsigned", id="id", value=col_id)
            ET.SubElement(r, "large", id=key, value=str(state["ref"]))
        if col == "pers":
            ET.SubElement(o, "boolean", id="perm", value="false")
        if reasons:
            ET.SubElement(o, "integer", id="rrea", value=str(state["rrea"]))
        return wrap(nv)

    nv = ET.Element("record", id="new_value")
    ET.SubElement(nv, "unsigned", id="id", value=ROW_ID)
    ET.SubElement(nv, "integer", id="lsop", value="0")
    ops = [wrap(nv)]
    v = ET.Element("record", id="value")
    ET.SubElement(v, "unsigned", id="id", value=VAL_ID)
    ET.SubElement(v, "large", id=key, value=str(ref))
    if ref % UNIQUE == 0:                # a created person's DBID is the editor's, not ours to know
        ET.SubElement(v, "integer", id="DBID", value=str(ref // UNIQUE))
    ops.append(change(col_id, v))
    state["ref"] = ref
    if reasons and reason != state["rrea"]:
        ops.append(change(REASON_COL, ET.Element("integer", id="value", value=str(reason))))
        state["rrea"] = reason
    if level != state["leve"]:
        ops.append(change(LEVEL_COL, ET.Element("integer", id="value", value=str(level))))
    return ops


def _relations(uid, rows, nation, rng, flags):
    import build
    ops, written = [], []
    for r in rows:
        kind, who, fid = r.get("Kind", "").lower(), r.get("Who", ""), r.get("FM id", "")
        level, reason = r.get("Level", ""), r.get("Reason", "")
        what = "%s %s" % (r.get("Kind", "") or "relation", who or fid or "-")

        def refuse(why):
            flags.append("Relations: %s - %s. Not written." % (what, why))

        top = 10 if kind == "language" else 100
        if level and not (level.isdigit() and int(level) <= top):
            refuse("level %r is not from 0 to %d" % (level, top))
            continue
        level = int(level) if level else top
        if fid and not fid.isdigit():
            refuse("FM id %r is not a number" % fid)
            continue
        if kind == "language":
            if not fid:
                refuse("a language needs its FM id")
                continue
            from fm27_fix import language_ops
            ops += language_ops(uid, [(int(fid), level)], rng)
            written.append("language %s at %d" % (who or fid, level))
            continue
        if kind not in KINDS:
            refuse("the kind is not one of %s, language" % ", ".join(KINDS))
            continue
        reasons = KINDS[kind][4]
        code = next((v for k, v in (reasons or {}).items() if k.lower() == reason.lower()), None)
        if reasons and code is None:
            # the editor's own default for a person is Parent
            refuse("the reason %r is not one of %s" % (reason, ", ".join(reasons)))
            continue
        if not fid and kind.endswith("club"):
            cache = build._club_cache()
            hit = build.club_for(who, None, nation, cache) if who else None
            build._club_cache_save(cache)
            if hit:
                fid = str(hit["id"])
                if hit.get("weak"):
                    flags.append("CHECK relation: %r matched only loosely to %s (FM id %s)." % (who, hit["name"], fid))
        if not fid:
            refuse("no FM id" if kind.endswith("person") else "the club did not resolve, give its FM id")
            continue
        ops += relation_ops(uid, kind, ref_id(fid), level, code, rng)
        written.append("%s at %d%s" % (what.lower() if not who else "%s %s" % (kind, who), level,
                                       " (%s)" % reason if reasons else ""))
    return ops, written


def prop(op):
    p = op.find("unsigned[@id='property']")
    return int(p.get("value")).to_bytes(4, "big").decode("latin1") if p is not None else None


# what the sources could not give and the sheet does: the report no longer asks for it
ANSWERED = {"Phes": ("No height in any source",), "Peth": ("No country of birth in the sources",),
            "Pcbi": ("City of birth", "No place of birth"),
            "Piap": ("No NFT page: international caps",)}


def apply(ops, uid, full, rng, flags, nation=None, created=True):
    """The creator's `ops` with the sheet's own values: its changes for the same scalar fields go,
    the sheet's come last, after the club and the type change. Returns (ops, report lines)."""
    if not full:
        return ops, []
    import build
    import name_rebuilt_records as nrr
    import repair_type_change as rtc
    from create_legends import FIFA_CODES
    flags.extend(full["problems"])
    new, lines, mine = [], [], set()

    for code, text in full["names"].items():
        new.append(nrr.string_op(uid, code, text, rng))
        mine.add(code)
    if full["names"]:
        lines.append("Names: " + ", ".join(full["names"].values()))
        plain = "%s %s" % (full["names"].get("Pfna"), full["names"].get("Psna"))
        if "Pcna" not in mine:           # the source's "common name" that is only first and second
            ops = [o for o in ops if not (prop(o) == "Pcna" and o.find("*[@id='new_value']").get("value") == plain)]
    if full["city"]:
        city = int(full["city"]) if full["city"].isdigit() else build.city_id(full["city"], nation)
        if isinstance(city, int):
            new.append(build.city_op(uid, city, rng))
            mine.add("Pcbi")
            lines.append("City of birth: %s (%d)" % (full["city"], city))
        else:
            flags.append(city.replace("left unset", "not written from the sheet"))
    if full["second_nations"]:
        names = [build.fm_nation(FIFA_CODES.get(n.upper(), n)) for n in full["second_nations"]]
        ids = rtc.nation_ids(names)
        for n in names:
            if ids.get(n):
                new.append(nrr.second_nation_op(uid, ids[n], rng))
                lines.append("Second nation: %s" % n)
            else:
                flags.append("Second nation %r did not resolve - not written." % n)
    for code, v in full["set"].items():
        new.append(build.int_op(uid, code, v, rng))
        mine.add(code)
    if full["positions"]:
        # 20s first: the editor rates a new player 20 at centre back the moment another position
        # is set while none is at 20 (Adrien Silva; four of the RCA test players, 2026-12-25)
        rated = sorted(((c, v) for c, v in full["positions"].items() if v or not created), key=lambda x: -x[1])
        new += [build.int_op(uid, c, v, rng) for c, v in rated]
        if created:
            mine |= set(POSITIONS.values())
            if not rated or rated[0][1] < 20:
                flags.append("No position is rated 20: the editor will rate him 20 at centre back - check him there.")
        label = {c: h for h, c in POSITIONS.items()}
        lines.append("Positions: " + ", ".join("%s %d" % (label[c], v) for c, v in rated))
    for code, v in full["attributes"].items():
        new.append(build.scalar_op(uid, code, ET.Element("string", value=str(v)), rng, ET.Element("string", value="0")))
        mine.add(code)
    if full["attributes"]:
        missing = [h for h, c in ATTRIBUTES.items() if c not in full["attributes"]]
        lines.append("Attributes: %d of %d%s" % (len(full["attributes"]), len(ATTRIBUTES),
                                                 "; empty: " + ", ".join(missing) if missing else ""))
    moves = {c: v for c, v in full["moves"].items() if v or not created}     # a new player has none to switch off
    for code, v in moves.items():
        new.append(build.scalar_op(uid, code, ET.Element("boolean", value="true" if v else "false"), rng,
                                   ET.Element("boolean", value="false" if v else "true")))
        mine.add(code)
    on = [h for h, c in MOVES.items() if moves.get(c)]
    if on:
        lines.append("Preferred moves: " + ", ".join(on))
    if full["set"]:
        label = {spec[0]: h for h, spec in FIGURES.items()}
        lines.append("Other fields: " + ", ".join("%s %s" % (label[c], v) for c, v in full["set"].items()))
    rel, written = _relations(uid, full["relations"], nation, rng, flags)
    new += rel
    lines += ["Relation: " + w for w in written]

    flags[:] = [f for f in flags if not any(f.startswith(ANSWERED.get(c, ())) for c in mine if c in ANSWERED)
                or "from the sheet" in f]
    return [o for o in ops if prop(o) not in mine] + new, lines
