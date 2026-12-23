"""FM27 Part 2: the current FM27 players at a country's legendary clubs.

A club is legendary when the country's file has more than 10 legends at it. Its
FM27 squad (B team and loaned-out players included) is checked player by player.
The rules are in CLAUDE.md §5i; in short, only a player with 5 or fewer changes
in every file is touched, and he is placed at a club a squad sheet lists him at,
retired, or sent to his youth club as a youth player.

    py scripts/fm27_part2.py clubs  Spain            # work/part2/Spain/clubs.json
    py scripts/fm27_part2.py plan   Spain [--only 1478,1487]
    py scripts/fm27_part2.py xml    Spain            # writes the country's XML (backup first)
    py scripts/fm27_part2.py youth  Spain            # squad-sheet batchUpdate requests
    py scripts/fm27_part2.py pfs    Spain            # players-for-script rows per tab
    py scripts/fm27_part2.py written Spain           # mark the plan as written
    py scripts/fm27_part2.py parked [Spain]          # players our files parked at Arcozelo / Unknown Club (Portugal)

`plan` and `xml` refuse to run without --rerun: Part 2 is written for every
country and the plans carry fixes made by hand (CLAUDE.md §5i).

`plan` writes work/part2/<Country>/dry.json (every player and his case),
plan.json (what the write steps do) and plan.txt (the same, to read). It needs
Part 1 first: work/<country>_membership.json (fm27_fix) and the squad-sheet
exports in work/squad_sheets/ (fm27_sheets). The FM27 files are read from
FM27_FILES_DIR, else "FM 27 converted files" next to the repository.

`youth` writes one request file per squad spreadsheet to work/part2/<Country>/youth/
(spreadsheet ids from work/squad_sheet_ids.json). Send each with the Sheets
connector's batchUpdate. Tabs with an order formula (Portugal, Spain, Italy) get
the formula copied down the whole column at the end of the same batch.

`parked` finds the current players our files once parked at a dummy club -
Sporting Clube de Arcozelo (8877820) and the club FM's name index calls "Unknown
Club (Portugal)" (2000005223; not FC Infesta, 2398, which nobody is parked at) - because their club became a legend club
and its current squad was not handled then (user, 2026-12-12). Each goes through
the same check as a squad player, judged at the club FM27 has him at, and gets a
plan per file: work/part2/<Country>/parked_{dry,plan}.json and parked_plan.txt,
which `xml`, `youth` and `pfs` take with --plan.

`written` copies plan.json to written_<date>.json. A later plan of ANY country
reads the youth-tab rows of every written plan as our own output, not as a
squad-sheet listing.
"""
import argparse
import csv
import datetime
import glob
import json
import os
import random
import re
import shutil
import struct
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

if __name__ == "__main__" and not sys.flags.utf8_mode:
    import subprocess
    sys.exit(subprocess.call([sys.executable, "-X", "utf8"] + sys.argv))

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "creator"), os.path.join(ROOT, "placements")]

import paths     # noqa: E402
import progress  # noqa: E402

NOTICEABLE = 5
SEASON = 2026
RETIRE_DATE = (30, 6, 2024)
# players the user retired by hand although the rules would place them
RETIRE_ANYWAY = {2000017350: "Bruno Ramos"}
# players the user wants left as FM27 has them: no placement, and any small
# change our files carry on him removed (Pedro Rodriguez, 18, Barcelona Atletic:
# the La Liga sheet's "Pedro Rodriguez at Barcelona" is the legend Pedro -
# user, 2026-12-08)
LEAVE_ALONE = {2000370427: "Pedro Rodríguez is the legend, not this youth player"}
# good enough: a fixed PA above 120, or one of these negative codes (user, 2026-11-16)
GOOD_CODES = (-75, -8, -85, -9, -95, -10)


def files_dir():
    return paths.fm27_dir()


def country_xml(country):
    return os.path.join(files_dir(), "FMPT Legends - %s - target2026.xml" % country)


def out_dir(country):
    d = os.path.join(ROOT, "work", "part2", country)
    os.makedirs(d, exist_ok=True)
    return d


def load_json(path, default=None):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return default


