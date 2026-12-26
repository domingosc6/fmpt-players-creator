# Handoff - FM27 conversion of FMPT Legends (2026-12-23)

Read this first, then `CLAUDE.md` (§2 for how the user wants the work done, §5g
to §5j for the FM27 rules) and `README.md` (every command). If you are not
Domingos, read `COLLABORATING.md` before this file. The older handoff
notes (`HANDOFF-resume.md` and the others) cover the FM26 conversion and are
history.

## What the project is doing now

The 33 country files of FMPT Legends were converted from FM26 to FM27 (a
uniform +1 year, `convert_edition.py --offset 1 --from-season 2025`) into
`../FM 27 converted files/`, next to this repository. Each country then goes through two parts:

- **Part 1** (`scripts/fm27_fix.py`, `scripts/fm27_purple.py`, then
  `scripts/fm27_finish.py`): fix the
  file against the FM27 database, decide which legends stay, give each one a
  status, and write the statuses to the Comparativo sheet.
- **Part 2** (`scripts/fm27_part2.py`): clean the FM27 squads of the country's
  legendary clubs (more than 10 legends): place, send to the youth club, or
  retire every current player with 5 or fewer changes.

## Where each country stands

| Country | Part 1 file | Comparativo | Part 2 |
|---|---|---|---|
| Portugal | done, validated in the editor | written (Players and Staff) | done, all 46 clubs |
| Spain | done | written; statuses refreshed and 89 rows added 2026-12-10 | done (2026-12-08) |
| Italy | done | written 2026-12-10 (803 rows, 2768-3570) | done 2026-12-12 (XML, 368 players-for-script rows, 348 youth rows in 28 squad sheets) |
| England | done | written 2026-12-10 (48 rows reclaimed, 1037 added, 3571-4607) | done 2026-12-12 (XML, 658 players-for-script rows, 617 youth rows in 29 squad sheets) |
| France | Part 1 run 2026-12-11 | - | done 2026-12-12 (XML, 249 players-for-script rows, 244 youth rows in 26 squad sheets) |
| Germany | Part 1 run 2026-12-11 | - | done 2026-12-13 (XML, 416 players-for-script rows, 405 youth rows in 29 squad sheets) |
| Netherlands | Part 1 run 2026-12-11 | - | done 2026-12-14 (XML, 149 players-for-script rows, 145 youth rows in 21 squad sheets) |
| Other Nations | Part 1 run 2026-12-11 | - | done 2026-12-14 (XML, 229 players-for-script rows in 54 tabs, 227 youth rows in 25 squad sheets) |
| Denmark | Part 1 run 2026-12-11 | - | done 2026-12-14 (XML, 54 players-for-script rows in 21 tabs, 55 youth rows in 20 squad sheets) |
| Argentina | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 113 retirements; sheets written with the other 18) |
| Brazil | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 102 retirements; sheets written with the other 18) |
| Belgium | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 53 retirements; sheets written with the other 18) |
| Russia | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 66 retirements; sheets written with the other 18) |
| Turkey | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 42 retirements; sheets written with the other 18) |
| Scotland | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 47 retirements; sheets written with the other 18) |
| Austria | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 54 retirements; sheets written with the other 18) |
| Croatia | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 85 retirements; sheets written with the other 18) |
| Czech | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 45 retirements; sheets written with the other 18) |
| Greece | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 69 retirements; sheets written with the other 18) |
| Hungary | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 49 retirements; sheets written with the other 18) |
| Norway | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 56 retirements; sheets written with the other 18) |
| Poland | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 40 retirements; sheets written with the other 18) |
| Romania | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 5 retirements; sheets written with the other 18) |
| Serbia | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 25 retirements; sheets written with the other 18) |
| Slovakia | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 3 retirements; sheets written with the other 18) |
| Sweden | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 52 retirements; sheets written with the other 18) |
| Switzerland | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 5 retirements; sheets written with the other 18) |
| Ukraine | Part 1 run 2026-12-11 | - | done 2026-12-15 (XML, 98 retirements; sheets written with the other 18) |
| Bulgaria, China, Japan, Mexico, USA | Part 1 run 2026-12-11 | - | nothing to do (empty plans) |

The user checked the probes of 2026-12-15 and 2026-12-17, and the repairs they asked for are in all 33
country files (next section). The Comparativo Players rows of all 33 countries are written (2026-12-19);
the "-" in the table above is from before that.

## Done 2026-12-25: the full players-for-script sheet

The creator reads a workbook that holds the whole profile (`creator/full_sheet.py`, README
"The full sheet"). The user checked Fernando Gomes and Américo in the FM27 editor: right. That
file had no career, as their Season and Website are still empty in the sheet. The career comes
from the same code as before.

- The workbook is `work/full_profiles/Players for script - full (draft).xlsx`, on the owner's
  machine only; `build_draft.py` next to it rebuilds it and would overwrite rows typed into it.
- Its RCA column is an estimate of the editor's Recommended Current Ability (`rca_weights.py`),
  fitted on the legends and on test players read off the editor. On legends left out of the fit
  95% of those with several positions are within 5 points, 75% within 2.
- `work/full_profiles/Players for script - full.xlsx` (made by `fill_pfs.py`) is the one to edit: the 223
  players-for-script rows with Created = No and a club (the 40 RET rows left out), each with his
  FM27 profile. 149 have FM27 attributes, 7 an older FM's (yellow cells), 67 none. The user edits
  them before the creator runs.
- Its XML File column says which country file each player goes into (145 from the Part 2 plans; the
  Livorno tab Italy, Salamanca Spain, Argentina Argentina; Nabil Touaizi and Hwang In-Beom are for
  the user). The creator then writes one XML per country in `by country/`. Merging those into the
  country files is not built: `fm27_pfs_creator.py merge` knows the simple sheet only.
- Never save that workbook with openpyxl: it drops the list dropdowns. Use Excel (COM).
- Windows Defender blocks the 11 cached carrierecalciatori.it pages (Trojan:HTML/Miner.A!AMTB), so
  11 Livorno creations fail. The user leaves them for now (2026-12-25). Do not work around it.
- Open: António Bentes has CA 138 in the Portugal file and 142 in the user's editor.

## Done 2026-12-23: the XML archive

- The main XML files of FM26 and FM27 (33 countries each) are in this repository, in one zip encrypted
  with AES-256: `archive/fmpt-legends-xml.zip`, 55.2 MB, commit `5370917`. User's choice: this public
  repository, one zip for all editions, with a password. `archive/README.md` says how to open and update
  it; `archive/contents.csv` lists every file with its checksum.
