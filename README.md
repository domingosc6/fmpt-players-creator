# FMPT Players Creator

Python tooling for **FMPT Legends**, a Football Manager community database that
brings football legends into the current game. Each legend is "transported"
from his prime season into the target season, with his career history shifted
so it lines up with the new game. The project started on FM24 files, moved them
to FM26 (2025/26) and is now moving them to FM27 (2026/27).

The tools read and write **Football Manager editor changesets** (the XML files
the FM Editor imports) and, where needed, the FM release databases themselves
(FM17, FM24, FM26, FM27).

| Tool | Folder | Purpose |
|---|---|---|
| [Edition converter](#edition-converter) | `scripts/` | Moves an older edition's changesets (FM18, FM24, FM26) onto a target season: shifts dates, rebuilds careers and club spells, repairs dates of birth, and writes a report per file |
| [FM27 fix](#fm27-part-1-database-fix) | `scripts/fm27_*.py` | Fixes a converted file against the FM27 database (Part 1), decides which legends stay, and cleans the FM27 squads at the legendary clubs (Part 2) |
| [Legends Creator](#legends-creator) | `creator/` | Builds changesets from a spreadsheet: creates the legends the database lacks and fixes the ones it already has, using public football data sources |
| [Placements](#placements) | `placements/` | Proposes a club and a squad slot (senior, youth or retired) for each player on a sheet, from FM26 careers, international caps and squad sizes |

Every command in this file can be run by hand. The [Runbook](#runbook) at the
end walks through every job the project has done, in order, with the exact
commands.

**Working on the project with someone else, or for the first time?** Start with
[`COLLABORATING.md`](COLLABORATING.md): setup, the files to ask for, and the
rules that keep two people from overwriting each other.

## Current status

As of 2026-12-21:

| Stage | Done | Open |
|---|---|---|
| FM26 to FM27 conversion | all 33 country files | |
| Part 1, database fix | run on all 33 files; Portugal checked in the editor, and the probe of the 29 other countries | editor check of Spain, Italy and England |
| Repairs from that probe (`fm27_repair.py`) | run on all 33 files 2026-12-17 | a few records by hand (`HANDOFF.md`) |
| Comparativo, Players tab | Portugal, Spain, Italy, England | the other 29, after the repairs |
| Comparativo, Staff tab | Portugal | Spain, Italy and England; the other 29 not started |
| Part 2, squads at the legendary clubs | every country (Bulgaria, China, Japan, Mexico and USA had nothing to change) | |
| Changes to delete in other files | done 2026-12-17: 821 players, 1,456 changes out of 27 files (`fm27_delete_later.py`) | six legends with 6 to 10 changes in another file; about 2,900 records no file keeps, changed in several |
| Players-for-script rows | written to the sheet for every country; the creator ran on the 4,067 negative-PA rows and they are merged into the 28 country files (2026-12-21, `fm27_pfs_creator.py`); the sheet's Created column says which rows are in a file | the 210 rows marked No (positive or blank PA), checked by the user |

The details per country, and the open questions, are in [`HANDOFF.md`](HANDOFF.md).

## Contents

- [Current status](#current-status)
- [Requirements](#requirements)
- [Installation](#installation)
- [Data that is not in the repository](#data-that-is-not-in-the-repository)
- [Edition converter](#edition-converter)
- [FM27 Part 1: database fix](#fm27-part-1-database-fix)
- [FM27 Part 2: squads at the legendary clubs](#fm27-part-2-squads-at-the-legendary-clubs)
- [Legends Creator](#legends-creator)
- [Placements](#placements)
- [Comparativo club fields](#comparativo-club-fields)
- [Tests](#tests)
- [Runbook](#runbook)
- [Repository layout](#repository-layout)
- [Further documentation](#further-documentation)

## Requirements

- **Python 3.10 or newer**, standard library only, except `scripts/pfs_to_csv.py`
  and `scripts/fm27_comparativo_xlsx.py`, which need `openpyxl`, and the tests,
  which need `pytest` (`py -m pip install openpyxl pytest`).
  **Python 3.14** is recommended. It is required to rebuild the database
  extracts, unless the `zstd` command-line tool is installed.
- **Football Manager Editor**: FM26 and FM27 for the scripts that read the
  release database. They are found automatically in any Steam library on macOS
  or Windows; set `FM26_EDITOR_DIR` / `FM27_EDITOR_DIR` to use another location. FM24 and FM17 are
  read from their game folders when a recreation needs them. Without an editor,
  copy a populated `creator/cache/` from a machine that has it.
- **Internet access**, for the FM search index and the Legends Creator's web
  sources.

Every script can be run from any directory: it locates the repository's data
from its own path. Paths given as command-line arguments are relative to the
current directory.

## Installation

### macOS

```bash
git clone <repository-url>
cd <repository>
python3 creator/create_legends.py --help
```

On macOS, prefer `/usr/bin/python3` or a python.org install. Version-manager
shims (asdf, pyenv) fail when no version is selected for the directory.

### Windows

1. Install **Python 3.14** from [python.org](https://www.python.org/downloads/)
   (select *Add python.exe to PATH*) and **Git for Windows**.
2. Clone the repository: `git clone <repository-url>`.
3. Enable Python's UTF-8 mode once, then open a new terminal:
   ```
   setx PYTHONUTF8 1
   ```
   The data files are UTF-8. The examples below also pass `-X utf8`, which
   does the same for one run.
4. Run the scripts with `py`, for example:
   ```
   py -X utf8 creator\create_legends.py "creator\inputs\<sheet>.csv"
   ```

The `.sh` scripts are Bash; on Windows, run them from Git Bash. Long scripts
print one progress line per player on stderr; set `FMPT_QUIET=1` to silence
them.

The repository stores every file byte for byte (`.gitattributes`), so line
endings are identical on every platform.

## Data that is not in the repository

The source data, caches and generated output are excluded by `.gitignore`.
Copy them into a fresh clone as needed:

| Path | Contents | Needed for |
|---|---|---|
| `FM 18 XML Files/`, `FM 24 XML Files/` | the original edition changesets (read-only sources) | the FM26 conversion |
| `FM 26 XML Files/` | FM26 conversion output: `converted_xmls/`, `final_xmls/` (the files to import), `explanations/` (reports), `probes/` | the converter and its checks |
| `../fm_26_xml_files/` | the FM26 files as the FM26 editor re-saved them (the input of the FM27 conversion) | FM27 conversion, `fm27_fix.py`, `fm27_purple.py` |
| `../FM 27 converted files/` | FM27 output, `FMPT Legends - <Country> - target2026.xml`; `old/` holds the unfixed copies (never write there), `backup/` the copies taken before a Part 2 write | everything FM27 |
| `creator/cache/` | database extracts and every web page already fetched | the Legends Creator and the FM27 scripts |
| `scripts/fm_names_cache.json` | FM search-index lookups | optional; filled as scripts run |
| `placements/xlsx/` | old copies of the squad spreadsheets | Placements |
| `work/` | shared intermediates: squad sheet exports (`work/squad_sheets/`), Comparativo dumps (`players_now.json`, `staff_now.json`), per-country extracts, Part 2 plans (`work/part2/<Country>/`), purple runs (`work/purple/`) | the FM27 scripts |

The main country files of each edition are also in the repository, in one
password-protected zip: see `archive/README.md`. `scripts/xml_archive.py` builds it.

The two sibling folders are found next to the repository, wherever it is on the
disk (`scripts/paths.py`): no script names anybody's folder. If yours are somewhere
else, set `FM27_FILES_DIR` and `FM26_FILES_DIR`.

### The id ledger

`creator/ids.json` **is** tracked. It records the id of every player the
Legends Creator or the FM27 scripts have created, so the same legend keeps the
same id across runs and machines. There must only ever be one ledger: two
diverged copies give the same player two ids, and FM then shows him twice. When
working on more than one machine, `git pull` before creating players and
commit and push `creator/ids.json` immediately afterwards.

### Files under `legends/` (tracked)

| File | Contents |
|---|---|
| `fm27_status.csv` | one row per legend per file: status colour (green, orange, yellow, red, blue, purple, pink, dropped) and the reason. Written by `fm27_fix.py` |
| `players_index.csv` | every record every FM27 file changes. Written by `legends_index.py` |
| `part2_delete_later.json` | applied by `fm27_delete_later.py`: changes Part 2 found in OTHER countries' files that must go once those files are fixed |
| `<country>_decisions.json` | the user's own decisions for a file, applied whatever the rules say (keys [below](#decisions-files)) |
| `<country>_name_aliases.json` | sheet name to record name, where the two spellings never match |
| `club_aliases.json` | clubs the name test gets wrong: pairs that are one club (AVS Futebol SAD = Desp. Aves), `{"sheet", "club", "why"}` for a sheet name it misses, `{"sheet", "not", "why"}` for a sheet name it wrongly takes for that club (FC Yerevan is not BKMA Yerevan) |

### Decisions files

Every key is optional. Record ids are strings, and each entry says who decided
and when.

| Key | Effect |
|---|---|
| `remove` | `{uid: why}`: drop every change on the record (on a finished file: `fm27_delete_later.py --decisions`) |
| `not_twin` | `{uid: why}`: keep a real record that the old-twin rule would drop |
| `same_player` | `{uid: why}`: a squad-sheet listing is this player, whatever its nationality or position says |
| `set` | `{uid: {"row": 930, "pa": -8}}`: pair the record with a Comparativo row and/or set its PA |
| `staff_row` | pair a staff record with a row of the Staff tab |
| `move` | hand changes that landed on another person's record back to their owner |
| `shift` | `{uid: {"years": -1}}`: move a legend built a season or two ahead (applied by `fm27_finish.py`) |
| `dob` | `{uid: {"date": "28/3/1996"}}`: set a date of birth (applied by `fm27_finish.py`) |
| `repair_shift` | `{uid: {"years": -1, "dob": true / false / "28/3/1996"}}`: move a career, with the birth date, without it, or to a given one (applied by `fm27_repair.py`) |
| `career` | `{uid: {"rows": [[year, club id, division id or null, apps, goals, youth 0/1, loan 0/1]]}}`: a career typed in full; the spells are derived from it, and `"now": "1/7/2026"` gives the day he joined his current club (`fm27_repair.py`) |

## Edition converter

`scripts/convert_edition.py` moves an edition's changeset onto a target season.
With `--target-season`, it computes a separate offset for each player from his
last playing season, so a file mixing several editions lands on the same
target. With `--offset`, everyone moves by the same number of years.

FM24 to FM26 (the original sources, mixed vintages):

```bash
py -X utf8 scripts/convert_edition.py "FM 24 XML Files/FMPT Legends - Italy - Squads - FM24.xml" OUT.xml --target-season 2025 --flag-year-only --rebuild-careers --drop-retired-adaptations --rebuild-real-history --names --report OUT.md
```

FM26 to FM27 (files already on 2025/26, a uniform +1):

```bash
py -X utf8 scripts/convert_edition.py "../fm_26_xml_files/FMPT Legends - Italy - Squads.xml" "../FM 27 converted files/FMPT Legends - Italy - target2026.xml" --offset 1 --from-season 2025 --shift-staff-by-edition --flag-year-only --names --report "../FM 27 converted files/FMPT Legends - Italy - target2026.md"
```

| Option | Effect |
|---|---|
| `--target-season YEAR` | make every player current for season YEAR/YEAR+1 (2025 = 2025/26), with a per-player offset |
| `--offset N` | add N years to everyone instead |
| `--from-season YEAR` | with `--offset`: the season the input is already on (2025 for an FM26 file); checks every career reads it, lists what the new edition needs a hand on, pushes expiring contracts |
| `--shift-staff-by-edition` | shift staff from the edition that last wrote their date of birth to the landing season (FM26 +1, FM24 +3, ...) |
| `--rebuild-careers` | created players: replay, clean and rewrite the playing history |
| `--rebuild-real-history` | existing database players: rebuild the playing history with the shift model |
| `--drop-retired-adaptations` | remove changes to FM retired-player entries that the legends were recreated from |
| `--shift-staff` | also shift managers and staff, by the majority player offset (off by default) |
| `--continuations {current,none,all}` | which later ids of the same person count when choosing the anchor season (default `current`) |
| `--flag-year-only` | list rows with year-only dates, which do not round-trip in the editor |
| `--names` | name people and clubs in the report, from the FM search index |
| `--report FILE.md` | write the conversion report |

`scripts/batch/batch_template.sh <scratch dir>` converts every FM24 source file
into a scratch directory without touching the published output.

### Validating a build

Before a build replaces the published files, all three checks must pass
against it:

```bash
py -X utf8 scripts/checks/diff_careers.py         <scratch dir>   # 0 regressions
py -X utf8 scripts/checks/check_spells_quality.py <scratch dir>   # problem counts must not rise
py -X utf8 scripts/checks/check_validated.py      <scratch dir>   # 0 failures
```

`check_validated.py` re-reads a list of records that have been checked by hand
in the editor. It catches regressions that aggregate checks miss, such as a
lost club spell or a transfer date flattened to the default. Add records to its
`VALIDATED` list as they are confirmed.

`checks/diff_spells.py` is only meaningful when club spells are not being
rebuilt on purpose. `checks/join_players_to_fix.py` collects every report's
"players to check" table into `final_xmls/PLAYERS TO FIX.md`.

### Modules

| Module | Role |
|---|---|
| `convert_edition.py` | the converter |
| `clean_import.py` | row model and emitter for playing-history grids |
| `probe_editor_replay.py` | replays a grid exactly as the editor applies it; use it to judge an emitted file |
| `extract_squad.py` | moves a club's people from one changeset into another, and merges |
| `fm_names.py` | club, person and nation names from the FM search index, cached in `fm_names_cache.json` |
| `fm_db_people.py`, `fm_db_world.py`, `fm_db_names.py`, `index_people.py` | readers for the FM release databases |
| `merge_changesets.py`, `rebuild_lost_records.py`, `name_rebuilt_records.py`, `reissue_nwui.py`, `repair_type_change.py`, `type_change_first.py`, `untick_late_youth.py`, `fill_attributes.py`, `fill_city_of_birth.py` | targeted repairs to an emitted changeset |

## FM27 Part 1: database fix

The converter only moves dates. Between FM26 and FM27 the database itself
changed: people were dropped, players became staff, current players changed
clubs. Part 1 fixes each converted file against FM27, decides which legends
stay, and gives every legend a status for the Comparativo sheet. Run a country
in this order:

| Step | Script | Writes |
|---|---|---|
| 1 | download the country's squad sheet as `.xlsx` into `work/squad_sheets/` (all of them, for the cross-country checks) | |
| 2 | `fm27_sheets.py` | `work/all_sheet_players.json`: every player of every squad sheet |
| 3 | `xlsx_to_dump.py` then `fm27_sheet_clubs.py` | `work/<country>_sheet_clubs.json`, `work/<country>_sheet_squads.json` |
| 4 | save the Comparativo Players tab A1:L and Staff tab as `work/players_now.json` / `work/staff_now.json` (a Sheets API `values.get` result) | |
| 5 | `fm27_fix.py` | the file fixed in place (unfixed copy in `old/`), `legends/fm27_status.csv`, `work/<country>_membership.json` |
| 6 | `fm27_purple.py` | purple (pre-FM24) profiles rebuilt by the creator in fix mode and merged into the file |
| 6b | `fm27_finish.py` | the finishing pass on the file: row dates from the spells, loans, B-team dates, days at club and nation, date moved to the nation, second names, youth international data, achievements; report `work/finish/<country>_finish.md` |
| 6c | `fm27_repair.py` | the repairs of 2026-12-15, on a FINISHED file (after Part 2): contract after the club and Full Time, home-grown, divisions, one open spell at his club, glued names, legends with no attributes; `--dry-run`, or `--out X.xml` for a trial copy; report `work/repair/<country>_repair.md` |
| 7 | `fm27_comparativo.py`, `fm27_comparativo_append.py --all`, `fm27_comparativo_rows.py`, then `fm27_comparativo_reqs.py` or `fm27_comparativo_xlsx.py` | the Comparativo statuses and the rows to append |
| 8 | `legends_index.py` | `legends/players_index.csv` |

Statuses, as the Comparativo legend colours them: **green** moved correctly,
**orange** history to fix by hand, **yellow** change of club, **red** to be
redone, **blue** wrong position or reputation, **purple** age to change or
remake as a player, **pink** wrong name, **dropped** every change removed (with
the reason).

`fm27_fix.py` options: `--dry-run` (classify and report, write nothing),
`--status-out FILE.csv`, `--fm26 FILE` (the FM26 file it came from, when not in
the default folder).

The probe cutter takes named players out of the fixed files into one small file
to check in the editor:

```bash
py -X utf8 scripts/fm27_probe_cut.py creator/out/fm27_probe/probe.xml "Portugal:Bruno Patacas;Sérgio China" "Spain:Duda"
```

Names are the `name` column of `legends/fm27_status.csv`.

## FM27 Part 2: squads at the legendary clubs

A club is legendary when the country's file has more than 10 legends at it.
`fm27_part2.py` checks the FM27 squad of each one, player by player: a player
with 5 or fewer changes in every file is placed where a squad sheet lists him,
sent to his youth club as a youth player, or retired. The full rules are in
`CLAUDE.md` §5i.

```bash
py -X utf8 scripts/fm27_part2.py clubs   Spain             # work/part2/Spain/clubs.json
py -X utf8 scripts/fm27_part2.py plan    Spain             # dry.json, plan.json, plan.txt - read plan.txt first
py -X utf8 scripts/fm27_part2.py plan    Spain --only 1478,1487
py -X utf8 scripts/fm27_part2.py xml     Spain             # writes the XML (backup first, in backup/)
py -X utf8 scripts/fm27_part2.py youth   Spain             # squad-sheet youth-tab requests
py -X utf8 scripts/fm27_part2.py pfs     Spain             # players-for-script rows per tab
py -X utf8 scripts/fm27_part2.py written Spain             # mark the plan as written
py -X utf8 scripts/fm27_part2.py parked                    # every file, or: parked Spain
```

Part 2 has been written for every country. Do not run `plan` or `xml` again on
these files: the saved plans carry fixes made by hand, and `xml` would apply
them a second time.

Three helpers go with it:

| Script | Purpose |
|---|---|
| `part2_drop_written.py <Country> ...` | takes out of a plan every player another written plan already handled (the old plan is kept as `plan_full.json`) |
| `part2_merge_plans.py <Name> <Country> ...` | merges several countries' plans into `work/part2/<Name>/plan.json`, so the Google sheets are written once for all of them |
| `part2_compact_youth.py <Country>` | shrinks the youth-tab requests for sending |

`parked` finds the current players our files once parked at a dummy club because
their club became a legend club (Sporting Clube de Arcozelo, 8877820, and 2000005223,
"Unknown Club (Portugal)" in FM's name index) and runs each through
the same check, judged at the club FM27 has him at. It writes
`work/part2/<Country>/parked_dry.json`, `parked_plan.json` and `parked_plan.txt`;
read the `.txt`, then give the write steps the plan with
`--plan work/part2/<Country>/parked_plan.json`.

`youth` and `pfs` write request files under `work/part2/<Country>/`; they are
applied to the Google sheets with the Sheets API (`spreadsheets.batchUpdate` /
`values.update`), or copied in by hand from `plan.txt`. Changes Part 2 finds in
other countries' files go to `legends/part2_delete_later.json`.

The players-for-script rows are then built by the Legends Creator and merged
into the country files by `scripts/fm27_pfs_creator.py` (runbook section 10).

## Legends Creator

`creator/create_legends.py` turns a spreadsheet of players into editor
changesets. A player the database does not have is **created**; a player it
already has is **fixed** (moved to the chosen club and prime season, with his
career history rewritten); `RET` in the Team column **retires** him.

```bash
py -X utf8 creator/create_legends.py "creator/inputs/<sheet>.csv" --import-downloads
```

| Option | Effect |
|---|---|
| `--out-dir DIR` | where the changesets and reports are written (default `creator/out/<sheet>`, named after the CSV) |
| `--only NAME` | rebuild only this player (repeatable); the others are merged from the files already in `--out-dir` |
| `--import-downloads [DIR]` | first move saved bookmarklet pages from DIR (default `~/Downloads`) into the cache |
| `--target-season YEAR` | the season the legends move to (default 2025 = 2025/26; 2026 reads FM27) |
| `--ids FILE` | the id ledger (default `creator/ids.json`) |

Each run writes one changeset and one Markdown report per player, a merged
`FMPT Legends - <sheet> - all.xml` to import, and a summary.

### Input sheet

A CSV with the columns
`Position, Name, Nation, Team[, Team Id], Season, Website[, alternate_website], Exists[, Id][, CA, PA, CR, HR, WR][, DOB]`.
Examples are in `creator/inputs/`.

| Column | Meaning |
|---|---|
| `Position` | `GK RB CB LB DM CM AM RW LW ST`, or the Portuguese `GR DD DC DE Mdef/MD MC MAC/MO ED EE PL` |
| `Team` | a club name or a club id (or use the `Team Id` column). `RET` retires the player: no club, retired on 30/6/2024 (`Exists` must hold his id) |
| `Season` | first year of his prime season (1995 = 1995/96) |
| `Website` | his page on a supported source (below) |
| `Exists` | `N` to create the player; `Y` or his database id to fix him |
| `CA, PA, CR, HR, WR` | current/potential ability and current/home/world reputation (0-200; `PA` may be negative); written only when filled. A fix never changes position or nationality |
| `DOB` | date of birth (`30/10/1975`), used by a fix when no source gives one |

**The full sheet.** The same columns plus the whole profile: names, looks, personality, a rating
per position, the 54 attributes, one Yes/No column per preferred move, job preferences, and a
`Relations` tab (favourite and disliked clubs and people, languages). Pass the workbook itself:

```
py -X utf8 creator/create_legends.py "Players for script - full.xlsx" --target-season 2026
```

- Season and Website are still needed: the career comes from them. What the sheet holds wins over
  what the sources give.
- An empty cell writes nothing. When the player is created, `No` writes nothing either; on a player
  FM already has, `No` switches the move off.
- Rate at least one position 20, or the editor makes him a 20 at centre back.
- `Relations`: `Player` is the name in the Players tab; people need their FM id and a reason, clubs
  can go by name. Rows are added to the ones FM has, never replacing them.
- `XML File`: the country file a player goes into (`Spain`, `Other Nations`...). When the sheet has it, the
  output is one XML per country in `by country/` instead of one file with everyone; a player
  whose cell is empty is listed and left out of them.
- A value off the editor's scale or an unknown column is reported in the player's `.md`, not written.

Supported sources: national-football-teams.com, Wikipedia (any language),
carrierecalciatori.it, foradejogo.net, zerozero.pt and bdfutbol.com.

zerozero and bdfutbol block automated requests. For those, open
`creator/bookmarklets/bookmarklets.html` once and drag its buttons to the
browser's bookmarks bar. Then open each player's page, click the matching
bookmarklet to save it, and run with `--import-downloads`.

### Modules

| Module | Role |
|---|---|
| `create_legends.py` | command-line entry point |
| `full_sheet.py` | the full sheet: its columns, their codes, reading and writing them |
| `build.py`, `fix.py`, `model.py` | creating a player, fixing an existing one, the shared row model |
| `fm26_people.py`, `fm26_world.py`, `fm26_history.py`, `fm26_leagues.py`, `fm26_achievements.py` | database extracts (dates of birth, cities, playing history, league history, achievements), cached in `creator/cache/` |
| `fm26_install.py` | locates the editor (`db_dir(edition)`) and decompresses its database |
| `sources/` | the web sources |
| `bookmarklets/` | the zerozero, bdfutbol and NFT bookmarklets; `make.py` regenerates them from `sources/*_extract.js` |
| `verify.py` | replays a person's club spells as the editor would, to check an emitted changeset |
| `club_overrides.json`, `division_overrides.json`, `levels.json` | hand-maintained club and division mappings and league levels |
| `template.xml` | the changeset header and footer |
| `make_package.py` | builds the standalone `Legends Creator/` folder (retired as the place to run from) |

The rules the creator follows are documented in `creator/PLAN.md`.

## Placements

`placements/` proposes where each player on a sheet should go, following the
rules in [`placements/RULES.md`](placements/RULES.md). Each step writes
a JSON file in `placements/` that the next step reads; these outputs are not
tracked. Run the steps in this order:

```bash
py -X utf8 placements/squads.py
py -X utf8 placements/find_assigned.py
py -X utf8 placements/profiles.py
py -X utf8 placements/enrich.py
py -X utf8 placements/levels.py
py -X utf8 placements/caps.py
py -X utf8 placements/caps2.py
py -X utf8 placements/digest.py
```

| Step | Output |
|---|---|
| `squads.py` | every club's senior and youth names from `xlsx/*.xlsx` → `squads.json` |
| `find_assigned.py` | squad cells that already name a sheet player → `assigned_hits.json` |
| `profiles.py` | FM26 profile per player: nation, date of birth, club, position, career → `profiles.json` |
| `enrich.py`, `levels.py` | club and competition names, nations, reputations and each club's two highest league levels → `comps.json` |
| `caps.py`, `caps2.py` | senior caps from national-football-teams.com → `caps.json` |
| `tm.py`, `wiki_pos.py` | positions and nationality from Transfermarkt and Wikipedia |
| `digest.py` | the per-player digest the proposals are written from |

`xlsx_read.py` is a minimal `.xlsx` reader with no dependencies.
`santa_clara/` runs the same pipeline for one specific sheet.

## Comparativo club fields

`comparativo/club_fields.py` reads, for every team on the Comparativo
sheet's Teams tab, the club fields FM's editor shows: stadium and capacity,
morale and training, the four youth ratings, balance, transfer budget and
monthly wages. It reads them straight from FM26's `server_db.dat`. Which FM
club a row is comes from `comparativo/fm_ids.json` ("Team|Country" → DBID).

```bash
py -3.14 -X utf8 comparativo/club_fields.py OUT.json
```

The byte layouts are written down at the top of the script. They were found on
FM26 by comparing editor exports for a handful of clubs; FM27 needs them
checked again the same way before the sheet is refreshed.

## Tests

`tests/` holds every scenario a fix or a user decision settled, so a change that
breaks one of them shows at once. Three layers:

| layer | what it covers | needs |
|---|---|---|
| rules (default) | the FM26 to FM27 shift (dates of birth, contracts, playing history, club spells, whole-grid writes, leap day, sentinels, staff by edition), the ordered-produced grid rule, membership (names, near spellings, clubs as text and as ids, CA/PA, youth, holds, protected records), spells from a career, season calendars, the editor's replay | nothing but pytest |
| `data` | named legends the user checked (Valdes, Rife, Fabian, Delph, Iborra, Pedroto, the file-ownership cases) against `legends/fm27_status.csv` and the FM27 files | the FM27 files next to the repo |
| `slow` | every FM27 file: a `db_random_id` on every change, no FM24 weight, no career past 2026; Portugal reconverted from FM26 and compared change by change | the FM26 and FM27 files |

```
py -X utf8 -m pytest -m "not data and not slow"   # rules, about 2 seconds
py -X utf8 -m pytest -m "data and not slow"       # golden records, about 20 seconds
py -X utf8 -m pytest                              # everything, a few minutes
```

The rules layer runs before every commit (`cp scripts/pre-commit .git/hooks/pre-commit`
once per clone) and on GitHub for every push (`.github/workflows/tests.yml`). Run the
`slow` layer after a country run, never while a writer is still running: the writers
hold `work/.writer.lock` (`scripts/writer_lock.py`), a second writer stops at once, and
the slow tests skip while the lock is held. `scripts/commit-msg` refuses emojis in a
commit message (`cp scripts/commit-msg .git/hooks/commit-msg`).

`tests/test_repo_hygiene.py` keeps the public repository clean: no spreadsheet or
Drive ids, no emails but GitHub noreply addresses, no FM data or `work/` files (the
encrypted zip in `archive/` is the one exception), and a
`creator/ids.json` that only ever grows. `tests/test_guards.py` covers the guards.

Claude Code sessions in this folder also run `.claude/hooks/guard.py` (wired in
`.claude/settings.json`): it refuses or asks before the actions `CLAUDE.md` lists under
"Hard rules and what enforces them", and runs the rules tests after every edit to a
script.

Fixtures are built in code by `tests/xmlkit.py` (`Changes().row(...)` writes a grid row
the way the editor does: an insert, then one cell at a time), so no FM data is in the
repository. A new rule gets a test in the same commit; a new decision on a named
legend gets a row in `tests/test_golden.py`.

## Runbook

Every job done so far, with the commands to repeat it by hand. PowerShell on
Windows; on macOS replace `py -X utf8` with `/usr/bin/python3`. Replace
`<Country>` with the name as it appears in the file names (`Portugal`,
`Spain`, `Italy`, `England`, ...) and `<country>` with the same in lower case.

### 1. Sync the ledger before any run

```powershell
git pull
```

After any run that created players (creator, `fm27_fix.py` recreations,
Part 2):

```powershell
git add creator/ids.json; git commit -m "chore: ids ledger"; git push
```

### 2. FM24 to FM26: convert one file

```powershell
py -X utf8 scripts/convert_edition.py "FM 24 XML Files/FMPT Legends - <Country> - Squads - FM24.xml" "FM 26 XML Files/converted_xmls/FMPT Legends - <Country> - target2025 - clean.xml" --target-season 2025 --flag-year-only --rebuild-careers --drop-retired-adaptations --rebuild-real-history --names --report "FM 26 XML Files/explanations/FMPT Legends - <Country> - target2025 - clean.md"
```

Portugal's FM18 file takes the same flags with its own path. Superseded
conversions go to the `old/` subfolder; only the `- clean` files are imported.

### 3. FM24 to FM26: convert everything into a scratch folder and validate

```bash
bash scripts/batch/batch_template.sh /c/tmp/scratch
py -X utf8 scripts/checks/diff_careers.py /c/tmp/scratch/batch23
py -X utf8 scripts/checks/check_spells_quality.py /c/tmp/scratch/batch23
py -X utf8 scripts/checks/check_validated.py /c/tmp/scratch/batch23
py -X utf8 scripts/checks/join_players_to_fix.py
```

### 4. FM26 legends the database dropped, and type-change repairs

```powershell
py -X utf8 scripts/rebuild_lost_records.py --work work --fm26 "FM 26 XML Files/final_xmls/FMPT Legends - <Country>.xml" --fm18 "FM 18 XML Files/FMPT Legends - Portugal.xml" --out "FM 26 XML Files/final_xmls/<Country> - lost records.xml" --report lost.md
py -X utf8 scripts/repair_type_change.py IN.xml OUT.xml --report repair.md
py -X utf8 scripts/merge_changesets.py A.xml B.xml --out MERGED.xml
```

### 5. Move a club's people between two files

```powershell
py -X utf8 scripts/extract_squad.py OLD.xml NEW.xml OUT.xml --clubs 1478,1487 --report extract.md --dry-run
```

Drop `--dry-run` to write. `HANDOFF-extractor.md` explains the other options.

### 6. FM26 to FM27: convert one file, or all

```powershell
py -X utf8 scripts/convert_edition.py "../fm_26_xml_files/FMPT Legends - <Country> - Squads.xml" "../FM 27 converted files/FMPT Legends - <Country> - target2026.xml" --offset 1 --from-season 2025 --shift-staff-by-edition --flag-year-only --names --report "../FM 27 converted files/FMPT Legends - <Country> - target2026.md"
```

```bash
for f in ../fm_26_xml_files/*.xml; do c=$(basename "$f" | sed 's/^FMPT Legends - //; s/ - Squads\.xml$//; s/\.xml$//'); py -X utf8 scripts/convert_edition.py "$f" "../FM 27 converted files/FMPT Legends - $c - target2026.xml" --offset 1 --from-season 2025 --shift-staff-by-edition --flag-year-only --names --report "../FM 27 converted files/FMPT Legends - $c - target2026.md"; done
```

Rerun the conversion before `fm27_fix.py` on any file converted before
2026-11-13 (whole-grid writes were not shifted until then).

### 7. FM27 Part 1 for one country

**Every country now has its Part 2 written, so do not rerun these steps on the
current files as they are.** `fm27_fix.py` starts again from the unfixed copy and
loses the Part 2 changes. `fm27_purple.py` and `fm27_finish.py` recognise a rerun
by the size and time of the file they last wrote; Part 2 has changed the file
since, so they would treat it as new and apply their work a second time. The
steps below are for a new country file, or for a rerun planned together with
putting Part 2 back.

Squad sheets: in Google Drive, download each country's squad spreadsheet as
`.xlsx` into `work/squad_sheets/`, named after the spreadsheet. Then:

```powershell
py -X utf8 scripts/fm27_sheets.py
py -X utf8 scripts/xlsx_to_dump.py "work/squad_sheets/<squad sheet title>.xlsx" work/<country>_squad_sheet_raw.json
py -X utf8 scripts/fm27_sheet_clubs.py <Country> work/<country>_squad_sheet_raw.json
```

Comparativo: save the Players tab (A1:L, every row) and the Staff tab as
`work/players_now.json` and `work/staff_now.json` in the shape
`{"values": [[...], ...]}` (a Sheets API `values.get` answer, or a CSV export
turned into that shape). Then fix the file, with a dry run first:

```powershell
py -X utf8 scripts/fm27_fix.py "../FM 27 converted files/FMPT Legends - <Country> - target2026.xml" --dry-run
py -X utf8 scripts/fm27_fix.py "../FM 27 converted files/FMPT Legends - <Country> - target2026.xml"
```

`fm27_fix.py` always starts again from `old/<name> - unfixed.xml`, so a rerun
never fixes twice. Read the dropped/held lines it prints, and put any decision
of your own in `legends/<country>_decisions.json`:

```json
{"remove": {"3998172387608263872": "Adolfo Aldana Torres (created, Coruna) - user, 2026-12-08"}}
```

Purple profiles (attributes from before FM24) are then rebuilt by the creator
and merged in. A first run calls the creator; `--no-creator` reuses its last
output and only merges again:

```powershell
py -X utf8 scripts/fm27_purple.py <Country>
py -X utf8 scripts/fm27_purple.py <Country> --no-creator
```

Who was skipped and why is in `work/purple/<country>_skipped.md`. A rerun of
`fm27_fix.py` must be followed by `fm27_purple.py <Country> --no-creator`.
If that rerun gave a purple player another club (Víctor Valdés, Spain), rerun
the creator for him alone, with his record id; everyone else keeps their
changes:

```powershell
py -X utf8 scripts/fm27_purple.py Spain --only 3539220556452583
```

Then the finishing pass, always last (it keeps the file as purple left it in
`work/finish/<country>_prefinish.xml`, so a rerun never finishes twice):

```powershell
py -X utf8 scripts/fm27_finish.py <Country>
py -X utf8 scripts/fm27_finish.py <Country> --dry-run
```

`--dry-run` writes only the report: the second names it would change (and the
ones it leaves for you because they are not names), the youth players whose
international data it clears, the achievements it removes, and per player the
row dates, loans, B-team dates and days at club it writes. A rerun of
`fm27_fix.py` is followed by `fm27_purple.py --no-creator`, then `fm27_finish.py`.

Your own verdicts for a country go in `legends/<country>_decisions.json`
(every key is listed under [Decisions files](#decisions-files)), and names a legend also goes by in
`legends/<country>_name_aliases.json`.

Index every record of every FM27 file:

```powershell
py -X utf8 scripts/legends_index.py "../FM 27 converted files"
```

Check a few players in the editor:

```powershell
py -X utf8 scripts/fm27_probe_cut.py creator/out/fm27_probe/probe.xml "<Country>:Name One;Name Two"
```

Gaps in a finished file (main position, nationality, first or second name, date of birth)
go under `"fill"` in the country's decisions file, then:

```powershell
py -X utf8 scripts/fm27_fill.py <Country>
```

### 8. FM27 statuses into the Comparativo

```powershell
py -X utf8 scripts/fm27_comparativo.py <Country>
py -X utf8 scripts/fm27_comparativo_append.py <Country> --all
py -X utf8 scripts/fm27_comparativo_rows.py <Country> work/players_now.json
```

`work/kl.tsv` then holds `row, Obs., FM27` for the existing rows the country
claims, and `work/app.tsv` the rows to append (columns B..L). By hand: paste
`app.tsv` below the last row of the Players tab from column B, and type each
`kl.tsv` line's K and L into its row. With the Sheets API: upload `app.tsv`
into a temporary tab, note its sheet id, and build the batchUpdate requests:

```powershell
py -X utf8 scripts/fm27_comparativo_reqs.py <Country> <last filled row> <grid row count> <temp tab sheet id>
```

It writes `work/<country>_f<i>.json` chunks to send in order. Add a fifth
argument, the sheet id of a temp tab holding the whole new FM27 column (rows 1
to the last filled row, one value per line), to write every status in one paste
instead of one request per row.

A block of several hundred rows goes in faster as one formatted sheet. Save the
Players tab's G:J formats (a `spreadsheets.get` answer with grid data) as
`work/players_fmt_GJ.json`, then:

```powershell
py -X utf8 scripts/fm27_comparativo_xlsx.py <Country> work/players_fmt_GJ.json
```

Upload `work/<country>_block.xlsx` to Drive, open it, and copy its tab into the
Comparativo. Then paste its B:L values and its G:J formats below the last row,
and delete the copied tab.

To redo a country that is already in the sheet, blank the FM27 cells of that
country's rows in a copy of `players_now.json` and run
`fm27_comparativo_rows.py` on the copy. Its rows are claimed again, and
`app.tsv` holds only the legends that still have no row.

Rules for the sheet: never set a basic filter with sort specs while writing; never paste into
a tab whose filter hides rows; the FM27 column (L) holds the status and seven
conditional-format rules colour only the DB column (F; Staff tab: E).

### 9. FM27 Part 2 for one country

```powershell
py -X utf8 scripts/fm27_part2.py clubs <Country>
py -X utf8 scripts/fm27_part2.py plan <Country>
notepad work/part2/<Country>/plan.txt
py -X utf8 scripts/fm27_part2.py xml <Country>
py -X utf8 scripts/fm27_part2.py youth <Country>
py -X utf8 scripts/part2_compact_youth.py <Country>   # one pasteData per block, for sending
py -X utf8 scripts/fm27_part2.py pfs <Country>
py -X utf8 scripts/fm27_part2.py written <Country>
py -X utf8 scripts/fm27_part2.py parked [<Country>]      # the parked players, dry
py -X utf8 scripts/fm27_part2.py missed [<Country>]      # players contracted at a club but never judged, dry
py -X utf8 scripts/fm27_part2.py missed-xml [<Country>]  # writes those plans to the files, once each
py -X utf8 scripts/fm27_part2.py missed-rows             # merges them into work/part2/Missed/missed_plan.json, for youth and pfs
```

Part 2 needs Part 1 first (`work/<country>_membership.json`) and the squad
sheet exports. Export the squad sheets again just before `youth`, so the rows go
in at the right place, and read every tab back after writing it.

Several countries at once, as the last 19 were done: plan each one, take out the
players already written, write each XML, then write the sheets once from a
merged plan:

```powershell
py -X utf8 scripts/part2_drop_written.py <Country A> <Country B>
py -X utf8 scripts/fm27_part2.py xml <Country A>
py -X utf8 scripts/fm27_part2.py xml <Country B>
py -X utf8 scripts/part2_merge_plans.py "<Name>" <Country A> <Country B>
py -X utf8 scripts/fm27_part2.py youth "<Name>"
py -X utf8 scripts/part2_compact_youth.py "<Name>"
py -X utf8 scripts/fm27_part2.py pfs "<Name>"
```

If a Part 1 rerun has taken a country's Part 2 XML out of its file (Portugal and Spain,
2026-12-10), put it back from the written plan, never by re-planning:

```powershell
py -X utf8 scripts/fm27_part2_reapply.py <Country> <plan.json> [<plan.json> ...] --dry-run
```

Finish with `written` for each country and for the merged name. The XML and the
delete-later entries always come from each country's own plan.

### 10. Legends Creator: create, fix, retire

Create or fix every player on a sheet, importing saved zerozero/bdfutbol pages
first:

```powershell
py -X utf8 creator/create_legends.py "creator/inputs/<sheet>.csv" --import-downloads
```

Rebuild one player only, for FM27:

```powershell
py -X utf8 creator/create_legends.py "creator/inputs/<sheet>.csv" --only "Player Name" --target-season 2026
```

Retire a player: a row with `RET` in Team and his database id in Exists.

The players-for-script rows, into the FM27 country files (`scripts/fm27_pfs_creator.py`,
rules in its docstring). Download the sheet as `.xlsx` first and split it into one CSV per
tab; then build one creator CSV per country (negative PA only, Livorno and Salamanca left out,
rows the Created column marks Yes skipped), run the creator, and merge:

```powershell
py -X utf8 scripts/pfs_to_csv.py work/pfs2/players_for_script.xlsx work/pfs2
py -X utf8 scripts/fm27_pfs_creator.py csv
py -X utf8 scripts/fm27_pfs_creator.py run
py -X utf8 scripts/fm27_pfs_creator.py merge --all --dry-run
py -X utf8 scripts/fm27_pfs_creator.py merge --all
```

`run` takes country names to run only those (long: run it in the background with
`FMPT_QUIET=1`). Pull before `run` (it can mint ids) and push `creator/ids.json` after.
`merge` copies each file to `backup/` first ("before pfs creator <date>"), never replaces a
career the file already has, and refuses to merge the same output twice. A row two countries
wrote is left out until `work/pfs_run/owners.json` names its country.

The sheet's Created column ("Yes (<file>)" / "No", column O; I on Livorno and Salamanca):

```powershell
py -X utf8 scripts/fm27_pfs_creator.py created
```

writes `work/pfs_run/created.json` (one value per row, per tab) from the files; it is then
written to the sheet with the Sheets API.

### 11. Placements for a sheet

See [Placements](#placements): run the eight steps in order after refreshing
`placements/xlsx/`.

### 12. Comparativo club fields

```powershell
py -3.14 -X utf8 comparativo/club_fields.py comparativo/club_fields.json
```

### 13. Still to do (as of 2026-12-17)

1. Done 2026-12-17: the repairs from the probe of the 29 countries, on all 33 files
   (`fm27_repair.py`). `HANDOFF.md` has the few records left for a hand fix.
2. The Comparativo rows of the 29 countries, from the repaired files (section 8).
3. Check Spain, Italy and England in the FM27 editor.
4. Done 2026-12-17: the delete-later run (`py -X utf8 scripts/fm27_delete_later.py`,
   `--dry-run` to look first; safe to run again).
5. Done 2026-12-21: the creator on the negative-PA players-for-script rows, merged into
   the country files (section 10). Left: the 210 rows the Created column marks No.
6. The Staff tab of the Comparativo for Spain, Italy and England.

## Repository layout

```
creator/            Legends Creator
  inputs/           example and working input sheets
  sources/          web data sources
  bookmarklets/     browser helpers for zerozero, bdfutbol and NFT
  ids.json          id ledger (tracked)
scripts/            edition converter, FM27 scripts and database readers
  checks/           build validation
  batch/            batch conversion
archive/            main XML files of each edition, one encrypted zip (tracked)
legends/            FM27 statuses, players index, per-country decisions (tracked)
tests/              the test suite (rules, data, slow layers)
placements/         squad placement research
comparativo/        club fields for the Comparativo sheet
COLLABORATING.md    setup and working rules for a second person
CLAUDE.local.example.md  template for each person's own Claude notes
CLAUDE.md           changeset format notes, converter and FM27 rules
HANDOFF.md          where the project stands and what comes next
HANDOFF-*.md        older working notes
```

## Further documentation

- `COLLABORATING.md`: joining the project, on a new machine or as a second person.
- `HANDOFF.md`: the current state, the next steps and the open questions.
- `CLAUDE.md`: the changeset format, the FM data model and every rule the
  converter and the FM27 scripts apply. Read it before changing a script.
- `creator/PLAN.md`: the Legends Creator's rules.
- `placements/RULES.md`: the placement rules.
- `HANDOFF-resume.md`: the FM26 decision log, including known pitfalls.
- `HANDOFF-extractor.md`: `extract_squad.py`.
- `HANDOFF-save-check.md`: the planned check of an FM27 save (not built yet).
- `HANDOFF-players-to-check.md`: the backlog of records flagged for review.