def save_json(obj, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ names ---
# the index's country names where the sheets use FM's older ones
NA_ALIAS = {"Czechia": "Czech Republic", "The Netherlands": "Netherlands", "Türkiye": "Turkey",
            "The United States of America": "United States", "China": "China PR",
            "The Republic of North Macedonia": "North Macedonia"}
# a country file's name -> the nation its own clubs belong to
FILE_NATION = {"Czech": "Czech Republic", "USA": "United States", "China": "China PR"}
# clubs the index gives no country (2026-11-16)
NO_NATION = {"Grupo Desportivo de Ribeirão": "Portugal", "B-SAD": "Portugal", "Três Passos Atlético Clube": "Brazil",
             # Spain Part 2 (2026-12-08): defunct or index-less clubs
             "F.C. Cubillas de Albolote": "Spain", "Huracán C.F.": "Spain", "Lorca F.C.": "Spain",
             "U.D. Vecindario": "Spain", "Racing C. Zaragoza": "Spain", "Lleida": "Spain",
             "Dalkurd FF": "Sweden", "Saburtalo": "Georgia", "Gee-Lec International Academy": "Nigeria",
             # parked players (2026-12-13)
             "FC Viitorul Constanţa": "Romania", "CS Gaz Metan Mediaş": "Romania", "Staines Town": "England",
             # Italy Part 2 (2026-12-12)
             "SPAL": "Italy", "Ponte San Pietro Isola": "Italy", "Ilkeston (EXT)": "England",
             "Llaneros de Guanare E.F.": "Venezuela", "Fussballclub Wels": "Austria",
             "Paracuellos C.F.": "Spain",
             # England Part 2 (2026-12-12): youth clubs the index gives no country
             "US Collegiate System": "United States", "Evergrande Football School": "China PR",
             "Blue Rangers FC": "Zimbabwe", "Mervue United": "Republic of Ireland",
             "Keumho High School": "Korea Republic", "Olimpik Donetsk": "Ukraine",
             # France Part 2 (2026-12-12): defunct or index-less youth clubs
             "Right To Dream Academy": "Ghana", "Bethlehem Steel FC": "United States",
             "Evian Thonon Gaillard Football Club": "France", "KMSK Deinze": "Belgium",
             "Altınordu": "Turkey", "FC Dinamo-Auto Tiraspol": "Moldova",
             # Germany Part 2 (2026-12-13)
             "RB Akademie Salzburg": "Austria", "Unknown Cameroonian Academy": "Cameroon",
             "Grêmio Osasco Audax EC": "Brazil", "Hyundai High School": "Korea Republic",
             "Diamond F.C.": "Nigeria", "FK Olimpik Sarajevo": "Bosnia and Herzegovina",
             # Other Nations Part 2 (2026-12-14)
             "AFI Sud-Comoé": "Côte d'Ivoire", "AS-FNIS": "Niger", "CF Saksan Ceadîr-Lunga": "Moldova",
             "FC Dinamo-BGUFK Minsk": "Belarus", "FC Shakhter Petrikov": "Belarus", "FK Kara-Balta": "Kyrgyzstan",
             "JS Centre Salif Keïta": "Mali", "K Lierse SK": "Belgium", "KV Oostende": "Belgium",
             "Nogoom El Mostakbal": "Egypt", "Tallinna JK Puuma": "Estonia", "Banants Yerevan": "Armenia",
             "Saburtalo Tbilisi": "Georgia", "Chamois Niortais FC": "France",
             # Denmark Part 2 (2026-12-14)
             "SuperSport United Football Club": "South Africa", "Osvaldo Cruz Futebol Clube": "Brazil",
             "Centre de Formation Guidars FC": "Mali", "Fussballclub Admira Wacker Mödling": "Austria",
             "Spielgem. FC RB Salzburg Amateure/USK Anif": "Austria",
             # the last 19 countries (2026-12-15)
             "Clube Desportivo das Aves 1930": "Portugal", "Union Fußball Putzleinsdorf": "Austria",
             "Superstars Academy": "The Gambia", "NK Inter Zaprešić": "Croatia", "SC Besa 1923": "Kosovo",
             "FC Stumbras": "Lithuania", "FC Dnipro": "Ukraine", "FC Metalurh Zaporizhzhia": "Ukraine",
             "FC Karpaty Lviv": "Ukraine", "Pogoń Zduńska Wola": "Poland",
             "Lyon-Duchère Association Sportive": "France", "AFC Câmpulung - Muscel 2022": "Romania",
             "ACSM Politehnica Iaşi": "Romania", "Abuja F.C. (EXT)": "Nigeria", "Wolviston": "England",
             "Shenzhen FC": "China PR",
             # missed players (user, 2026-12-22)
             "RC Pays de Grasse": "France", "Ancona Calcio Udine": "Italy", "Jersey Express SC": "United States",
             "AMS Falala Football Academy": "Nigeria", "FK NFA": "Lithuania", "Academia Chişinău": "Moldova",
             "FK Senica": "Slovakia"}
# no club to place him at: the index calls his youth club "Unknown Club" (user, 2026-12-22)
PLACE_BY_HAND = {86057914: "Félix Torres"}
_AF = ("Cape Verde", "Côte d'Ivoire", "Mozambique", "Cameroon", "The Gambia", "Nigeria", "Guinea-Bissau", "Equatorial Guinea",
       "Angola", "São Tomé & Príncipe", "Cape Verde Islands", "Senegal", "Ghana", "Mali", "Guinea", "Morocco",
       "Algeria", "Tunisia", "Egypt", "South Africa", "DR Congo", "Congo", "Gabon", "Burkina Faso", "Togo",
       "Benin", "Zambia", "Zimbabwe", "Kenya", "Sierra Leone", "Liberia", "Niger", "Central African Republic", "Rwanda")
_SA = ("Colombia", "Peru", "Chile", "Uruguay", "Paraguay", "Ecuador", "Bolivia", "Venezuela")
_EU = ("Bosnia and Herzegovina", "Slovenia", "Montenegro", "North Macedonia", "Albania", "Kosovo", "Belarus",
       "Lithuania", "Latvia", "Estonia", "Finland", "Iceland", "Republic of Ireland", "The Republic of Ireland", "Northern Ireland", "Wales",
       "Cyprus", "Israel", "Georgia", "Armenia", "Azerbaijan", "Moldova", "Luxembourg", "Malta", "Andorra")
_AS = ("New Zealand", "Australia", "Korea Republic", "South Korea", "The Republic of Korea", "Kyrgyzstan", "The United Arab Emirates",
       "United Arab Emirates", "Tajikistan")
_NA = ("The Dominican Republic", "Dominican Republic", "Canada", "Costa Rica", "Honduras", "Panama", "Jamaica", "Haiti", "El Salvador", "Guatemala", "Trinidad and Tobago")
CONTINENT = {**{n: "África" for n in _AF}, **{n: "América do Sul" for n in _SA},
             **{n: "Europa" for n in _EU}, **{n: "América do Norte" for n in _NA},
             **{n: "Ásia e Oceânia" for n in _AS}}
# Portuguese country names as the sheets write them (players-for-script tabs,
# Avulsos "Pais do Clube", every "Pais" column)
PT_COUNTRY = {"Benin": "Benim", "Bolivia": "Bolívia", "Armenia": "Arménia", "Azerbaijan": "Azerbaijão", "Kosovo": "Kosovo",
              "Algeria": "Argélia", "Liberia": "Libéria", "North Macedonia": "Macedónia do Norte", "Kyrgyzstan": "Quirguistão", "Niger": "Níger",
              "Central African Republic": "República Centro-Africana", "The United Arab Emirates": "Emirados Árabes Unidos",
              "United Arab Emirates": "Emirados Árabes Unidos", "Guinea": "Guiné", "Estonia": "Estónia", "Luxembourg": "Luxemburgo", "Latvia": "Letónia", "Mali": "Mali", "Georgia": "Geórgia", "The Dominican Republic": "República Dominicana", "Peru": "Perú", "Australia": "Austrália", "Colombia": "Colômbia", "Côte d'Ivoire": "Costa do Marfim",
              "Mozambique": "Moçambique", "Bosnia and Herzegovina": "Bósnia", "Cameroon": "Camarões",
              "The Gambia": "Gâmbia", "Nigeria": "Nigéria", "Guinea-Bissau": "Guiné-Bissau",
              "Equatorial Guinea": "Guiné Equatorial", "Angola": "Angola", "São Tomé & Príncipe": "São Tomé e Príncipe",
              "Czechia": "Chéquia", "Czech Republic": "Chéquia", "The Netherlands": "Países Baixos",
              "Netherlands": "Países Baixos", "Croatia": "Croácia", "Greece": "Grécia", "Slovakia": "Eslováquia",
              "Bulgaria": "Bulgária", "Mexico": "México", "Uzbekistan": "Usbequistão", "Germany": "Alemanha",
              "Zambia": "Zâmbia", "Belgium": "Bélgica", "Brazil": "Brasil", "Portugal": "Portugal",
              "Uruguay": "Uruguai", "Paraguay": "Paraguai", "Chile": "Chile", "Ecuador": "Equador",
              "Venezuela": "Venezuela", "Cape Verde Islands": "Cabo Verde", "Cape Verde": "Cabo Verde", "Senegal": "Senegal",
              "Ghana": "Gana", "Morocco": "Marrocos", "Egypt": "Egipto", "Tunisia": "Tunísia", "South Africa": "África do Sul",
              "Slovenia": "Eslovénia", "Albania": "Albânia", "Montenegro": "Montenegro", "Georgia": "Geórgia",
              "Austria": "Áustria", "Serbia": "Sérvia", "Spain": "Espanha", "France": "França", "Italy": "Itália",
              "England": "Inglaterra", "Scotland": "Escócia", "Timor-Leste": "Timor-Leste", "Macau": "Macau",
              "Denmark": "Dinamarca", "Sweden": "Suécia", "Switzerland": "Suíça",
              "United States": "Estados Unidos", "The United States of America": "Estados Unidos",
              "Türkiye": "Turquia", "Turkey": "Turquia", "Cyprus": "Chipre", "Panama": "Panamá", "Romania": "Roménia",
              "Argentina": "Argentina", "Poland": "Polónia", "Norway": "Noruega", "Japan": "Japão",
              "Korea Republic": "Coreia do Sul", "The Republic of Korea": "Coreia do Sul", "Ukraine": "Ucrânia",
              "Russia": "Rússia", "Hungary": "Hungria", "Lebanon": "Líbano", "Belarus": "Bielorrússia",
              "China PR": "China", "Israel": "Israel", "Wales": "País de Gales", "Republic of Ireland": "Irlanda",
              "The Republic of Ireland": "Irlanda", "New Zealand": "Nova Zelândia",
              "South Korea": "Coreia do Sul", "Zimbabwe": "Zimbabué",
              "Kazakhstan": "Cazaquistão", "Kenya": "Quénia", "Northern Ireland": "Irlanda do Norte",
              "Honduras": "Honduras", "Jordan": "Jordânia", "Moldova": "Moldávia", "Gabon": "Gabão",
              "Lithuania": "Lituânia", "Finland": "Finlândia", "Sierra Leone": "Serra Leoa",
              "Trinidad and Tobago": "Trindade e Tobago", "Rwanda": "Ruanda", "Tajikistan": "Tajiquistão"}
CODE_EN = {"CRO": "Croatia", "GRE": "Greece", "SVK": "Slovakia", "BUL": "Bulgaria", "MEX": "Mexico", "UZB": "Uzbekistan",
           "GER": "Germany", "ZAM": "Zambia", "CZE": "Czechia", "NED": "Netherlands", "CMR": "Cameroon",
           "GAM": "The Gambia", "NGA": "Nigeria", "GNB": "Guinea-Bissau", "EQG": "Equatorial Guinea", "ANG": "Angola",
           "STP": "São Tomé & Príncipe", "CIV": "Côte d'Ivoire", "MOZ": "Mozambique", "BIH": "Bosnia and Herzegovina",
           "URU": "Uruguay", "PAR": "Paraguay", "CHI": "Chile", "ECU": "Ecuador", "VEN": "Venezuela", "CPV": "Cape Verde Islands",
           "SEN": "Senegal", "GHA": "Ghana", "EGY": "Egypt", "TUN": "Tunisia", "RSA": "South Africa", "SVN": "Slovenia",
           "ALB": "Albania", "MNE": "Montenegro", "GEO": "Georgia", "AUT": "Austria", "SRB": "Serbia", "ENG": "England",
           "SCO": "Scotland", "TLS": "Timor-Leste", "MAC": "Macau", "DEN": "Denmark", "SWE": "Sweden", "SUI": "Switzerland",
           "USA": "United States", "TUR": "Turkey", "CYP": "Cyprus", "PAN": "Panama", "ROU": "Romania", "JPN": "Japan",
           "UKR": "Ukraine", "RUS": "Russia", "HUN": "Hungary", "LIB": "Lebanon", "BLR": "Belarus", "PER": "Peru"}
PT_NATION = {"EST": "Estónia", "GUI": "Guiné", "KEN": "Quénia", "CUB": "Cuba", "ISR": "Israel", "MLI": "Mali", "UAE": "Emirados Árabes Unidos", "BHR": "Barém", "GLP": "Guadalupe", "FIN": "Finlândia", "ISL": "Islândia", "LUX": "Luxemburgo", "CUW": "Curaçau", "PHI": "Filipinas", "AND": "Andorra", "DOM": "República Dominicana", "BOL": "Bolívia", "PUR": "Porto Rico", "MTN": "Mauritânia", "CAN": "Canadá", "CTA": "República Centro-Africana",
             "HAI": "Haiti", "GUI": "Guiné", "MTQ": "Martinica", "BFA": "Burkina Faso", "CGO": "Congo", "COD": "RD Congo",
             "POR": "Portugal", "BRA": "Brasil", "POL": "Polónia", "AUS": "Austrália", "NOR": "Noruega",
             "ITA": "Itália", "ESP": "Espanha", "ARG": "Argentina", "MAR": "Marrocos", "COL": "Colômbia",
             "IRL": "Irlanda", "FRA": "França", "SVK": "Eslováquia", "KOR": "Coreia do Sul", "BEL": "Bélgica",
             # England Part 2 (2026-12-12): codes that reached the youth tabs raw
             "WAL": "País de Gales", "NIR": "Irlanda do Norte", "KAZ": "Cazaquistão", "ZIM": "Zimbabué",
             "NZL": "Nova Zelândia", "BDI": "Burundi", "JOR": "Jordânia", "COM": "Comores", "ALG": "Argélia",
             "BEN": "Benim", "BRB": "Barbados", "SUR": "Suriname", "SLE": "Serra Leoa", "JAM": "Jamaica",
             "MRI": "Maurícia", "IRQ": "Iraque", "ARM": "Arménia", "GIB": "Gibraltar", "BAN": "Bangladesh",
             "TCA": "Ilhas Turcas e Caicos", "LCA": "Santa Lúcia", "FIJ": "Fiji", "NAM": "Namíbia",
             "CHN": "China",
             # France Part 2 (2026-12-12)
             "MAY": "Maiote", "MLT": "Malta", "GAB": "Gabão", "IDN": "Indonésia",
             # the last 19 countries (2026-12-15)
             "MKD": "Macedónia do Norte", "CRC": "Costa Rica", "TOG": "Togo", "MAD": "Madagáscar", "KOS": "Kosovo",
             "UGA": "Uganda", "HON": "Honduras", "IRN": "Irão", "RWA": "Ruanda", "LTU": "Lituânia", "LVA": "Letónia",
             "AZE": "Azerbaijão", "MDA": "Moldávia",
             # missed players (2026-12-22)
             "TRI": "Trindade e Tobago", "TJK": "Tajiquistão", "LBR": "Libéria", "LBY": "Líbia",
             "LIE": "Liechtenstein", "SKN": "São Cristóvão e Neves"}
# youth tabs this project created, as the squad-sheet export may predate them
NEW_TABS = {"Noruega": "Noruega - Camadas Jovens", "Polónia": "Polónia - Camadas Jovens",
            "Croácia": "Croácia - Camadas Jovens", "Grécia": "Grécia - Camadas Jovens",
            "Eslováquia": "Eslováquia - Camadas Jovens", "Bulgária": "Bulgária - Camadas Jovens",
            "México": "México - Camadas Jovens", "Chéquia": "República Checa - Camadas Jovens",
            "Hungria": "Hungria - Camadas Jovens", "China": "China - Camadas Jovens", "Avulsos - Ásia e Oceânia": "Camadas jovens"}
NAMED = {19342677: "Athletic Club (MG)", 5290566: "César Vallejo"}    # clubs outside the structure (user)
PT = {"Pgoa": "GR", "Pdrs": "DD", "Pwbr": "DD", "Pdce": "DC", "Pdls": "DE", "Pwbl": "DE", "Pdmc": "Mdef",
      "Pmce": "MC", "Pamc": "MAC", "Pmrs": "ED", "Pamr": "ED", "Pmls": "EE", "Paml": "EE", "Pace": "PL"}
SUFFIX = re.compile(r"\s+(\(npl\)|b|ii|c|2|u-?1[6-9]|u-?2[0-3]|sub-?2[0-3]|sub-?1[79]|reservas|reserves|juniors?|futures)$", re.I)   # RSC Anderlecht Futures (2026-12-14)
PREFIX = re.compile(r"^jong\s+", re.I)    # Dutch and Belgian reserve sides: Jong Ajax, Jong PSV
DASH2 = re.compile(r"-2\b")                # Sheriff Tiraspol-2, Ararat-Armenia-2 Yerevan (2026-12-14)


def pt_nation(code):
    return PT_NATION.get(code) or PT_COUNTRY.get(CODE_EN.get(code, ""), code)


# ------------------------------------------------------------------ clubs ---
def cmd_clubs(a):
    """The country's clubs with more than 10 legends in its file, with their
    index team ids (main team + reserve/U23/U19 sides)."""
    import fm27_fix as F  # noqa: F401  (keeps sys.path order the same as plan)
    import name_rebuilt_records as nrr
    country = a.country
    want = FILE_NATION.get(country, country)
    c, nm = Counter(), {}
    with open(os.path.join(ROOT, "legends", "players_index.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["file"] == country and r["club"] and r["legend"] == "yes":
                c[int(r["club"])] += 1
                nm[int(r["club"])] = r["club_name"]
    suf = re.compile(r"\s+(b|ii|c|2|u-?1[6-9]|u-?2[0-3]|sub-?2[0-3]|sub-?1[79]|reservas|juniors?)$", re.I)
    out = {}
    for cid, n in c.most_common():
        if n <= 10:
            continue
        main = nrr.search("type_id:=team && fm_id:=%d" % cid)
        na = ((main[0].get("nation") or {}).get("name") if main else None) or ""
        if not main or (country != "Other Nations" and NA_ALIAS.get(na, na) != want):
            progress.say("skip %s %s (not %s in the index)", cid, nm[cid], want)
            continue
        m = main[0]
        nation_id = (m.get("nation") or {}).get("id")
        ids = [int(m["id"])]
        terms = {t.casefold() for t in [m["name"]] + (m.get("search_terms") or [])}
        short = sorted((t for t in (m.get("search_terms") or []) if t[:1].isupper() and len(t) >= 4), key=len)
        seen = set()
        for q in short[:3] + [m["name"]]:
            flt = "type_id:=team" + (" && nation.id:=%s" % nation_id if nation_id else "")
            for d in nrr.search(flt, by="name,search_terms", q=q, n=50):
                if d["id"] in seen or int(d["id"]) == ids[0]:
                    continue
                seen.add(d["id"])
                for t in [d["name"]] + (d.get("search_terms") or []):
                    if suf.search(t) and suf.sub("", t).strip().casefold() in terms:
                        ids.append(int(d["id"]))
                        progress.say("   %s <- %s (%s)", m["name"], d["name"], t)
                        break
        out[cid] = (nm[cid], sorted(set(ids), key=ids.index), n)
        print(cid, nm[cid], n, out[cid][1])
    path = os.path.join(out_dir(country), "clubs.json")
    save_json(out, path)
    print("%d clubs -> %s" % (len(out), path))


# ------------------------------------------------------------------- plan ---
def written_plans():
    """Every plan already written, of any country (and the two Portugal batches
    from before this script)."""
    paths = glob.glob(os.path.join(ROOT, "work", "part2", "*", "*written_*.json"))
    paths += [os.path.join(ROOT, "work", p) for p in ("part2_plan_written_big3.json", "part2_plan_batch2_final.json")]
    return [p for p in paths if os.path.exists(p)]


def ours():
    """Youth-tab names WE wrote: our own output, not the user's structure, so a
    rerun must not read them back as a listing (2026-11-18)."""
    names = set()
    for p in written_plans():
        for rows in load_json(p)["cj"].values():
            for r in rows:
                names.add(r["row"][0] if isinstance(r, dict) else r[0])
    return names


def club_names(namer, cid):
    """Every name FM gives club cid, folded."""
    import fm27_membership as M
    namer.fetch([("team", cid)])
    e = namer.entry("team", cid) or {}
    return {M.fold(n) for n in [e.get("n")] + list(e.get("t") or []) if n}


def names_another_club(t, rid, cid, clubs, fam, namer):
    """Text t matched club cid on the word test, but the name index reads it as rid.
    It names rid instead when it is exactly one of rid's names (OFK Beograd is not
    Partizan, Barcelona is not Espanyol) or when it matched cid only by a NEAR
    spelling (Ferroviaria-SP is not Ferroviario of Ceara) - 2026-12-12. A hit with
    every word exact stands: the index reads "AC Milan" as Atletico Milan."""
    import fm27_membership as M
    if rid is None:
        # looked up in the club's OWN country the text may name nothing: an
        # Avulsos sheet mixes countries, and "Colo-Colo" (Chile) only matched
        # Rentistas (Uruguay, "Bichos Colorados") on the abbreviation rule
        # (2026-12-12). Look it up anywhere.
        rid = clubs.resolve(t, None)
    if rid is None or rid == cid or fam(rid, cid):
        return False
    namer.fetch([("team", rid)])
    pool = clubs.pool(cid)
    exo = lambda w: M.EXONYMS.get(w, w).replace("aa", "a")
    near = any(not any(p == w or (len(w) <= 4 and p.startswith(w)) or exo(p) == exo(w) for p in pool)
               for w in M.club_words(t) if w not in M.CLUB_TYPE_WORDS)   # "Deportivo" Alaves
    e = namer.entry("team", rid) or {}
    if not e.get("na") and len(club_names(namer, rid)) <= 1:
        # a stub - no nation, no name but its own ("Deportivo Alaves", 2000019755) -
        # is no rival club unless the text only nears cid. A defunct club with a
        # short name and nicknames is a real club (FBK Kaunas is not Kauno
        # Zalgiris, whose index names include "Zalgiris Kaunas" - 2026-12-13)
        return near and M.fold(t) in club_names(namer, rid)
    # spaces ignored: Talleres de Cordoba's index names include "catalleres", so the
    # sheet's "CA Talleres" is Cordoba, not Talleres de Remedios de Escalada (2026-12-14)
    if M.fold(t).replace(" ", "") in {n.replace(" ", "") for n in club_names(namer, rid)}:
        return True
    return near


_SHARED = {}


def shared(key, make):
    """The big read-only tables, loaded once a process: `missed` builds one Planner per
    country, and reloading them took most of its two minutes a country."""
    if key not in _SHARED:
        _SHARED[key] = make()
    return _SHARED[key]


class Planner:
    def __init__(self, country):
        import fm27_fix as F
        import fm27_membership as M
        import fm27_sheets
        import fm_names
        import name_rebuilt_records as nrr
        import build
        import fm26_history
        self.F, self.M, self.sheets, self.nrr, self.build = F, M, fm27_sheets, nrr, build
        self.country = country
        self.fm27 = shared("fm27", lambda: F.Edition(27))
        self.contract_here = set()      # `missed`: the clubs whose contract makes him theirs
        self.fm26 = shared("fm26", lambda: F.Edition(26))        # date of birth when FM27's record defeats every reader (Irankunda)
        self.namer = fm_names.Names()
        self.cache = build._club_cache()
        self.clubs = M.Clubs(self.namer, self.resolve)
        self.fam = lambda a, b: F.club_family(a, b, self.namer)
        self.hist = shared("hist27", lambda: fm26_history.History(27))
        self.neg = [c for c, _ in F.NEG_PA]
        self.sheet = shared("sheets", fm27_sheets.load)
        self.nation_sheet = {v: k for k, v in F.SHEET_NATION.items()}
        self.struct = {}
        self.ours = ours()
        mem = os.path.join(ROOT, "work", "%s_membership.json" % country.lower())
        if not os.path.exists(mem):
            sys.exit("no %s: run Part 1 (fm27_fix) for %s first" % (mem, country))
        # sheet entries already held by a legend of our files: an FM27 player of
        # the same name at that club is a namesake (Joao Pinto, the FC Porto
        # right-back, is not the 16-year-old Joao Pinto in FM27's Porto youth)
        self.legends = [v for v in load_json(mem).values()
                        if v["how"] in ("row", "sheet", "youth", "protected") and v.get("club")]
        self.changes = defaultdict(dict)
        with open(os.path.join(ROOT, "legends", "players_index.csv"), encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["dbid"]:
                    d = int(r["dbid"])
                    self.changes[d][r["file"]] = self.changes[d].get(r["file"], 0) + int(r["changes"] or 0)

    # -- lookups
    def resolve(self, text, nation):
        hit = self.build.resolve_club(text, nation, self.cache)
        return self.F.as_dbid(hit["id"]) if hit else None

    def team_name(self, c):
        if not c:
            return ""
        self.namer.fetch([("team", c)])
        return (self.namer.entry("team", c) or {}).get("n", str(c))

    def team_nation(self, c):
        if not c:
            return ""
        self.namer.fetch([("team", c)])
        na = (self.namer.entry("team", c) or {}).get("na") or NO_NATION.get(self.team_name(c), "")
        return NA_ALIAS.get(na, na)

    def parent_club(self, c):
        """A B, C or under-21 side follows its parent club."""
        if not c:
            return c
        self.namer.fetch([("team", c)])
        en = self.namer.entry("team", c) or {}
        for t in [en.get("n")] + list(en.get("t") or []):
            if t and (SUFFIX.search(t) or PREFIX.search(t) or DASH2.search(t)):
                bare = DASH2.sub("", PREFIX.sub("", SUFFIX.sub("", t))).strip()
                hit = self.build.resolve_club(bare, en.get("na") or None, self.cache)
                if hit:
                    pid = self.F.as_dbid(hit["id"])
                    # the index resolves loosely: only a parent that answers to the
                    # bare name counts ("Din-2" read as CSM Resita, "Ararat-2 Yerevan"
                    # as Ararat-Armenia - 2026-12-14)
                    import fm27_membership as M
                    key = lambda x: M.fold(x).replace(" ", "")
                    if pid != c and key(bare) in {n.replace(" ", "") for n in club_names(self.namer, pid)}:
                        return pid
        return c

    def file_props(self, dbids, fresh=False):
        """Each small record's changes per file (property names, club refs), cached
        in work/part2/props.json."""
        path = os.path.join(ROOT, "work", "part2", "props.json")
        have = load_json(path, {})
        need = {d for d in dbids if fresh or str(d) not in have}
        for d in need:                   # fresh: what the files hold now, not what was cached
            have.pop(str(d), None)
        if need:
            import fm_names
            S = fm_names.UID_SCALE
            uids = {str(d * S): d for d in need}
            for path_ in glob.glob(os.path.join(files_dir(), "FMPT Legends - * - target2026.xml")):
                f = os.path.basename(path_).split(" - ")[1]
                progress.say("reading the changes in %s", f)
                for _ev, el in ET.iterparse(path_):
                    if el.tag == "record":
                        u = el.find("large[@id='db_unique_id']")
                        if u is not None and u.get("value") in uids:
                            pr = el.find("unsigned[@id='property']")
                            name = int(pr.get("value")).to_bytes(4, "big").decode("latin1") if pr is not None else "?"
                            if name in ("Pcti", "PLcl"):
                                nv = el.find("*[@id='new_value']")
                                ref = nv.find("integer[@id='DBID']") if nv is not None else None
                                lg = nv.find("large") if nv is not None else None
                                name += ":%s" % (ref.get("value") if ref is not None else
                                                 self.F.as_dbid(lg.get("value")) if lg is not None else "-")
                            have.setdefault(str(uids[u.get("value")]), {}).setdefault(f, []).append(name)
                        el.clear()
            for d in need:
                have.setdefault(str(d), {})
            save_json(have, path)
        return have

    def dob_by_name(self, d, doc):
        """FM27 keeps the date right after the full-name string; some records defeat
        dob_pos (Kiwior), so look for the index's own names and read what follows."""
        s_, e_ = self.fm27.db.prows[d]
        rec = self.fm27.db.people[s_:e_]
        for t in self._terms(doc):
            b = t.encode("utf-8")
            i = rec.find(struct.pack("<I", len(b)) + b)
            if i >= 0 and i + 4 + len(b) + 4 <= len(rec):
                doy, y = struct.unpack_from("<HH", rec, i + 4 + len(b))
                if 1940 <= y <= 2013 and 1 <= doy <= 366:
                    t_ = datetime.date(y, 1, 1) + datetime.timedelta(days=doy - 1)
                    return (t_.day, t_.month, t_.year)
        return None

    @staticmethod
    def _terms(doc):
        return sorted({t for t in [doc.get("name")] + list(doc.get("search_terms") or []) if t and t != t.lower()},
                      key=len, reverse=True)

    def nation_code(self, d, doc):
        s_, e_ = self.fm27.db.prows[d]
        rec = self.fm27.db.people[s_:e_]
        i = self.F.dob_pos_any(rec)[0]
        if i < 0:
            for t in self._terms(doc):
                b = t.encode("utf-8")
                k = rec.find(struct.pack("<I", len(b)) + b)
                if k >= 0:
                    i = k + 4 + len(b)
                    break
        if i < 0 or i + 22 > len(rec):
            blk = self.fm26.birth_block(d) if self.fm26.has(d) else None     # Irankunda
            nid = blk["nation"] if blk else 0
        else:
            nid = struct.unpack_from("<I", rec, i + self.fm27.lay["nation"])[0]
        self.namer.fetch([("nation", nid)])
        if not self.namer.entry("nation", nid):         # an FM27 block that does not read (Anai, Robert Renan)
            for ed in (26, 24):
                old = shared("Edition%d" % ed, lambda: self.F.Edition(ed)) if ed != 26 else self.fm26
                blk = old.birth_block(d) if old.has(d) else None
                if blk and blk["nation"]:
                    nid = blk["nation"]
                    self.namer.fetch([("nation", nid)])
                    break
        en = self.namer.entry("nation", nid) or {}
        codes = [t.upper() for t in en.get("t") or [] if len(t) == 3 and t.isalpha() and t == t.lower()]
        return codes[0] if codes else en.get("n", "")

    def position(self, d):
        b = self.fm27.player_block(d)
        r = {p: v for p, v in b.items() if p in PT}
        return PT[max(r, key=r.get)] if r else ""

    # -- rules
    def youth_ratings(self, d, pa, ca27=None):
        """CA a random 70-95 for a player above 100 CA in FM27, else 85% of it
        (user, 2026-11-17). A fixed PA becomes the negative code whose middle is
        nearest PA - 5 (Kiwior 160 -> -85); a negative PA goes one range down
        (Irankunda -8 -> -75)."""
        if ca27 is not None and ca27 <= 100:
            ca = max(round(ca27 * 0.85), 1)
        else:
            ca = random.Random(d).randint(70, 95)
        if pa is None:
            return ca, None
        if pa > 0:
            return ca, self.F.negative_pa(pa)
        i = self.neg.index(pa) if pa in self.neg else None
        return ca, (self.neg[i + 1] if i is not None and i + 1 < len(self.neg) else pa)

    def at_club(self, r, club):
        return r["club"] and (r["club"] == club or self.fam(self.parent_club(r["club"]), club))

    def home_grown(self, rows, dob, club):
        """Three non-loan seasons at the club (or its B side) aged 15-21; with no
        date of birth, three non-loan seasons there at any age."""
        seasons = {r["year"] for r in rows
                   if self.at_club(r, club) and not r["onln"] and (not dob or 15 <= r["year"] - dob[2] <= 21)}
        return len(seasons) >= 3

    def last_youth_season(self, rows, dob, club):
        """His last non-loan season at the club aged 18 or under (age at 31/12)."""
        if not dob:
            return None
        ys = [r["year"] for r in rows if self.at_club(r, club) and not r["onln"] and r["year"] - dob[2] <= 18]
        return max(ys) if ys else None

    def hg_youth(self, d, dob, rows, hits):
        """(club, season) from his PROFILE's home-grown clubs: the one a squad sheet
        lists him at first, else the later one."""
        cands = []
        for c in self.fm27.home_grown(d)[0]:
            y = self.last_youth_season(rows, dob, c)
            if y:
                listed = any(x["club"] and self.clubs.same(x["club"], self.F.SHEET_NATION.get(x["sheet"]), c, self.fam)
                             for _t, x in hits)
                cands.append((listed, y, c))
        if not cands:
            return None, None
        _listed, y, c = max(cands)
        return self.parent_club(c), y

    def youth_club(self, dob, rows):
        """(club, season): most seasons aged 15-18 (B sides to the parent), a tie to
        the later club, the season his 17th year there; no such season at all ->
        his first club and season."""
        by = dob[2] if dob else None
        if by:
            seen = defaultdict(set)
            for r in rows:
                if r["club"] and 15 <= r["year"] - by <= 18:
                    seen[self.parent_club(r["club"])].add(r["year"])
            if seen:
                club = max(seen, key=lambda c: (len(seen[c]), max(seen[c])))
                return club, min(seen[club], key=lambda y: (abs(y - by - 17), -y))
        yt = [(self.parent_club(r["club"]), r["year"]) for r in rows if r["ytht"] and r["club"]]
        if yt:
            return yt[-1]
        first = sorted((r["year"], r.get("yror") or 0, r["club"]) for r in rows if r["club"])
        return (self.parent_club(first[0][2]), first[0][0]) if first else (None, None)

    def claimed(self, x):
        for v in self.legends:
            if self.M.name_tier(v["name"], x["name"]) >= 3 or (
                    v.get("row_name") and self.M.name_tier(v["row_name"], x["name"]) >= 3):
                if self.clubs.same(x["club"], self.F.SHEET_NATION.get(x["sheet"]), v["club"], self.fam):
                    return v["name"]
        return None

    def sheet_hits(self, names):
        out = []
        for x in self.sheet:
            if x["name"] in self.ours and self.sheets.youth_tab(x["tab"]):
                continue
            t = max(self.M.name_tier(nm, x["name"]) or 0 for nm in names)
            # the same name, accents aside: a one-word sheet name inside a longer
            # one is another player ("Tiago" is not Tiago Leitao)
            if t >= 3 and not self.claimed(x):
                out.append((t, x))
        return out

    def spelling(self, texts, c, exact_only=False):
        """The squad sheet's spelling of club c, from (text, nation) pairs. The word
        test alone took a text that is ANOTHER club's own name: Partizan's youth
        player went to OFK Beograd's block, Espanyol's to Barcelona's, USV Hercules'
        to FC Utrecht's (2026-12-12). So a text that is exactly one of c's names wins,
        and one that is exactly a name of the club the index resolves it to - not c,
        not its family - never counts. The index itself is too loose to decide alone:
        it reads "AC Milan" as Atletico Milan and "Brescia" as Union Brescia."""
        import fm27_membership as M

        own, loose = club_names(self.namer, c), ""
        key = lambda x: "".join(M.club_words(x))
        short = lambda x: {w for w in re.split(r"[\s.\-/()'#]+", M.fold(x)) if w and len(w) <= 3}

        def exact(x):
            # exact, or exact once the short words go, where those words are the
            # name's own ("FC Koln" is 1. FC Koln; "Paris FC" is not PSG's "Paris")
            fx = M.fold(x)
            if fx in own:
                return True
            return bool(key(x)) and any(key(n) == key(x) and short(x) <= set(n.split()) for n in own)
        for t, na in texts:
            if (M.fold(t), M.as_id(c)) in M.SHEET_CLUB_NOT:
                # before the exact test: "Fluminense" read as Fluminense EC, the
                # Piaui club (David Ricardo, 2026-12-15)
                continue
            alts = [x.strip() for x in re.split(r"[\[\]]", t) if x.strip()] or [t]
            if any(exact(x) for x in alts):
                return t
            if exact_only and any(
                    self.clubs.resolve(x, na) == c for x in alts):
                # the name index reads the text as this very club (the youth tab's
                # "Gimnasia La Plata" for Gimnasia y Esgrima La Plata)
                return t
            if exact_only or loose or not self.clubs.same(t, na, c, self.fam):
                continue
            if (M.fold(t), M.as_id(c)) in M.SHEET_CLUB_ALIASES:
                loose = t
                continue
            if not any(names_another_club(x, self.clubs.resolve(x, na), c, self.clubs, self.fam, self.namer)
                       for x in alts):
                loose = t
        return loose

    def placement(self, c):
        """(squad sheet, youth tab, the club as that sheet writes it)."""
        if c in self.struct:
            return self.struct[c]
        na = self.team_nation(c)
        sh = self.nation_sheet.get(na)
        # an Avulsos sheet keeps each country in a tab of its own: a row under
        # another country's tab is another country's club, whatever its spelling
        # (FK Olimpik Sarajevo is not Honduras' C.D. Olimpia, Sichenje's AFC
        # Leopards is not Congo's AC Leopards - 2026-12-13)
        mine, countries = PT_COUNTRY.get(na), set(PT_COUNTRY.values())
        other = lambda x: bool(mine) and x["tab"] in countries and x["tab"] != mine
        if not sh and na in CONTINENT:
            where = "Avulsos - " + CONTINENT[na]
            pool = [x for x in self.sheet if x["sheet"] == where and not other(x)]
            spelled = self.spelling([(x["club"], na) for x in pool if x["club"]], c)
            self.struct[c] = (where, "Camadas jovens", spelled)
            return self.struct[c]
        pool = [x for x in self.sheet if (sh and x["sheet"] == sh)
                or (not sh and x["sheet"].startswith("Avulsos") and not other(x))]
        texts = {}
        # the youth tab's own spellings are tried first, on their own: an exact name in
        # a senior tab ("Koln" in Divisoes - Atual) opened a second block beside the
        # youth tab's "FC Koln" (2026-12-14)
        for x in sorted(pool, key=lambda x: not self.sheets.youth_tab(x["tab"])):
            if x["club"] and x["club"] not in texts:
                texts[x["club"]] = x
        cand = lambda xs: [(t, self.F.SHEET_NATION.get(x["sheet"])) for t, x in xs]
        youth = [(t, x) for t, x in texts.items() if self.sheets.youth_tab(x["tab"])]
        # an exact name before a loose one, and within each the youth tab first: a
        # loose youth-tab text beat the exact senior one and put Inter's player under
        # "AC Milan", Crvena zvezda's under "Rad Belgrade" (2026-12-14)
        def best(cid):
            return (self.spelling(cand(youth), cid, True) or self.spelling(cand(texts.items()), cid, True)
                    or self.spelling(cand(youth), cid) or self.spelling(cand(texts.items()), cid))
        spelled = best(c)
        pc = self.parent_club(c)
        if not spelled and pc != c:
            # a reserve side the sheet does not list goes in its parent's block
            # (RSC Anderlecht Futures -> RSC Anderlecht, 2026-12-14)
            spelled = best(pc)
        where = texts[spelled]["sheet"] if spelled else (sh or "Avulsos (%s)" % na)
        cj = sorted({x["tab"] for x in self.sheet if x["sheet"] == where and self.sheets.youth_tab(x["tab"])})
        self.struct[c] = (where, cj[0] if cj else "no youth tab", spelled)
        return self.struct[c]

    # -- one player
    def check(self, cid, label, doc):
        F, fm27 = self.F, self.fm27
        fid = doc.get("fm_id") or ""
        if not fid.isdigit():
            return dict(club=label, name=doc["name"], dbid=None, case="no DBID in the index")
        d = int(fid)
        if not fm27.has(d) or fm27.type(d) not in (2, 3):
            return dict(club=label, name=doc["name"], dbid=d, case="not a player in the FM27 database")
        ch = self.changes.get(d, {})
        ca, pa = fm27.ca_pa(d)
        dob = fm27.dob(d) or self.dob_by_name(d, doc) or self.fm26.dob(d)
        full = self.nrr.split_name(doc)
        names = {doc["name"], (full[0] + " " + full[1]).strip()}
        rows = self.hist.rows(d)
        age = (SEASON - dob[2] - ((dob[1], dob[0]) > (7, 1))) if dob else "gen"
        e = dict(club=label, team=doc["team"]["name"], name=doc["name"], dbid=d, ca=ca, pa=pa,
                 age=age, dob=dob, files=ch)
        if ch and max(ch.values()) > NOTICEABLE:
            e["case"] = "edited (>5 changes) - skipped"
            return e
        last = max((r["year"] for r in rows), default=None)
        # his contract in the FM27 database wins over a loan row in his history (user,
        # 2026-12-21: read the squads from the database)
        if fm27.contract_club(d) not in self.contract_here and any(
                r["year"] == last and r["onln"] and r["club"] and self.fam(r["club"], cid) for r in rows):
            e["case"] = "loaned in - his contracting club's responsibility"
            return e
        props = self.props.get(str(d), {})
        e["props"] = {f: dict(Counter(v)) for f, v in props.items()}
        if d in LEAVE_ALONE:
            e["case"] = "left as FM27 has him (user: %s)" % LEAVE_ALONE[d]
            e["undo"] = sorted(props)
            return e
        retired_in = [f for f, v in props.items() if "PErt" in v]
        e["undo"] = sorted(props)            # files whose small changes go
        hits = self.sheet_hits(names)
        here = [(t, x) for t, x in hits if self.clubs.same(x["club"], F.SHEET_NATION.get(x["sheet"]), cid, self.fam)]
        hist_clubs = {r["club"] for r in rows if r["club"]}
        there = []
        for t, x in hits:
            if (t, x) in here or not x["club"]:
                continue
            xid = self.resolve(x["club"], F.SHEET_NATION.get(x["sheet"]))
            if not xid:
                continue
            if self.sheets.youth_tab(x["tab"]):
                # a YOUTH-tab listing counts only at a club he is home-grown at
                # (not Jorge Silva's loan at Boavista)
                hg = fm27.home_grown(d)[0]
                ok = any(xid == c or self.fam(xid, c) for c in hg) if hg else self.home_grown(rows, dob, xid)
                if ok and self.last_youth_season(rows, dob, xid):
                    there.append((t, x, xid))
            elif any(self.fam(xid, h) for h in hist_clubs):
                # a senior listing at any club of his history stands (Moutinho at Monaco)
                there.append((t, x, xid))
        row, ys = None, None
        if here:
            t, x = max(here, key=lambda h: h[0])
            e["sheet"] = "%s / %s: %s at %s" % (x["sheet"], x["tab"], x["name"], x["club"])
            e["case"] = "member here" + (" - remove our retirement" if retired_in else "")
        elif there:
            t, x, xid = there[0]
            e["sheet"] = "%s / %s: %s at %s" % (x["sheet"], x["tab"], x["name"], x["club"])
            youth_listed = self.sheets.youth_tab(x["tab"])
            e["case"] = "member elsewhere%s -> players-for-script" % (" (youth tab)" if youth_listed else "")
            row = xid
            ys = self.last_youth_season(rows, dob, xid) if youth_listed else None
        else:
            ic = fm27.intl_caps(d) or (0, 0, 0, 0)
            e["caps"] = ("%d" % ic[0] if ic[0] else "") + ("+%dy" % ic[2] if ic[2] else "") or None
            yc, ys = self.hg_youth(d, dob, rows, hits)
            if yc is None:
                yc, ys = self.youth_club(dob, rows)
            e["youth_club"] = "%s %s" % (self.team_name(yc), ys or "")
            young = e["age"] == "gen" or e["age"] < 21
            bad = lambda p, top: p is not None and (0 <= p <= top or (p < 0 and p not in GOOD_CODES))
            if e["caps"]:
                e["case"] = "international -> youth club (players-for-script)" + (" - remove our retirement" if retired_in else "")
                row = yc
            elif retired_in:
                e["case"] = "not a member - already retired by our file"
                e["undo"] = []
            elif young and bad(pa, 120):
                e["case"] = "not a member - retire (youth threshold)"
            elif not young and bad(pa, 114):
                e["case"] = "not a member - retire (PA under 115)"
            elif young:
                e["case"] = "young, no place -> youth club (players-for-script)"
                row = yc
            elif d in RETIRE_ANYWAY:
                e["case"] = "senior, no place - retire (user: %s)" % RETIRE_ANYWAY[d]
            else:
                e["case"] = "senior, no place -> youth club (players-for-script)"
                row = yc
        if row is not None or e["case"].startswith("international"):
            youth = "member elsewhere" not in e["case"] or "(youth tab)" in e["case"]
            if youth:
                yca, ypa = self.youth_ratings(d, pa, ca)
                season = ys
            else:
                # his season at the club the sheet lists him at: most league games
                # there, the oldest on a tie (Hwang at Daejeon 2016)
                yca, ypa = ca, pa
                games = defaultdict(int)
                for r_ in rows:
                    if r_["club"] and (r_["club"] == row or self.fam(r_["club"], row)):
                        games[r_["year"]] += r_["apps"] or 0
                season = min(games, key=lambda y: (-games[y], y)) if games else SEASON
            e["script_row"] = [self.position(d), doc["name"], self.nation_code(d, doc), str(row or ""),
                               str(season or ""), "", str(d), "", str(yca), str(ypa), str(yca), str(yca),
                               str(max(yca - 45, 1)), "%d/%d/%d" % dob if dob else ""]
            e["script_team"] = self.team_name(row)
            if youth and row and "member elsewhere" not in e["case"]:
                e["cj"] = self.placement(row)        # a youth-tab member is already in the tab
        return e

    def run(self, club_list):
        squads = {}
        for cid, (label, team_ids) in club_list.items():
            progress.say("reading the FM27 squad of %s", label)
            squads[cid] = []
            for tid in team_ids:
                squads[cid] += self.nrr.search("type_id:=person && team.id:=%d" % tid, n=250)
        self.props = self.file_props({int(d["fm_id"]) for L in squads.values() for d in L
                                      if (d.get("fm_id") or "").isdigit()})
        res = []
        for cid, (label, _ids) in club_list.items():
            for k, doc in enumerate(squads[cid], 1):
                if doc.get("classification_id") != "player":
                    continue
                progress.say("(%d/%d) checking %s for %s", k, len(squads[cid]), doc["name"], label)
                res.append(self.check(cid, label, doc))
        self.build._club_cache_save(self.cache)
        return res

    def outputs(self, res):
        """The write steps' plan: youth-tab rows per squad-sheet tab, players-for-
        script rows per country tab, this country's XML changes, and the changes
        to delete later in the other files."""
        cj, pfs, xml, later = defaultdict(list), defaultdict(list), [], []
        for e in res:
            r = e.get("script_row")
            if r:
                team = int(r[3]) if r[3] else None
                if e.get("cj"):
                    where, tab, spelled = e["cj"]
                    if where.startswith("Avulsos (Peru"):
                        where, tab = "Avulsos - América do Sul", "Camadas jovens"
                    if tab == "no youth tab":
                        tab = NEW_TABS.get(where, "%s - Camadas Jovens" % where)
                    spelled = spelled or NAMED.get(team, self.team_name(team))
                    row = [e["name"], r[0], pt_nation(r[2]), spelled]
                    if where.startswith("Avulsos"):
                        na = self.team_nation(team)
                        row.append(PT_COUNTRY.get(na, na))
                    cj["%s|%s" % (where, tab)].append({"row": row, "team": team, "dbid": e["dbid"]})
                na = self.team_nation(team) if team else ""
                tab = PT_COUNTRY.get(na) or na or "?"
                if tab == na and na:
                    progress.say("no Portuguese name for %s: players-for-script tab left as %s", na, na)
                pfs[tab].append(r)
            for f in e.get("undo") or []:
                if f == self.country:
                    xml.append(("drop small changes", e["name"], e["dbid"], e["props"].get(f)))
                else:
                    later.append((f, e["name"], e["dbid"], e["props"].get(f)))
            if e["case"].startswith(("not a member - retire", "senior, no place - retire")):
                xml.append(("add backdated retirement", e["name"], e["dbid"], None))
        return {"country": self.country, "cj": cj, "pfs": pfs, "xml": xml, "later": later}


def report(res, plan, labels):
    out = []
    for label in labels:
        R = [e for e in res if e["club"] == label]
        out.append("\n===== %s %d %s" % (label, len(R), dict(Counter(e["case"] for e in R))))
        for case in sorted({e["case"] for e in R}):
            if case.startswith("edited"):
                continue
            out.append("  -- " + case)
            for e in sorted((e for e in R if e["case"] == case), key=lambda e: -(e.get("pa") or 0)):
                out.append("     %-24s %-28s age %-4s CA/PA %s/%s caps %-4s %s %s %s %s" % (
                    e["name"], e.get("team", ""), e.get("age"), e.get("ca"), e.get("pa"), e.get("caps") or "",
                    e.get("props") or "", e.get("sheet") or ("youth club: " + e["youth_club"] if e.get("youth_club") else ""),
                    ("| ROW " + " ; ".join(e["script_row"]) + " (" + e["script_team"] + ")") if e.get("script_row") else "",
                    ("| CJ %s / %s as '%s'" % tuple(e["cj"])) if e.get("cj") else ""))
    out.append("\n\n===== PLAN")
    for key, rows in sorted(plan["cj"].items()):
        out.append("\n-- youth tab %s (%d)" % (key.replace("|", " / "), len(rows)))
        out += ["     " + " | ".join(r["row"]) for r in rows]
    for tab, rows in sorted(plan["pfs"].items()):
        out.append("\n-- players-for-script, %s (%d)" % (tab, len(rows)))
        out += ["     " + " | ".join(r) for r in rows]
    out.append("\n-- %s XML (%d)" % (plan["country"], len(plan["xml"])))
    out += ["     %s: %s (%s) %s" % tuple(x) for x in plan["xml"]]
    out.append("\n-- to delete later in other files (%d)" % len(plan["later"]))
    out += ["     %s: %s (%s) %s" % tuple(x) for x in plan["later"]]
    return "\n".join(out)


def cmd_plan(a):
    od = out_dir(a.country)
    clubs = load_json(os.path.join(od, "clubs.json"))
    if clubs is None:
        sys.exit("no clubs.json: run `fm27_part2.py clubs %s` first" % a.country)
    club_list = {int(k): (v[0], v[1]) for k, v in clubs.items()}
    if a.only:
        only = {int(x) for x in a.only.split(",")}
        club_list = {k: v for k, v in club_list.items() if k in only}
    p = Planner(a.country)
    res = p.run(club_list)
    plan = p.outputs(res)
    save_json(res, os.path.join(od, "dry.json"))
    save_json(plan, os.path.join(od, "plan.json"))
    txt = report(res, plan, [v[0] for v in club_list.values()])
    with open(os.path.join(od, "plan.txt"), "w", encoding="utf-8") as fh:
        fh.write(txt)
    c = Counter(e["case"] for e in res)
    print("%d players at %d clubs -> %s" % (len(res), len(club_list), od))
    for k, v in c.most_common():
        print("  %4d  %s" % (v, k))
    print("youth rows %d, players-for-script rows %d, XML %d, delete later %d" % (
        sum(map(len, plan["cj"].values())), sum(map(len, plan["pfs"].values())), len(plan["xml"]), len(plan["later"])))


# -------------------------------------------------------------------- xml ---
def loan_clear(uid, rng):
    """No loan club, as the author's own retirements of loaned-out players write it
    before the club goes (Ttea -1; 44 in the files, 2026-12-22)."""
    v = ET.Element("record")
    ET.SubElement(v, "unsigned", id="id", value=str(int.from_bytes(b"nwvl", "big")))
    ET.SubElement(v, "large", id="Ttea", value="-1")
    import build
    return build.scalar_op(uid, "PLcl", v, rng)


def cmd_missed_xml(a):
    """Write the `missed` plans (user, 2026-12-22): cmd_xml on each missed_plan.json, one
    file after another. A plan is written once: missed_written_<date>.json marks it."""
    base = os.path.join(ROOT, "work", "part2")
    countries = [a.country] if a.country else sorted(
        os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(base, "*", "missed_plan.json")))
    for country in countries:
        plan = os.path.join(out_dir(country), "missed_plan.json")
        if glob.glob(os.path.join(out_dir(country), "missed_written_*.json")):
            print("%s: already written" % country)
            continue
        if not load_json(plan)["xml"] and not load_json(plan)["later"]:
            print("%s: nothing to write" % country)
            continue
        cmd_xml(argparse.Namespace(country=country, plan=plan))
        shutil.copy2(plan, os.path.join(out_dir(country), "missed_written_%s.json"
                                        % datetime.datetime.now().strftime("%Y%m%d-%H%M")))


def cmd_xml(a):
    """Back the file up, drop the small changes of the placed players, add a
    backdated retirement (no club + one PErt on 30/6/2024) for those removed."""
    import build
    import fm27_fix as F
    import fm_names
    import name_rebuilt_records as nrr
    S = fm_names.UID_SCALE
    fm27 = shared("fm27", lambda: F.Edition(27))
    namer = fm_names.Names()
    loans = 0
    plan = load_json(a.plan or os.path.join(out_dir(a.country), "plan.json"))
    path = country_xml(a.country)
    backup = os.path.join(files_dir(), "backup", "FMPT Legends - %s - target2026 - before part2 %s.xml"
                          % (a.country, datetime.date.today().isoformat()))
    os.makedirs(os.path.dirname(backup), exist_ok=True)
    if os.path.exists(backup):
        # a second write the same day (parked players, then the clubs) keeps its
        # own copy: England's clubs write found the parked backup and made none
        # (2026-12-12)
        backup = backup[:-4] + datetime.datetime.now().strftime(" %H%M.xml")
    shutil.copy2(path, backup)
    drop = {str(x[2] * S) for x in plan["xml"] if x[0] == "drop small changes"}
    retire = [x[2] for x in plan["xml"] if x[0] == "add backdated retirement"]
    retire_uids = {str(d * S) for d in retire}
    tree = ET.parse(path)
    changes = tree.getroot().find('list[@id="db_changes"]')
    gone = 0
    # a retirement replaces whatever small changes the file had for him
    for rec in list(changes):
        u = rec.find('large[@id="db_unique_id"]')
        if u is not None and u.get("value") in (drop | retire_uids):
            changes.remove(rec)
            gone += 1
    docs = nrr.people(retire)
    added = 0
    for d in retire:
        uid = d * S
        rng = random.Random(uid)
        progress.say("retiring %s (no club, retired 30/6/2024)", (docs.get(d) or {}).get("name") or d)
        team = int(((docs.get(d) or {}).get("team") or {}).get("fm_id") or 0)
        # his contract decides; the index may only know the club he is on loan at
        own = fm27.contract_club(d) or 0
        if own > 0 and team and team != own and not F.club_family(team, own, namer):
            changes.append(loan_clear(uid, rng))
            added += 1
            loans += 1
        team = own if own > 0 else team
        if team:
            odvl = ET.Element("record")
            ET.SubElement(odvl, "unsigned", id="id", value="1868854892")
            ET.SubElement(odvl, "integer", id="Ttea", value=str(team))
            changes.append(build.scalar_op(uid, "Pcti", ET.Element("null"), rng, odvl))
            added += 1
        for op in build.retirement_ops(uid, rng, RETIRE_DATE):
            changes.append(op)
            added += 1
    tree.write(path, encoding="unicode", xml_declaration=False)
    print("%s: removed %d records (%d players), added %d (%d retirements, %d with the loan cleared); backup %s"
          % (a.country, gone, len(drop | retire_uids), added, len(retire), loans, backup), flush=True)
    # the changes in other files go to the delete-later list
    dl_path = os.path.join(ROOT, "legends", "part2_delete_later.json")
    dl = load_json(dl_path, [])
    have = {(x["file"], x["dbid"]) for x in dl}
    why = "Part 2 (%s run, %s): a squad player whose changes belong in no other file" % (
        a.country, datetime.date.today().isoformat())
    new = [{"file": f, "name": n, "dbid": d, "changes": c or {}, "why": why}
           for f, n, d, c in plan["later"] if (f, d) not in have]
    if new:
        save_json(dl + new, dl_path)
    print("%d entries added to %s" % (len(new), dl_path))


# ------------------------------------------------------------------ youth ---
# squad spreadsheet -> youth tab -> sheet id (the gid in the tab's link)
SID = {("China", "China - Camadas Jovens"): 1719148142,    # made by England Part 2 (2026-12-12)
       ("Portugal", "Camadas Jovens"): 305147662, ("Brasil", "Camadas Jovens"): 1903841201,
       ("Bélgica", "Bélgica - Camadas Jovens"): 545690891, ("Espanha", "Espanha - CJ"): 8626514,
       ("Itália", "Itália - Primavera"): 1111778258, ("Argentina", "Argentina - Camadas Jovens"): 1942387323,
       ("Avulsos - América do Sul", "Camadas jovens"): 544959554,
       ("Alemanha", "Alemanha - CJ"): 1741989129, ("Avulsos - América do Norte", "Camadas jovens"): 1688818967,
       ("Avulsos - Europa", "Camadas jovens"): 735278878, ("Avulsos - África", "Camadas jovens"): 819594948,
       ("Avulsos - Ásia e Oceânia", "Camadas jovens"): 1700000003, ("Dinamarca", "Dinamarca - CJ"): 583096370,
       ("França", "França - CJ"): 468174960, ("Inglaterra", "Camadas Jovens"): 676349231,
       ("Países Baixos", "Países Baixos - CJ"): 928209655, ("Suécia", "Suécia - Camadas Jovens"): 1993946801,
       ("Suíça", "Switzerland - CJ"): 468706216, ("Sérvia", "Sérvia - Camadas Jovens"): 519352086,
       ("Áustria", "Áustria - Camadas Jovens"): 574548539, ("Ucrânia", "Ucrânia - Camadas Jovens"): 983215303,
       # created by Part 2 on 2026-11-17
       ("Bulgária", "Bulgária - Camadas Jovens"): 1700000004, ("Chéquia", "República Checa - Camadas Jovens"): 1700000005,
       ("Croácia", "Croácia - Camadas Jovens"): 1700000006, ("Eslováquia", "Eslováquia - Camadas Jovens"): 1700000007,
       ("Grécia", "Grécia - Camadas Jovens"): 1700000008, ("México", "México - Camadas Jovens"): 1700000009,
       ("Hungria", "Hungria - Camadas Jovens"): 1700000010,
       ("Polónia", "Polónia - Camadas Jovens"): 1700000001, ("Noruega", "Noruega - Camadas Jovens"): 1700000002,
       # found for Spain Part 2 (2026-12-08)
       ("Estados Unidos da América", "Camadas Jovens"): 1368168491, ("Escócia", "Camadas Jovens"): 1834344107,
       ("Roménia", "Roménia - Camadas Jovens"): 394962847, ("Turquia", "Turquia - Camadas Jovens"): 999993960,
       ("Japão", "Japão - Camadas Jovens"): 1721333786, ("Rússia", "Rússia - Camadas Jovens"): 1723598620}
# tabs whose order column is a formula (copied down after every write)
FORMULA_TABS = {("Portugal", "Camadas Jovens"), ("Espanha", "Espanha - CJ"), ("Itália", "Itália - Primavera")}
BY_NAME = {"Brasil", "Argentina"}
EN_EXTRA = {"Irlanda do Norte": "Northern Ireland", "Maurícia": "Mauritius", "Iraque": "Iraq", "Arménia": "Armenia",
            "Ilhas Turcas e Caicos": "Turks and Caicos Islands", "Santa Lúcia": "Saint Lucia", "Namíbia": "Namibia",
            "Argélia": "Algeria", "Curaçau": "Curaçao", "Canadá": "Canada", "Estados Unidos": "United States",
            "Jordânia": "Jordan", "Comores": "Comoros", "Benim": "Benin", "Serra Leoa": "Sierra Leone",
            "RD Congo": "DR Congo", "Indonésia": "Indonesia", "Gabão": "Gabon", "Moldávia": "Moldova",
            "Madagáscar": "Madagascar", "Irão": "Iran", "Ruanda": "Rwanda"}


def en_nat(nat):
    """A youth row's nation in English, for the tabs written in English
    (England): the hand map, else the Portuguese table read backwards."""
    if nat in EN_EXTRA:
        return EN_EXTRA[nat]
    if nat in EN_NAT:
        return EN_NAT[nat]
    for en, pt in PT_COUNTRY.items():
        if pt == nat:
            return en[4:] if en.startswith("The ") else en
    return nat


SPELL = {("Espanha", "Mallorca"): "Real Mallorca", ("Espanha", "Alavés"): "Deportivo Alavés"}
ORDEM = {"GR": 1, "DC": 2, "DD": 3, "DE": 4, "Mdef": 5, "MDef": 5, "MC": 6, "MAC": 7, "MO": 7, "ED": 8, "EE": 9, "PL": 10}
EN_POS = {"GR": "GK", "DC": "CB", "DD": "RB", "DE": "LB", "Mdef": "DM", "MDef": "DM", "MC": "CM", "MAC": "AM",
          "MO": "AM", "ED": "RW", "EE": "LW", "PL": "ST"}
EN_NAT = {"São Cristóvão e Neves": "Saint Kitts and Nevis", "Trindade e Tobago": "Trinidad and Tobago",
          "Tajiquistão": "Tajikistan", "Líbia": "Libya", "Portugal": "Portugal", "Espanha": "Spain", "Inglaterra": "England", "Escócia": "Scotland",
          "Áustria": "Austria", "Colômbia": "Colombia", "Bélgica": "Belgium", "França": "France", "Brasil": "Brazil",
          "Timor-Leste": "Timor-Leste", "Macau": "Macau", "Nigéria": "Nigeria", "Gana": "Ghana", "Irlanda": "Ireland",
          "País de Gales": "Wales", "Alemanha": "Germany", "Países Baixos": "Netherlands", "Itália": "Italy",
          "Camarões": "Cameroon", "Costa do Marfim": "Ivory Coast", "Senegal": "Senegal", "Guiné-Bissau": "Guinea-Bissau",
          "Cabo Verde": "Cape Verde", "Angola": "Angola", "Estados Unidos": "USA", "Jamaica": "Jamaica",
          "Roménia": "Romania", "Sérvia": "Serbia", "Nigéria": "Nigeria",
          "Finlândia": "Finland", "Ilhas Faroé": "Faroe Islands", "Irlanda do Norte": "Northern Ireland",
          "Suécia": "Sweden", "Noruega": "Norway", "Dinamarca": "Denmark", "Islândia": "Iceland",
          "Polónia": "Poland", "Suíça": "Switzerland", "Croácia": "Croatia", "Grécia": "Greece"}


def new_tab(sid, title, header, rows):
    """A new youth tab in the Belgica CJ tab's look, placed last."""
    def cell(v, head=False, first=False):
        b = {"bottom": {"style": "SOLID"}, "right": {"style": "SOLID"}}
        if head:
            b["top"] = {"style": "SOLID"}
        if first:
            b["left"] = {"style": "SOLID"}
        tf = {"fontFamily": "Source Sans Pro"}
        if head:
            tf.update(bold=True, fontSize=11)
        return {"userEnteredValue": {"stringValue": v},
                "userEnteredFormat": {"textFormat": tf, "verticalAlignment": "MIDDLE", "borders": b}}
    data = [{"values": [cell(h, True, i == 0) for i, h in enumerate(header)]}] + \
           [{"values": [cell(v, False, i == 0) for i, v in enumerate(r)]} for r in rows]
    width = lambda c, px: {"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "COLUMNS",
                                                                   "startIndex": c, "endIndex": c + 1},
                                                         "properties": {"pixelSize": px}, "fields": "pixelSize"}}
    return [{"addSheet": {"properties": {"title": title, "sheetId": sid,
                                         "gridProperties": {"rowCount": 200, "columnCount": max(6, len(header)),
                                                            "frozenRowCount": 1}}}},
            {"updateCells": {"start": {"sheetId": sid, "rowIndex": 0, "columnIndex": 0},
                             "fields": "userEnteredValue,userEnteredFormat", "rows": data}},
            width(0, 160), width(3, 150)]


def num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def cmd_youth(a):
    """Youth-tab rows into the squad sheets, inside the club's block in the tab's
    own order (an order column, else by name for Brasil/Argentina, else at the end
    of the block); a club with no block starts one in alphabetical place, an
    Avulsos club after the last club of its country. England's tab is in English.
    A sheet with no youth tab gets a new one."""
    import xlsx_read
    import fm27_fix as F
    import fm27_membership as M
    import fm_names
    import build
    namer = fm_names.Names()
    cache = build._club_cache()

    def resolve(t, n):
        h = build.resolve_club(t, n, cache)
        return F.as_dbid(h["id"]) if h else None
    clubs = M.Clubs(namer, resolve)
    fam = lambda x, y: F.club_family(x, y, namer)
    ids = load_json(os.path.join(ROOT, "work", "squad_sheet_ids.json"))
    plan = load_json(a.plan or os.path.join(out_dir(a.country), "plan.json"))
    od = os.path.join(out_dir(a.country), tag(a) + "youth")
    os.makedirs(od, exist_ok=True)
    by_sheet = defaultdict(list)
    for key, rows in sorted(plan["cj"].items()):
        sheet, tab = key.split("|")
        # a tab name read from an xlsx export is cut to 31 characters
        tab = next((t for s_, t in SID if s_ == sheet and t != tab and t.startswith(tab) and len(tab) == 31), tab)
        by_sheet[sheet].append((tab, rows))
    for sheet, tabs in by_sheet.items():
        reqs = []
        xlsx = os.path.join(ROOT, "work", "squad_sheets", "%s.xlsx" % sheet)
        book = xlsx_read.read(xlsx) if os.path.exists(xlsx) else {}
        # an xlsx export cuts tab names to Excel's 31 characters ("República Checa -
        # Camadas Jovens" reads "... Joven"): key them back by the full name
        for t, _ in tabs:
            if t not in book and len(t) > 31 and t[:31] in book:
                book[t] = book.pop(t[:31])
        for tab, rows in tabs:
            if (sheet, tab) in SID and tab not in book:
                sys.exit("%s / %s exists but the export %s predates it: export the sheet again" % (sheet, tab, xlsx))
            if tab in book and (sheet, tab) not in SID:
                sys.exit("%s / %s has no sheet id: add its gid to SID" % (sheet, tab))
            if tab not in book:
                sid = 1700000000 + (sum(map(ord, sheet + tab)) * 7919) % 99999989
                rows = sorted(rows, key=lambda r: (r["row"][3].casefold(), ORDEM.get(r["row"][1], 99)))
                reqs += new_tab(sid, tab, ["Jogador", "Posição", "País", "Equipa"], [r["row"][:4] for r in rows])
                print("%-26s NEW TAB %s (%d rows, sheet id %d - add it to SID)" % (sheet, tab, len(rows), sid))
                continue
            sid = SID[(sheet, tab)]
            cells = book[tab]
            nr = max(r for r, _ in cells)
            nc = max(c for _, c in cells)
            get = lambda r, c: str(cells.get((r, c)) or "").strip()
            hr = next(r for r in range(1, 6) if any(M.plain(get(r, c)) in ("jogador", "nome", "player") for c in range(1, nc + 1)))
            lab = {M.plain(get(hr, c)): c for c in range(1, nc + 1) if get(hr, c)}
            cn = lab.get("jogador") or lab.get("nome") or lab.get("player")
            cp, cx = cn + 1, cn + 2
            ct = lab.get("equipa") or lab.get("clube") or lab.get("team")
            cpc = lab.get("pais do clube")
            english = "player" in lab
            last = max(r for r in range(hr + 1, nr + 1) if get(r, cn))
            # an order column: labelled Ordem, or the column after the last one
            # with numbers on most rows (Spain, Italy)
            co = lab.get("ordem")
            if not co:
                nxt = (cpc or ct) + 1
                filled = [get(r, nxt) for r in range(hr + 1, last + 1) if get(r, cn)]
                if filled and sum(1 for v in filled if num(v) is not None) > 0.8 * len(filled):
                    co = nxt
            width = max(c for c in (cn, cp, cx, ct, cpc or 0, co or 0) if c) - cn + 1
            data = {r: {c: get(r, c) for c in range(cn, cn + width)} for r in range(hr + 1, last + 1)}
            nation = F.SHEET_NATION.get(sheet)
            uses_mo = sum(1 for d in data.values() if d[cp].startswith("MO")) > sum(1 for d in data.values() if d[cp].startswith("MAC"))
            uses_MDef = sum(1 for d in data.values() if d[cp].startswith("MDef")) > sum(1 for d in data.values() if d[cp].startswith("Mdef"))
            inserts = {}
            for item in rows:
                row, team = item["row"], item["team"]
                name, pos, nat = row[0], row[1], row[2]
                if uses_mo and pos == "MAC":
                    pos = "MO"
                if uses_MDef and pos == "Mdef":
                    pos = "MDef"
                exact, loose = [], []
                for t in dict.fromkeys(d[ct] for d in data.values() if d[ct]):
                    rid = resolve(t, nation)
                    if rid == team:
                        exact.insert(0, t)          # the club itself before a relative (Vitoria SC, not FC)
                    elif rid and fam(rid, team):
                        exact.append(t)
                    elif clubs.same(t, nation, team, fam) and not names_another_club(t, rid, team, clubs, fam, namer):
                        loose.append(t)             # "Real Mallorca", "Deportivo Alaves" - never another
                                                    # club's own name (OFK Beograd for Partizan, 2026-12-12)
                mine = exact or loose
                spelled = mine[0] if mine else SPELL.get((sheet, row[3]), row[3])
                if not mine and names_another_club(spelled, resolve(spelled, nation), team, clubs, fam, namer):
                    # a plan made before 2026-12-12 may carry another club's name here
                    namer.fetch([("team", team)])
                    spelled = (namer.entry("team", team) or {}).get("n") or spelled
                # the club's block: its longest run of consecutive rows
                runs, cur = [], []
                for r in sorted(data):
                    if data[r][ct] == spelled and (not cur or r == cur[-1] + 1):
                        cur.append(r)
                    elif data[r][ct] == spelled:
                        runs.append(cur)
                        cur = [r]
                runs.append(cur)
                block = max(runs, key=len)
                if block:
                    at = block[-1] + 1
                    if co:
                        after = [r for r in block if (num(data[r][co]) or 99) <= ORDEM.get(pos, 99)]
                        at = (after[-1] + 1) if after else block[0]
                    elif sheet in BY_NAME:
                        after = [r for r in block if data[r][cn].casefold() <= name.casefold()]
                        at = (after[-1] + 1) if after else block[0]
                elif cpc:
                    same = [r for r, d in data.items() if d[ct] and d[cpc].casefold() == (row[4] if len(row) > 4 else "").casefold()]
                    at = (same[-1] + 1) if same else last + 1
                else:
                    later = [r for r, d in data.items() if d[ct] and d[ct].casefold() > spelled.casefold()]
                    at = later[0] if later else last + 1
                vals = {cn: name, cp: EN_POS.get(pos, pos) if english else pos,
                        cx: en_nat(nat) if english else nat, ct: spelled}
                if cpc:
                    vals[cpc] = row[4] if len(row) > 4 else ""
                if co:
                    vals[co] = ORDEM.get(pos, "")
                inserts.setdefault(at, []).append([vals.get(c, "") for c in range(cn, cn + width)])
                print("%-26s %-24s %-5s -> %-32s row %d (%s)" % (sheet, name, pos, spelled, at,
                                                               "in its block" if block else "new block"))
            for at in sorted(inserts, reverse=True):          # bottom-up: row numbers stay valid
                vs = sorted(inserts[at], key=lambda v: (v[ct - cn] != (data.get(at - 1) or {}).get(ct),
                                                     v[ct - cn].casefold(), ORDEM.get(v[cp - cn], 99)))
                reqs.append({"insertDimension": {"range": {"sheetId": sid, "dimension": "ROWS", "startIndex": at - 1,
                                                           "endIndex": at - 1 + len(vs)}, "inheritFromBefore": at > hr + 1}})
                reqs.append({"updateCells": {"start": {"sheetId": sid, "rowIndex": at - 1, "columnIndex": cn - 1},
                                             "fields": "userEnteredValue",
                                             "rows": [{"values": [{"userEnteredValue": {"numberValue": v} if isinstance(v, int)
                                                                   else {"stringValue": v}} for v in r]} for r in vs]}})
            if co and (sheet, tab) in FORMULA_TABS:
                end = last + sum(map(len, inserts.values()))
                # the first data row's formula, wherever the inserts above it pushed it:
                # rows inserted AT the first data row (Espanha's "A." clubs) sit above it
                # and are blank, so copying row hr+1 itself would wipe the column
                top = hr + len(inserts.get(hr + 1, []))
                src = {"sheetId": sid, "startRowIndex": top, "endRowIndex": top + 1, "startColumnIndex": co - 1, "endColumnIndex": co}
                dst = dict(src, startRowIndex=hr, endRowIndex=end)
                reqs.append({"copyPaste": {"source": src, "destination": dst, "pasteType": "PASTE_FORMULA"}})
        path = os.path.join(od, "%s.json" % sheet)
        save_json({"spreadsheetId": ids.get(sheet), "requests": reqs}, path)
        if not ids.get(sheet):
            print("!! no spreadsheet id for %s in work/squad_sheet_ids.json" % sheet)
    build._club_cache_save(cache)
    print("requests in", od)


# -------------------------------------------------------------------- pfs ---
def cmd_pfs(a):
    """Players-for-script rows per tab, as typed values: numbers stay numbers and
    the date of birth is a date serial (days since 30/12/1899), ready for the
    Sheets connector's append_values."""
    plan = load_json(a.plan or os.path.join(out_dir(a.country), "plan.json"))
    out = {}
    for tab, rows in plan["pfs"].items():
        typed = []
        for r in rows:
            t = []
            for i, v in enumerate(r):
                if i == 13 and v:
                    d, m, y = map(int, v.split("/"))
                    t.append((datetime.date(y, m, d) - datetime.date(1899, 12, 30)).days)
                elif re.fullmatch(r"-?\d+", v or ""):
                    t.append(int(v))
                else:
                    t.append(v)
            typed.append(t)
        out[tab] = typed
    path = os.path.join(out_dir(a.country), tag(a) + "pfs.json")
    save_json(out, path)
    for tab, rows in sorted(out.items()):
        print("%-24s %d rows" % (tab, len(rows)))
    print("->", path)


def tag(a):
    """'parked_' for a parked plan, so its outputs never overwrite the squad run's."""
    name = os.path.basename(a.plan or "")
    return next((t for t in ("parked_", "missed_") if name.startswith(t)), "")


def cmd_written(a):
    od = out_dir(a.country)
    dst = os.path.join(od, "%swritten_%s.json" % (tag(a), datetime.datetime.now().strftime("%Y%m%d-%H%M")))
    shutil.copy2(a.plan or os.path.join(od, "plan.json"), dst)
    print("->", dst)


# ----------------------------------------------------------------- parked ---
PARKING = {8877820: "Sporting Clube de Arcozelo", 2000005223: "Unknown Club (Portugal)"}


def cmd_parked(a):
    """Every non-legend player record whose club is a parking club, per file."""
    by_file = defaultdict(list)
    with open(os.path.join(ROOT, "legends", "players_index.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if (r["club"].isdigit() and int(r["club"]) in PARKING and r["legend"] != "yes"
                    and r["role"] == "player" and r["dbid"]):
                by_file[r["file"]].append(r)
    for country, recs in sorted(by_file.items()):
        if a.country and country != a.country:
            continue
        p = Planner(country)
        import name_rebuilt_records as nrr
        docs = {}
        for r in recs:
            hit = nrr.search("type_id:=person && fm_id:=%s" % r["dbid"], n=1)
            if hit:
                docs[int(r["dbid"])] = hit[0]
        p.props = p.file_props(set(docs))
        res = []
        for k, r in enumerate(recs, 1):
            d = int(r["dbid"])
            label = "parked at %s" % PARKING[int(r["club"])]
            doc = docs.get(d)
            progress.say("(%d/%d) %s: %s", k, len(recs), country, r["name"])
            if not doc:
                res.append(dict(club=label, name=r["name"], dbid=d, case="not in the name index"))
                continue
            team = doc.get("team") or {}
            if not team:
                doc["team"] = team = {"name": "(free agent)"}
            cid = int(team["id"]) if str(team.get("id") or "").isdigit() else 0   # 0: no club, matches none
            e = p.check(cid, label, doc)
            e["fm27_club"] = team.get("name") or ""
            res.append(e)
        p.build._club_cache_save(p.cache)
        plan = p.outputs(res)
        od = out_dir(country)
        save_json(res, os.path.join(od, "parked_dry.json"))
        save_json(plan, os.path.join(od, "parked_plan.json"))
        labels = sorted({e["club"] for e in res})
        with open(os.path.join(od, "parked_plan.txt"), "w", encoding="utf-8") as fh:
            fh.write(report(res, plan, labels))
        c = Counter(e["case"] for e in res)
        print("%s: %d parked players -> %s" % (country, len(res), od))
        for k_, v in c.most_common():
            print("  %4d  %s" % (v, k_))


def judged_dbids():
    """Every player some Part 2 plan already judged, any country (dry runs and the
    parked players, and Portugal's from before this script)."""
    out = set()
    files = (glob.glob(os.path.join(ROOT, "work", "part2", "*", "dry.json"))
             + glob.glob(os.path.join(ROOT, "work", "part2", "*", "parked_dry.json"))
             + glob.glob(os.path.join(ROOT, "work", "part2_dry*.json")))
    for f in files:
        data = load_json(f)
        if isinstance(data, dict):
            data = [e for v in data.values() if isinstance(v, list) for e in v]
        for e in data or []:
            # "loaned in" left him to his contracting club: not judged (user's Vicenza
            # list, 2026-12-22: Meneguzzo, skipped at Atalanta)
            if (isinstance(e, dict) and str(e.get("dbid") or "").isdigit()
                    and not (e.get("case") or "").startswith("loaned in")):
                out.add(int(e["dbid"]))
    return out


def cmd_missed(a):
    """Players the plans never saw (user, 2026-12-21). The plans listed a club's squad
    from the name index, which files a player out on loan under the loan club: Lamine
    Ballo (Inter, at AlbinoLeffe) and Vicenza's Romio and Meneguzzo were never judged.
    This takes every FM27 player whose CONTRACT is at one of the country's Part 2 clubs
    (main or B side, `Edition.contract_club`) and no plan judged, and runs the same
    check on him. Dry only: missed_dry.json, missed_plan.json, missed_plan.txt."""
    import fm27_fix as F
    import name_rebuilt_records as nrr
    seen = judged_dbids()
    fm27 = shared("fm27", lambda: F.Edition(27))
    countries = [a.country] if a.country else sorted(
        os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(ROOT, "work", "part2", "*", "clubs.json")))
    at = defaultdict(list)                          # contract club DBID -> players
    for d in fm27.db.prows:
        if d not in seen and fm27.type(d) in (2, 3):
            at[fm27.contract_club(d)].append(d)
    jobs = {}
    for country in countries:
        side = {}                                   # contract club DBID -> (main DBID, label)
        for cid, v in (load_json(os.path.join(out_dir(country), "clubs.json")) or {}).items():
            for tid in v[1]:
                hit = nrr.search("type_id:=team && id:=%d" % tid, n=1)
                if hit and str(hit[0].get("fm_id") or "").isdigit():
                    side[int(hit[0]["fm_id"])] = (int(cid), v[0])
        # players an earlier run of this command settled are kept as they are
        old = {e["dbid"]: e for e in load_json(os.path.join(out_dir(country), "missed_dry.json"), [])
               if not e["case"].startswith(("loaned in", "not in the name index"))}
        found = [(d, side[c]) for c in side for d in at.get(c, ()) if d not in old]
        if found:
            jobs[country] = (side, old, found)
        else:
            print("%s: nobody new" % country)
    fresh = {d for _s, _o, found in jobs.values() for d, _ in found}
    for country, (side, old, found) in jobs.items():
        p = Planner(country)
        p.contract_here = set(side)
        p.props = p.file_props(fresh, fresh=True) if fresh else p.file_props(set())
        fresh = set()                               # one read of the 33 files does for all
        res = list(old.values())
        for k, (d, (cid, label)) in enumerate(found, 1):
            hit = nrr.search("type_id:=person && fm_id:=%d" % d, n=1)
            doc = hit[0] if hit else index_doc(fm27, d)
            progress.say("(%d/%d) %s: %s", k, len(found), country, doc["name"])
            if not doc.get("team"):
                doc["team"] = {"name": "(none in the index)"}
            e = p.check(cid, label, doc)
            e["index_team"] = doc["team"].get("name") or ""
            res.append(e)
        p.build._club_cache_save(p.cache)
        plan = p.outputs(res)
        od = out_dir(country)
        save_json(res, os.path.join(od, "missed_dry.json"))
        save_json(plan, os.path.join(od, "missed_plan.json"))
        with open(os.path.join(od, "missed_plan.txt"), "w", encoding="utf-8") as fh:
            fh.write(report(res, plan, sorted({e["club"] for e in res})))
        c = Counter(e["case"] for e in res)
        print("%s: %d missed players (%d new) -> %s" % (country, len(res), len(found), od), flush=True)
        for k_, v in c.most_common():
            print("  %4d  %s" % (v, k_))


def cmd_missed_rows(a):
    """The sheet rows of every `missed` plan in one, work/part2/Missed/missed_plan.json, for
    `youth` and `pfs` (country "Missed"): each squad sheet is then written once. Clubs whose
    country was settled after the plan are placed again."""
    p, res = None, []
    settled = set(NO_NATION) | {"Unknown Club"}
    for f in sorted(glob.glob(os.path.join(ROOT, "work", "part2", "*", "missed_dry.json"))):
        for e in load_json(f):
            if not e.get("script_row") or e["dbid"] in PLACE_BY_HAND:
                continue
            p = p or Planner("Italy")
            team = int(e["script_row"][3])
            if e.get("cj") and (e["script_team"] in settled or not e["cj"][2] or p.team_nation(team) in (
                    "Trinidad and Tobago", "Rwanda", "Tajikistan")):
                e["cj"] = p.placement(team)
            res.append(dict(e, undo=[]))
    plan = p.outputs(res)
    plan.update(country="Missed", xml=[], later=[])
    path = os.path.join(out_dir("Missed"), "missed_plan.json")
    save_json(plan, path)
    print("youth rows %d in %d tabs, players-for-script rows %d in %d tabs -> %s" % (
        sum(map(len, plan["cj"].values())), len(plan["cj"]), sum(map(len, plan["pfs"].values())), len(plan["pfs"]), path))


def index_doc(fm27, d):
    """An index entry for a player the name index does not have, from FM27's names."""
    n = fm27.names(d) or {}
    full = n.get("Pfln") or " ".join(x for x in (n.get("Pfna"), n.get("Psna")) if x)
    name = n.get("Pcna") or full or "(unnamed %d)" % d
    return {"name": name, "fm_id": str(d), "search_terms": [full] if full else [], "team": None}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("clubs", cmd_clubs), ("plan", cmd_plan), ("xml", cmd_xml), ("youth", cmd_youth),
                     ("pfs", cmd_pfs), ("written", cmd_written), ("parked", cmd_parked),
                     ("missed", cmd_missed), ("missed-xml", cmd_missed_xml),
                     ("missed-rows", cmd_missed_rows)):
        p = sub.add_parser(name)
        p.add_argument("country", nargs="?" if name in ("parked", "missed", "missed-xml", "missed-rows") else None,
                       help="the file's country, as in 'FMPT Legends - <Country> - target2026.xml'")
        p.set_defaults(fn=fn)
        if name == "plan":
            p.add_argument("--only", help="club DBIDs, comma-separated")
        if name in ("xml", "youth", "pfs", "written"):
            p.add_argument("--plan", help="default work/part2/<Country>/plan.json")
        if name in ("plan", "xml"):
            p.add_argument("--rerun", action="store_true",
                           help="run it although Part 2 is written for every country (Domingos' call)")
    a = ap.parse_args()
    if a.cmd in ("plan", "xml") and not a.rerun:
        sys.exit("Part 2 is written for every country (2026-12-15) and the plans carry hand fixes: "
                 "`%s` is not run again. If Domingos decided a rerun, add --rerun." % a.cmd)
    import writer_lock
    writer_lock.hold("fm27_part2 " + a.cmd)
    a.fn(a)


if __name__ == "__main__":
    main()