- `scripts/xml_archive.py` builds it, about a minute. 7-Zip asks for the password twice (pack, then check).
  Only Domingos has the password: never ask for it, store it or put it in a command.
- The "no FM data in git" rule now has this one exception. `tests/test_repo_hygiene.py` refuses any other
  zip and any file in this one that is not encrypted.
- The FM27 files in it are the ones of 22 December, before the user's editor check. If the check changes any,
  build it again and push when the user asks. Each version adds about 55 MB to the repository for good, so
  only at milestones.
- Not in it: FM17, FM18, FM19 and FM24. This computer has only their `.fmf` files. Their XMLs go in
  `FM <nn> XML Files/` at the root, then the same command. GitHub refuses a file over 100 MB, so two or three
  more editions may need a second zip.
- The full check of 22 December, answered to the user: every agreed fix is in all 33 files. Vincent Manuba
  stays twice in Germany (user: "Leave him").
- The FM27 editor data folder has an `.fmf` of all 33 countries saved on 23 December, so the user has started
  on the editor. No result reported yet.

## Repairs run on all 33 files (2026-12-17)

`scripts/fm27_repair.py`, rules in CLAUDE.md §5j ("Rules settled 2026-12-15"). The files as they were
are in `work/repair/<c>_prerepair.xml`, one report per country in `work/repair/<c>_repair.md`. Running
it again for a country starts from that copy; it refuses if the country file was changed since.

- Checked against the copies: only kept legends changed, no club is written after the contract end, and
  no contract ends before June 2027.
- 68 legends removed (39 in Other Nations), mostly for having no attributes in the file or in any FM.
- 57 legends a season ahead moved back (37 with the birth date, 12 the career alone, 8 with a birth date
  set to fit the career), 13 careers with no years rebuilt, Diouf's and Beckenbauer's rewritten.
- 11 legends at a women's team in FM27 get their club before the change to player (Sagna).

By hand, or waiting for data from the user (do not look players up without asking first):
- Dacroce (Greece, Kalamata): no career years found, birth date 1988 in the file.
- Club spells with no dates in the author's own files: Andre Cruz, Carlos Magalhaes, Jose Tavares, Jaime
  Magalhaes (Portugal), Karl Odermatt (Switzerland).

The 20 legends kept in two files are settled (user, 2026-12-17): the second copy is out of the file and
recorded as "remove" in the decisions (`fm27_delete_later.py --decisions`). Onazi stays in Denmark (as
many changes in both, fuller career there). Mascarell stays in England: his Comparativo row (Spain's, at
Laguna, CA 62) must become England's (Real Madrid, CA 85).
A kept legend is now changed by his own file alone: 1,786 small changes on 1,116 legends (94 were retired
by another file) are out of 26 files (user, 2026-12-17; `fm27_delete_later.py --kept-elsewhere`). Six have
6 to 10 changes in another file and were left for the user: Landry Dimata, Stipe Perica, Jadon Sancho,
Javairo Dilrosun, Unai Emery, Neymar. About 2,900 records no file keeps are still changed in several.

Comparativo names (2026-12-17): the rows we add now carry the name the game shows (`fm27_fix.shown_name`),
and 533 rows already written were corrected. Three legends had two rows (Heighway, Grobbelaar, Rivaldo):
one row each now, and the second Grobbelaar (England) and Rivaldo (Spain) records are out of the files.

Germany's 538 rows are in the Comparativo (rows 4612-5149, 2026-12-17). Before that: five legends with a
record in two places kept one (Lizarazu in France; Schweinsteiger, Baya, Kehl, Breitner in Germany), Schmidtgal
kept the recreated one, and 13 gaps were filled (`"fill"` decisions, `scripts/fm27_fill.py`). Germany's staff are
not in the Staff tab yet. Per country from here: `work/twins_all.py` + `work/twins_list.py` list the legends that
appear twice in all 33 files, and the recreated records with half a name (both gitignored, one-off so far).
Open: Rafinha in Spain (Rafael Alcantara, row 2686), put at Schalke by mistake - the user says where he goes.

France is in the Comparativo too (2026-12-17): 479 new rows (5150-5628) and 4 statuses on existing rows. Eight
repeated legends settled (Tigana, Leboeuf, Diarra, Sylva, Osman in France; Tainio kept in England, Moravcik in France,
Ovono in Belgium), 15 gaps filled. Positions and nationalities for gaps come from the squad sheets
(`work/all_sheet_players.json`). France's staff are not in the Staff tab yet.

Other Nations is in the Comparativo (2026-12-18): 1,059 new rows (5629-6687), read back with 0 differences.
Seven repeated legends settled (Bedi Mbenza, Hamza Idriss, Manucharyan's created twin and the older Hatunic out of
Other Nations; Matsunaga kept in Japan, Movsisyan in Denmark; Ghodhbane kept here, Turkey's record out). 30 gaps
filled from the squad sheets (22 nationalities, 4 positions, 4 half names, and the nameless Khimki record is Artak
Aleksanyan). Montenegro/Burkina Faso real records got their country in the sheet only. Still blank: Gerster's
position, Ounajem's country, Team for 9 orange free agents, League for clubs extinct in FM27.
Two append-script faults fixed with tests (`fm27_fix.short_club_name`, `fm27_fix.vote_nations`): club names cut
to a search prefix ("Anorth", "Prish"), and League "Portugal" for every club FM27 gives no nation (its nation row
ffffffff). 51 rows written earlier for Spain/Italy/England/Germany/France had that "Portugal"; their League cells
are now blank.
Team and League fixed on our added rows the same evening (all seven countries written so far): 1,797 rows, only H and
I, read back with 0 differences. Team = the Teams tab's own name for the club id (`fm27_fix.teams_tab_clubs`, from
`comparativo/fm_ids.json`), else a short name that keeps one word of its own (`short_club_name` with `CLUB_WORDS`: no
more "City", "Inter", "Rovers"). League = the Teams tab's country, else the index nation, else the competitions
on career rows at the club (`competition_nations`, cached in `work/fm27_club_competitions.json`). Left as found: the
Union Brescia row (the Teams tab calls it "Brescia", a different club from our old Brescia 1113), 92 rows whose name
no rebuilt row carries, 39 names that appear twice, and 26 rows with no League (clubs with no nation and no
competition rows: Ajax Cape Town (ABC), FC Dnipro, Tecos, Royal Engineers..., and 10 free agents). Daugava Riga got
"Soviet Union" from its competitions (Anashkin, row 6613). Plan script: `work/teamfix_plan.py`.
The Netherlands is in the Comparativo (2026-12-19): 260 new rows (6688-6947), read back with 0 differences; no
existing row was a Netherlands legend. Romario stays in the Netherlands (Brazil's record out, `remove` in its decisions);
Hofland and Brandts got D C, Jongbloed Netherlands, Vonk South Africa (`fill`), all from the squad sheet; Behich reads
Melbourne Heart / Australia and Sainsbury's League China (sheet only). The grid is now 7,500 rows and the eight colour
rules cover rows 2-7500. Staff (Co Adriaanse, Jacques Ruts) not in the Staff tab yet. 25 countries left.
The last 25 countries are in the Comparativo (2026-12-19), written as one block: 2,183 new rows (6948-9130) and two
existing rows claimed (Witsel 566, Bayindir 3745), read back with 0 differences. The Players tab now has every country.
Settled with the user first: second copies out (`remove`) - Adriano and Luis
Fabiano out of Brazil (Italy's and Spain's kept), Bernardello out of USA (Spain), Roald Jensen out of Norway (Scotland);
same legend twice in one file: Starostin, Barengrub (real kept), Einar Gundersen, Krankl, Hao Haidong, Turkyilmaz,
Kapsis, Pluskal, Djurovski (FM24 kept). Different people, all kept: Brazil's Pedrinho, the two Manuel Fernandes, the two
Henning Jensens, the two Patsy Gallachers, Berezutskiy, Vujovic, the two Roberts. 46 positions/nationalities filled from
the squad sheets (`fill`), 9 blank Leagues set to the club's country. Still blank: Shesternyov's position, Volgin's and
Pedrinho's country, CA/PA of 8 legends with none in the file (Riquelme, Bonner, Dikan', Sergen, Sukru, Pavlovic, Gogh,
Ogris' PA), 3 China free agents. Grid 9,500 rows, colour rules to 9500. Builder: `work/batch25/build_all.py`.
Not done: the Staff tab for every country but Portugal.
Repeated records, checked 2026-12-19: no legend is kept in two files. The six kept legends with 6-10 changes in
another file (Perica, Neymar, Sancho, Dimata, Emery, Dilrosun) lost them (`fm27_delete_later.py --kept-elsewhere --also`),
55 changes on 10 legends in Belgium, England, France and Other Nations. Miroslav Curcic is one man: Portugal's dead real
record (gone from FM26/27) is out, Serbia's created one kept. Then the records whose history one file writes but that have no status (current players, not legends): their 1-4 small changes in other files went too (`--kept-elsewhere --history`, 43 changes on 34 players, mostly Other Nations; Felipe Lopes' club and Stefan Radu's PA among them). No record now has its history written in two files, or changes in a file that does not own it.
The Players tab is edited by others too (owner and other writers): on 2026-12-18 it had been sorted by CA and 22
rows deleted or emptied (9 rows keep only the name). Not ours, left as found; always re-read the tab and match by
content, never by yesterday's row numbers. `work/players_now_20261217.json` is the copy from before that.

Done 2026-12-19: the rows of legends the repairs removed now read "dropped" (7 rows: Coleing 4487, Scoular 4584,
Lupatelli 4582, Alonso Alvarez 4579, Vila 4539, Herrera 4577, Sergio Fernandez Gonzalez 4580; the other removed legends
had no row), and Mascarell's row 4550 is England's (Real Madrid, CA 85), read back with 0 differences.
Next (planned 2026-12-19, to run on 2026-12-20 - the user said not to start it before): the creator on the
players-for-script rows. Sheet downloaded 2026-12-19 to `work/pfs2/` (xlsx + one CSV per tab, `pfs_to_csv.py`):
4,281 rows on 103 tabs. User's decisions:
- Run ONLY the rows with a negative PA (the players going to a youth team): 4,068 of the 4,232 Part 2 rows.
  Not run: 135 with a positive PA, 29 with a blank PA (Argentina: Vidalle, Ojeda, Pontiroli...).
- Run them all with today's creator, the 1,071 that passed on 2026-12-08/09 included: those runs predate
  the youth-tick rule (no youth tick on a season at 19+). The old `creator/out/fm27*` outputs are superseded.
- Leave out the Livorno and Salamanca tabs (49 rows, no CA/PA; not Part 2).
- The changes go INTO the FM27 country file whose Part 2 put the player on the sheet
  (`work/part2/<Country>/pfs.json` maps file -> tab rows), after a backup, so each country stays one file.
  Ids can be minted (49 create rows): pull before, push `creator/ids.json` after.
Also seen: Fullkrug is on the Alemanha tab twice (same row); 22 rows failed in December (missing source, a
crash on a None) - expect some again. About 1.5-2 hours in the background with FMPT_QUIET=1.
The Staff tab later.

**Done 2026-12-20/21: the creator on the players-for-script rows, merged into the files.**
`scripts/fm27_pfs_creator.py` (`csv`, `run`, `merge`, `created`; rules in its docstring, tests in
`tests/test_pfs_creator.py`).
- Run: 4,067 negative-PA players, 28 countries, no errors. Outputs and logs in `work/pfs_run/`
  (`<Country>.csv`, `run.log`, `owners.json` for rows two countries wrote, `<Country>.merged` stamps
  that refuse a second merge).
- Merged into the 28 files, each copied first to `backup/... - before pfs creator 2026-12-21.xml`.
  Checked against the backups: nothing lost but the planned replacements (Portugal 126, Spain 61:
  the parked players' old club and retirement changes), every creator change present. One new id
  minted: Vincent Manuba, ledger pushed. Wrong: FM27 still has him (2000171013, Bayern), so he is there twice,
  FM27's own record and the created one (3865476611421086878, Germany). Left as is (user, 2026-12-23).
- A player whose record already has a playing history in a file is never merged again: six Spain
  players (Diego Llorente, Mariano, David Costas, Sandro, Jese, Alex Munoz) kept their careers, and
  their 334 creator changes were left out.
- The sheet has a new "Created" column ("Yes (<file>)" / "No"): column O on the nation tabs, I on
  Livorno and Salamanca. Computed by `created` from the files (a recreated player is found under his
  new id through `creator/ids.json`), written to all 103 tabs and read back, 0 differences.
  After the merge: 4,071 Yes, 210 No. The No rows are for the user to check: 134 with a positive PA,
  76 with a blank PA (most of Livorno and Salamanca among them). `csv` skips a row marked Yes.
- Local copies of the tabs (`work/pfs2/*.csv`) carry the same column.
- Not checked yet: the merged players in the FM27 editor.

**Found and fixed 2026-12-21: Portugal's and Spain's Part 2 XML was gone.** The Part 1 reruns of
2026-12-10 restart from `old/` and took it out (Porto's youth-threshold players were still in the
squad): 0 of Portugal's 1,152 retirements and 8 of Spain's 904 were in the files. Every other
country's Part 2 was written after its last rerun and is intact. Put back by
`scripts/fm27_part2_reapply.py` from the written plans (Portugal `work/part2_plan_written_batch2.json`
+ `work/part2_plan_written_big3.json`, Spain `work/part2/Spain/plan.json`): retirements as Part 2
wrote them, and for the "drop small changes" players only the changes they had before the creator
merge, so the creator careers merged that day stay (backups "before part2 reapply 2026-12-21").
Checked against the backups: nothing removed outside the planned players, all 1,152 and 904
retirements present, every creator change on the placed players kept.

**Fixed 2026-12-21: legends and the youth rules.** User's rules: only a player under 21 on
1 July 2026 gets a negative PA (`fm27_fix.under_21`, used by fix and finish), and finish never
clears caps. `scripts/fm27_legend_youth_undo.py` ran on all 33 files: the rules' negative PA
removed from 195 legends of 21 or older (4 raised to CA), the caps group (Piap Pigl Puia Puig Pidd
Pigd) removed from 905 legends, and Maldini's FM20 pass (build 2961) dropped - it was made on
Rodney Strasser's record (born 30/3/1990, TPS Turku; user identified him), not Maldini's.
Checked against the backups ("before legend youth undo 2026-12-21"; China and Poland had nothing
to change): nothing else removed. Legends under 21 by their transported birth date keep the code.
Joel Obi (Italy) gets -75, by name (user, 2026-12-22; `legends/italy_decisions.json` "set"). The -4
came from his fixed PA of 70. His birth date of 2011 is meant: fix moved an FM17 youth profile +9.

**User, 2026-12-22:** the 210 players-for-script rows with Created = No come after the missed
players and need the user by hand first. The Comparativo Staff tab waits for a later date.

**Players Part 2 never judged: done 2026-12-22 (files, sheets, creator). Next: the user checks the files in the FM27 editor.** Part 2 listed squads from
the name index, which files a player out on loan under his loan club, and skipped him there as
"loaned in". `Edition.contract_club` reads the contract club (byte 31) and it decides now.
`fm27_part2.py missed` judged 1,486 players (1,314 never seen, 172 skipped as loaned in):
690 retired, 673 to place (661 with a negative PA), 88 already retired, 32 with more than 5 changes left.
- `fm27_part2.py missed-xml` wrote 26 files ("before part2 2026-12-22" backups; plans marked
  `missed_written_*`). 612 of the retired had a loan, cleared first (`PLcl` Ttea -1, the shape of the
  author's own retirements) - new, to be checked in the editor: Ballo, Romio, Meneguzzo.
  `fm27_delete_later.py` took 115 changes on 62 players out of 11 other files. Checked against
  the backups: nothing outside the plans. Players index rebuilt.
- Sheets: `fm27_part2.py missed-rows` merges the plans into `work/part2/Missed/missed_plan.json`;
  656 youth rows went into 36 squad sheets and 672 rows into 68 players-for-script tabs (four new:
  Jamaica, Trindade e Tobago, Ruanda, Tajiquistao). Every sheet exported again and compared with its
  export from before (`work/verify_missed.py`): the planned rows are there and no old row changed.
  `work/squad_sheets/` holds the exports from after the write. Never send these rows again.
- Done 2026-12-22: the creator on the 660 rows with a negative PA, merged into 27 files (backups "before pfs
  creator 2026-12-22"). No id minted. Every loaned-out player gets the loan cleared before his new club.
- Unknown Club (user, 2026-12-22): a youth whose club is FM's "Unknown Club" (16027118) is created with no
  team - Felix Torres (Brazil), Jocelin Ta Bi (England), Prosper Obah (Ukraine). Steve Noode stays at
  Unknown Cameroonian Academy, which is a team.
- Fixed the same day: the creator trusted the name index, which files a loaned player at the loan club, and
  wrote no club change for 37 players (22 of them from 21 December); 192 players of 21 December still
  had FM27's loan. `fix.at_club` now needs the contract to agree. All corrected in 25 files (backups
  "before loan fix 2026-12-22").
- Done 2026-12-22 (user: "Apply them"): 82 of the 88 players at the dummy club "Unknown Club (Portugal)". 82
  rows added at the bottom of their players-for-script tabs (`work/unknown88_proposals.csv`). 41 went to
  their youth club through the creator (Spain's file, Created = Yes (Spain)); 40 have Team RET: no club and
  one retirement (36 Spain, 4 Portugal), Created stays No since they have no career in a file, nothing left
  to do. Nabil Touaizi: FM27 has him at Alverca already, so only the old clear-outs went (Spain, England) and
  Portugal's edits on him stay; his row also reads No. Old clear-outs on these players in Portugal, England
  and Other Nations went too. Backups "before dummy club 2026-12-22", script `work/apply82.py`: never run again.
- Done 2026-12-22 (user: "Add them"): the 41 are in the squad sheets' youth tabs (Espanha 36, Inglaterra 2,
  Brasil, Austria and Avulsos - America do Sul 1 each), read back and compared with the exports taken before.
  Requests in `work/part2/Unknown88/youth_sent_20261222`: never send them again.
- Left at the dummy club: Duarte Valente, Mario Mendonca, Pedro Nunes, David Vilan, Gaizka Garcia (not in FM27).
- Done 2026-12-22: the legend Miguel Angel Corona (812822, Spain) stays at UD Almeria (user), his 2025/26 club: the
  dummy spell out, the Almeria spell open again, joined 1/8/2025 (`work/apply_corona.py`, never again). His
  Comparativo row (1896) says Almeria / Spain too; he is still purple (FM20 profile).
- No nationality in any database: Artur and Nathan Fernandes (tab Brasil). No birth date: those two
  and Robert Renan. 
- For the user: Garre, Tche Tche, Ugbo, Paolo Fernandes, Pukki, Goncalo Barata and Robertone (more than
  5 changes, not legends); Ajayi Oluwaseyi (Bayern) and 2000595017 (Hoffenheim), above the bar with
  no youth club. All left as they are.

The Staff tab was not redone for Spain, Italy or England.

## Last 19 countries, Part 2, written 2026-12-15

- Argentina, Brazil, Belgium, Russia, Turkey, Scotland, Austria, Croatia, Czech, Greece, Hungary,
  Norway, Poland, Romania, Serbia, Slovakia, Sweden, Switzerland, Ukraine. Bulgaria, China, Japan,
  Mexico and USA have empty plans. 1,009 retirements; each file checked against its backup
  (`backup/... - before part2 2026-12-15.xml`): only planned players changed.
- Sheets written once for all 19 from the merged plan `work/part2/Last 19/` (`part2_merge_plans.py`):
  926 players-for-script rows in 72 tabs (two new: Benim and Honduras) and 904 youth rows in 36 squad
  sheets. Read back: every tab equals its export from before plus the planned rows
  (`work/part2/verify_pfs_20261215.py`, `verify_youth_20261215.py`; exports in `work/exports_20261215/`
  and `work/exports_20261215_after/`). `written` run for each of the 19 and for "Last 19".
- Luiz Henrique (Zenit) was already in Brasil's youth tab at Fluminense: his second youth row was dropped.
- Never rerun `xml` for these 19, and do not rerun `plan`: the plans carry hand fixes
  (`work/part2/fix_blanks_20261215.py`).
- Column N of the players-for-script tabs made since 2026-12-12 was showing birth dates as raw numbers:
  now d/m/yyyy. Ten older cells hold the date as text, left as they were.
- Held out of players-for-script (no nationality or date of birth read): Daniel Thuram, Dieguinho,
  Lucas Emanuel (Brazil), Renato (Basel). Prosper Obah (Shakhtar, "Unknown Club") left as FM27 has him.
- Date of birth blank, nationality filled by hand: Leo Ortiz, Gabriel Pereira, Matheus Martins,
  Danilo Santos, Pedro, Luiz Henrique, David Ricardo, Alisson, Kim Ye-Geon.
- Fixes, with tests: an exact name before a loose one; a "not that club" entry beats the exact-name
  test; "Futures" is a reserve side.

## Denmark Part 2, written 2026-12-14

- 284 players at 3 clubs (old plan in `work/part2/Denmark/before_20261214/`). XML: removed 1
  record (116 players), added 460 changes (115 retirements), 10 delete-later entries; backup
  `backup/FMPT Legends - Denmark - target2026 - before part2 2026-12-14.xml`.
- Players-for-script: 54 rows in 21 tabs; one new tab, Costa Rica (from Quenia). Robert
  (Cruzeiro youth, FC Kobenhavn) held back: no nationality and no date of birth read. His
  row is in the Brasil youth tab with a blank nationality cell. Fill it by hand.
- Youth: fresh exports of 20 sheets (old copies in `work/squad_sheets_20261214_preDK/`), 55
  rows, 20 of them opening a new club block. Marked written:
  `work/part2/Denmark/written_20261214-1104.json`.
- Fix, with a test: a youth row takes the youth tab's own spelling of the club first. An
  exact name in a senior tab used to win ("Koln" in Divisoes - Atual opened a block beside
  the youth tab's 15 "FC Koln" rows; Bröndby, FC Nordsjælland and Hamburg likewise).
- SuperSport United added to `NO_NATION` (South Africa): Maseko had no country.

## Other Nations Part 2, written 2026-12-14

- Plan rerun six times while fixing the club spellings below (old plan in
  `work/part2/Other Nations/before_20261214/`). 649 players at 15 clubs. XML: removed 45
  records (225 players), added 792 changes (198 retirements), 14 delete-later entries; backup
  `backup/FMPT Legends - Other Nations - target2026 - before part2 2026-12-14.xml`.
- Players-for-script: 229 rows in 54 tabs; 11 new tabs made from Quenia (Armenia, Azerbaijao,
  Bolivia, Argelia, Liberia, Kosovo, Macedonia do Norte, Niger, Quirguistao, Republica
  Centro-Africana, Emirados Arabes Unidos). Two rows held back, not written: Kabaka (Al Ahly,
  no nationality read) and Cristo (Al Ahly, no nationality and no date of birth). Both are in
  the youth tab of Avulsos - Africa with a blank nationality cell. Fill them by hand.
- Youth: fresh exports of 25 sheets (old copies in `work/squad_sheets_20261214_preON/`), 227
  rows, 121 of them opening a new club block. Marked written:
  `work/part2/Other Nations/written_20261214-1052.json`.
- Fixes, each with a test:
  - a near club spelling must keep its first letter (Nimba FC had matched Simba and Enyimba);
  - the exact-name test ignores spaces ("CA Talleres" is Cordoba's name, not Talleres de
    Remedios);
  - a "-2" side (Sheriff Tiraspol-2, Ararat-Armenia-2) follows its parent, but only a parent
    whose own names contain the bare name ("Din-2" had resolved to CSM Resita);
  - `legends/club_aliases.json` takes `{"sheet", "not", "why"}` entries: a sheet club the
    word test wrongly takes for one of ours (`SHEET_CLUB_NOT`). Ararat Yerevan is not
    Ararat-Armenia, FC Yerevan is not BKMA, Avan Academy or Ararat-Armenia, Tallinna Sport is
    not FC Tallinn.
- User decisions: the sheet's "FK Trepca" is a typo for KF Trepca '89 (Akinyemi), and "F.C.
  Ashdod" is Ironi Ashdod (Zasano), both as aliases. Gabala IK = Qabala FK, alias.
- Nations added: `NO_NATION` for 14 clubs the index gives no nation (Lierse, Oostende,
  Banants, Saburtalo, Niort, Shakhter Petrikov, Kara-Balta, ...), North Macedonia, Niger,
  Central African Republic, Kyrgyzstan and the Emirates to their continents, and Portuguese
  names for Bolivia, Armenia, Azerbaijan, Kosovo, Algeria, Liberia and the rest (Bolivia was
  why Galindo matched Millonarios in the Colombia tab).

## Netherlands Part 2, written 2026-12-14

- Plan rerun after the fix below (old plan in `work/part2/Netherlands/before_20261214/`). 492
  players at 5 clubs. XML: removed 31 records (240 players), added 916 changes (229
  retirements), 19 delete-later entries; backup
  `backup/FMPT Legends - Netherlands - target2026 - before part2 2026-12-14.xml`.
- Players-for-script: 149 rows in 23 tabs, all existing.
- Youth: fresh exports of 21 sheets (old copies in `work/squad_sheets_20261214_preNL/`), 145
  rows. Marked written: `work/part2/Netherlands/written_20261214-1002.json`.
- Fix: Dutch and Belgian reserve sides are named with a PREFIX, "Jong Ajax", which the
  B-side SUFFIX test never saw, so Mokio and Abdalla had a youth club "Jong Ajax" with no
  youth tab. `parent_club` now strips `Jong ` too, and `hg_youth` returns the parent club. Since
  Jong seasons now count as the parent's, the youth season moved later for many Ajax and PSV
  players (Youri Baas 2019 to 2021, Dest 2017 to 2018, Hlynsson 2019 to 2022), which is the
  rule as written: the last season at the club aged 18 or under. One test added.
- The other differences from the old plan came from the Germany fixes: Spina to Atletico (was
  Athletic), Salazar to Espanyol (was Barcelona), Bos to Melbourne City in Avulsos - Asia e
  Oceania (was Shelbourne), Weidmann to PSG (was Paris FC), nation names now Portuguese.

## Germany Part 2, written 2026-12-13

- Plan rerun three times after the fixes below (old plan in `work/part2/Germany/before_20261213/`).
  XML: removed 61 records (346 players), added 1284 changes (321 retirements), 73 delete-later
  entries; backup `backup/FMPT Legends - Germany - target2026 - before part2 2026-12-13.xml`.
  Two of the 348 planned players had already been written by the parked run.
- Players-for-script: 416 rows in 39 tabs; new tabs Finlandia, Lituania and Serra Leoa (copies
  of Quenia).
- Youth: fresh exports of 29 sheets (old copies in `work/squad_sheets_20261213_preDE/`), 405
  rows. Marked written: `work/part2/Germany/written_20261213-0035.json`.
- Fixes on the way: an Avulsos row under ANOTHER country's tab never counts as the youth club
  (`placement()`: Rondic's FK Olimpik Sarajevo had matched C.D. Olimpia, Honduras); a club with
  no nation is a stub only when the index gives it one name or none (`names_another_club`:
  Moffi's FK Kauno Zalgiris had read as FBK Kaunas). With them several earlier placements came
  out right: Stuttgarter Kickers (not VfB), St. Pauli (not Hamburg), Tokyo Verdy (not FC Tokyo),
  IMT Novi Beograd (not OFK). `NO_NATION` for six more youth clubs, `PT_COUNTRY` for Lithuania,
  Finland, Sierra Leone. Two tests added.
- To know: Michael Olise goes to the Inglaterra players-for-script tab at Crystal Palace,
  185/190 (the England sheet lists him there). Emil Hojlund's youth row reads "Football Club
  Kobenhavn", the spelling France had already written into Dinamarca.

## France Part 2, written 2026-12-12

- Plan rerun on the fresh props cache. XML: removed 47 records (622 players), added 2424
  changes (606 retirements), 44 delete-later entries. Timestamped backup
  `backup/FMPT Legends - France - target2026 - before part2 2026-12-12 2347.xml`.
- Players-for-script: 249 rows in 38 tabs; new tabs Africa do Sul, Jordania, Tunisia and
  Moldavia (copies of Quenia, moved to the end).
- Youth: fresh exports of 26 sheets (old copies in `work/squad_sheets_20261212_preFR/`),
  244 rows. New `scripts/part2_compact_youth.py <Country>` turns each all-text updateCells
  into one pasteData request (bottom-up, so long files can go in order in chunks); sheets
  with an order formula keep their updateCells and the PASTE_FORMULA copy. Marked written:
  `work/part2/France/written_20261212-2357.json`.
- Fixes on the way: `NO_NATION` for six youth clubs the index gives no country (Right To
  Dream, Bethlehem Steel, Evian Thonon Gaillard, KMSK Deinze, Altinordu, Dinamo-Auto
  Tiraspol); `PT_COUNTRY`/`PT_NATION` for Jordan, Moldova, Gabon, Mayotte, Malta,
  Indonesia; English youth tab names for DR Congo, Indonesia, Gabon, Moldova.
- By hand, to check: Michel Mboula's youth club was matched to FC Tiraspol for his real
  club FC Dinamo-Auto Tiraspol (the near-name club match ignores the nation - not fixed)
  - corrected in the plan before writing. Age-gen players (no birth block decoded) have a
  blank date of birth in players-for-script: Igor Paixao and Alexsandro Ribeiro (Brasil
  rows 80, 83), Dro (Espanha row 631); their nations were filled by hand. Ben Old's youth
  club (Wellington Phoenix) is listed under Nova Zelandia in Avulsos - Asia e Oceania;
  Musa Al-Tamari's reads "Al-Shabab (IRQ)", country Jordania.

## England Part 2, written 2026-12-12

- Plan rerun on a FRESH props cache: `work/part2/props.json` is incremental and never
  refreshes a DBID, so after the Part 1 reruns it showed England edits for Merino,
  McLaughlin, Alderete and Donnarumma that are no longer there. Old cache kept as
  `work/part2/props_stale_20261212.json`. Italy's plan was built on the stale cache and
  was not rechecked.
- XML: removed 279 records (1138 players), added 4160 changes (1040 retirements), 141
  delete-later entries. NO fresh backup: the write found the parked-players backup of the
  same day (`backup/... - before part2 2026-12-12.xml`, 02:54) and reused it, so the only
  backup predates the parked changes too. `cmd_xml` now adds the time to a second backup.
- Taken out of the plan: Jocelin Ta Bi (FM27 youth club "Unknown Club"; user: leave him as
  FM27 has him), Frimpong and Manor Solomon (already written by the parked run).
- Players-for-script: 658 rows in 47 tabs, ten new tabs copied from Irlanda (Paraguai,
  Equador, Irlanda do Norte, Pais de Gales, Nova Zelandia, China, Burkina Faso, Zimbabue,
  Cazaquistao, Quenia), DOB formatted d/m/yyyy.
- Youth: fresh exports of the 29 sheets (old copies in `work/squad_sheets_20261212_preEN/`),
  617 rows, new tab China - Camadas Jovens (in `SID`/`NEW_TABS`). Marked written:
  `work/part2/England/written_20261212-2337.json`.
- Fixes on the way: `names_another_club` resolves a name anywhere when the club's own
  country does not know it (Araujo's Rentistas had gone into the Colo-Colo block; test
  added); `NO_NATION`/`CONTINENT` for Irish, NZ, Korean, Zimbabwean and Ukrainian youth
  clubs (Olimpik Donetsk is not C.D. Olimpia); `PT_NATION` codes that reached the youth
  tabs raw (WAL, NIR, ZIM, NZL, ...); English youth tabs (England) get English nation
  names (`en_nat`).
- By hand, to check: Collins Sichenje's youth club was spelled "AC Leopards" (Congo, from
  another tab) for AFC Leopards SC (Kenya) - corrected in the plan and the sheet; the name
  matcher still allows it. Seven FM27 records whose birth block no reader decodes (Amad,
  Savio, Fer Lopez, Murillo, Jair Cunha, Alysson, Igor): nation filled in the sheets from
  what is known about them (CIV, BRA, ESP, BRA x3), DATE OF BIRTH LEFT BLANK in their
  players-for-script rows (Italia 217, Espanha 619 and 625, Brasil 64, 65, 68).

## Italy Part 2, written 2026-12-12

- XML written into the Italy file (backup `backup/... - before part2 clubs 2026-12-12.xml`).
- Players-for-script: 368 rows in 38 tabs, new tab Irlanda (copied from Montenegro, DOB
  column formatted d/m/yyyy). Three players the parked run had already written (Unai Gómez,
  Vakoun Issouf Bayo, Nikola Krstović) were taken out of the plan first.
- Youth tabs: the 28 squad sheets were exported fresh to `work/squad_sheets/` first (old
  copies in `work/squad_sheets_20261209/`), `youth` rerun on them, 348 rows in 28 sheets,
  read back on Itália - Primavera (formula column E filled) and Portugal. Marked written:
  `work/part2/Italy/written_20261212-2038.json`.
- Map fixes on the way (`fm27_part2.py`): `NO_NATION` (SPAL, Ponte San Pietro Isola,
  Ilkeston, Llaneros de Guanare, Fussballclub Wels, Paracuellos), `EN_NAT` (ten more
  nations), `PT_COUNTRY` Republic of Ireland = Irlanda. A plan built before a map fix keeps
  the old value: rerun `plan`.
- How to send: each `updateCells` of a youth request file becomes a `pasteData` (tab
  separated, PASTE_VALUES) - a fraction of the size; a big file goes in chunks in its own
  order (bottom-up), the formula copy last. Exports: one Chrome navigate per spreadsheet to
  `.../export?format=xlsx` (a batch of navigations stops after the first download; fetch
  is blocked by CORS).

## Queue finished (2026-12-13)

The creator ran for Douglas Costa and five Other Nations players (Bushi, Rinaldi,
Lindpere, Vielma, Muzhikov); Roberto Rojas has no date of birth in the file, so
the purple step cannot pick him - a hand fix. Index rebuilt, every test passes.

**Parked dry run** (`work/part2/<Country>/parked_plan.txt`, 353 players, nothing
written yet): 115 already retired by our file, 117 internationals to their youth
club (107 of them also lose the retirement our file gave them), 39 no longer
players in FM27, 29 more to their youth club, 9 placed where a sheet lists them,
20 to retire, 23 skipped for more than 5 changes. 155 players-for-script rows,
195 XML changes, 37 deletions in other files. Reviewed by the user 2026-12-13: Part 2 as is, the already-retired stay retired, club 2000005223 is "Unknown Club (Portugal)" (not FC Infesta, which nobody is parked at). XML WRITTEN 2026-12-13 in all 15 files (backups in `backup/`, "before part2 2026-12-12"; 37 delete-later entries added). SHEETS WRITTEN 2026-12-12 from the merged plan `work/part2/Parked/parked_plan.json` (marked written: `Parked/parked_written_20261212-1751.json`): youth rows in 22 squad sheets (137 rows) and 127 players-for-script rows in 31 tabs (new tabs Guiné, Israel, Montenegro, Estónia, copied from Letónia). 19 players the Spain/France/Uruguay Part 2 runs had already written were left out of players-for-script, and their youth rows, inserted a second time, were deleted again (Spain 15, France 1, Avulsos - América do Sul 1; for Aitor Paredes, Sannadi and Mestanza the row inside the club block was kept). `written_plans()` now also reads `parked_written_*`. The nine HELD players (no readable date of birth) were written 2026-12-12 too, after a fourth date reader `fm27_fix.dob_pos_ff` (date after ff ff ff ff 00 + the full-name string, nation at +18) dated them - all eight Wikipedia dates exact; their parked check was rerun so seasons follow the age rule (Hestad 2013, Mammana 2014, Jones 2012, Gajic 2014, Milunovic 2007, Bahoui 2009; Diagne had no season at 15-18, so his first club, Brandizzo 2011 - a new block in Italia - Primavera). Marked written as `Parked/parked_written_20261212-1759.json`. Seen on the way, not ours: the Avulsos - América do Sul youth tab has the Nacional Montevideo block (Faotto to Fonseca) twice.

## Done 2026-12-12

- **Probe for the 29 other countries**: `creator/out/fm27_probe/probe_other_countries.xml`
  (25 players, one per kind of fix) and `.md` (what to check per player, and the
  doubts). Not yet checked by the user.
- **Players the converter's staff test caught**: any N change (NEUI, Npaf/Npdf/Npsf)
  made a record staff. `fm27_fix.players_typed_as_staff` makes a record with 20+
  player attributes and no staff ability, reputation or attribute a player:
  Alexis Sánchez (England), Daniel Bravo (France), Džeko and Vidal (Germany),
  Ingesson and Simplício (Italy), Douglas Costa (Ukraine). All purple now. The same
  test in the converter also left created careers unrebuilt (Toulalan, Burgnich,
  Van de Korput and others, "created career never rebuilt") - not changed there,
  because it also drives the staff shift by edition.
- **Other Nations, Avulsos country tab = his own sheet**: a listing at another
  club in his own country's Avulsos tab moves him there (yellow) instead of the
  senior-team drop. 14 moved (Debattista to Valletta, Schembri to Floriana,
  Hatunić and Meskovic to Borac, Kink and Lindpere to Flora Tallinn, ...).
- **Jorge (France)**: date of birth set to 28/3/1996 by a "dob" decision.
- **Parked players**: `fm27_part2.py parked` finds the current players our files
  parked at a dummy club when their club became a legend club - Sporting Clube de
  Arcozelo (8877820, 193 players in 12 files) and 2000005223, "Unknown Club
  (Portugal)" in the name index (160: Spain 152, Portugal 8) -
  and runs each through the Part 2 check, judged at his FM27 club.
- Reruns: England, France, Germany, Italy, Ukraine, Other Nations (fix, purple
  without the creator, finish); creator for Sánchez, Vidal and Džeko.

## Done 2026-12-11

- Test suite (`tests/`, README "Tests"), pre-commit hook and GitHub workflow; it
  found the A. Madrid / R. Madrid initials bug.
- The 29 other countries rerun after the club, spelling and own-sheet fixes.
- Built a season or two ahead: Jorge and Daniel Bravo -1, Ingesson and Simplício
  -2 ("shift" decisions, `fm27_finish.shift_record`).

## Done 2026-12-10/11

- `scripts/fm27_finish.py`, the last step of Part 1 (after the user checked ten
  Spain players): spells drive row dates, loans flagged, B team then first team,
  days at club/nation and the based-nation date, second names by naming custom,
  youth international data cleared and PA made negative, achievements past the
  hypothetical shift removed, and the changes FM27 rejects dropped (weight, grid
  edits before any row, type change after attributes). Run on all four countries.
- Matching across clubs now checks nationality and position (Aldair, Nene); the
  file with FM26 edits, then the most changes, owns a shared person (Van
  Hooijdonk to Portugal); FM26-edited records are never old twins (Rui Areias).
- Nationality never from the name index (it is the club's country); the sheets'
  FIFA codes and Portuguese names are read. User verdicts in the decisions files.
- Portugal, Spain, Italy, England rerun; Comparativo statuses refreshed.

## Done 2026-12-09/10

- Senior-team rule: a legend the squad sheets list at another club, in a senior
  tab (Atual or Histórica) with a matching nationality, is dropped (Toloi).
  One-word names, free-agent tabs and rows with no club do not count (Paulinho
  stays held).
- "Edited in FM24" no longer counts the converter's own build stamps, so about
  115 old records are no longer held as protected (Cheryshev is now dropped).
- Purple run: players whose career or date of birth was set in FM26 keep
  fm27_fix's version (14 in Portugal, Sérgio China excepted); the creator's
  missing date of birth no longer wipes the file's own (41 players, Josué).
- The user approved the 24-player probe (`creator/out/fm27_probe/purple_sample_all.xml`).
- Code committed (93b9a1a); the pipeline scripts that lived in `work/` moved to
  `scripts/`; README rewritten as a runbook; CLAUDE.md §2 and §5j added.


**Youth-tab blocks, a bug found 2026-12-12 while reading Italy's plan.** The club test took
a sheet name that is ANOTHER club's own name, or only a near spelling of this one
(OFK Beograd for Partizan, Barcelona for Espanyol, Ferroviaria-SP for Ferroviario CE,
Bursaspor for Buca). `fm27_part2.names_another_club` now refuses those in the planner and
the youth writer (tests in `tests/test_part2.py`). The five rows already written in a wrong block were moved by hand 2026-12-12 and
read back: Zajc to Interblock and Gueye to Partizani Tirana (Avulsos Europa), Pablo to
Ferroviario (CE) (Brasil), Taylan Antalyali to Bucaspor (Turquia), Amos Wanjala to Athletic
Club Torrellano (Espanha - CJ). Portugal's
Part 2 used the older work/ scripts and was not rechecked. (The other countries' plans
were rerun after the fix and are all written: do not rerun them.)

## Next steps, in order

1. **The user checks the files in the FM27 editor**, Spain first. Spain: Corona (Almeria, joined 1/8/2025),
   Peio Canales (Athletic Bilbao), Arnau Puigmal (Manchester United), Aaron Romero (retired 30/6/2024, no
   club). Portugal: Daniel Azevedo (retired). Italy: Ballo, Romio, Meneguzzo (no longer on loan). Brazil:
   Felix Torres (no team). The 33 XML files must not be saved over from the editor.
2. Ask about each doubt the check raises before changing anything. Fixes go through `fm27_repair.py` or a
   step of their own, never a rerun of Part 1 or of Part 2 `plan` / `xml`.
3. **The user's manual pass on the players-for-script rows with Created = No**: 222 with a positive PA (the 210,
   and 12 newer). Do not run the creator on them before that.
4. The user redoes the purple legends by hand, and decides on the players listed "For the user" above.
5. The archive: build it again if step 1 changes files; add the older editions when their XMLs are here.
6. Later (user): the Staff tab of the Comparativo for every country but Portugal.

## Open questions and doubts to raise with the user

- **Parked players**: settled 2026-12-13 (Part 2 as is, retired stay retired);
  Part 2 skips players with more than 5 changes (six in Belgium have 8); Younousse
  Sankharé (France) is a legend parked at Arcozelo.
- Jusuf Hatunić has two records in Other Nations, both now at Borac Banja Luka.
- Armando Sá (Other Nations) is still dropped: his listing is the Portugal sheet's
  "Folha4" tab, which looks like a scratch tab.
- The rest of the probe's doubt list: 9 same-name rows on his own club's sheet,
  44 held at another club, the remaining senior-team drops, Daniel Chima Chukwu
  (Norway) at the Arcozelo id.

- Settled 2026-12-10: Valdés back at Barcelona (row 28 purple), Samu Aghehowa
  and Gaizka Larrazabal belong to the Portugal file (row 1147 green again, Spain
  rows 2352 and 2669 dropped), Iván Helguera Bujía kept (row 2445) and the created
  Borja record removed (row 2446).
- Joaquim Rifé (Spain): paired with row 930 and given PA -8 by the user's
  decision (green). The row itself still reads CA 114 against his 144.
- **One-word names held by the sheets at another club** (Casemiro, Neymar,
  Joelinton, Jorginho, Juanfran, Rodri, Mané, Sergio, Toño, Danilo, Neto,
  Maurício): held orange; some are clearly real moves the user can confirm.
- Second nationalities in FM27 are not decodable, so the nationality test uses
  the file, the FM27/FM26 main nationality and the name index only.

## Things that bit before (do not repeat)

- Part 2 is written in every file, so rerunning Part 1 is no longer safe:
  `fm27_fix.py` restarts from the unfixed copy and loses Part 2, and
  `fm27_purple.py` / `fm27_finish.py` no longer recognise their own output and
  would apply twice ("shift" decisions included). New fixes go through
  `fm27_repair.py`, which works on the finished files.
- Never set a basic filter with sortSpecs on the Comparativo while writing, and
  never paste into the Staff tab (its filter hides rows).
- Never write to `FM 27 converted files/old`.
- Never run the creator, `fm27_purple.py`, `fm27_fix.py`, Part 2 or the
  Comparativo builders at the same time.
- After any `fm27_fix.py` rerun, run `fm27_purple.py <Country> --no-creator`,
  or the purple rebuilds are lost.
- A grid write's old values must chain: rewriting a value means rewriting every
  later `olvl` that quotes it (CLAUDE.md §5f).
- The repository is public: no spreadsheet ids or personal data in git.
