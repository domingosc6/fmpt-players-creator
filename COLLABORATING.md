# Collaborating on FMPT Legends

For anyone joining the project next to Domingos, and for their Claude Code. The
first half is for you; the second, [For Claude](#for-claude), tells your Claude
how to work with you. `CLAUDE.md` loads by itself in every session and sends
Claude here when the person at the keyboard is not Domingos.

## The project in one minute

FMPT Legends is a Football Manager database that brings football legends into
the current game, each one at his prime. The legends live in 33 country files:
XML changesets that the FM Editor imports. The scripts here move those files
from one FM edition to the next, fix them against the new database, and keep
the project's Google sheets in step. The files are now on FM27, and
[`HANDOFF.md`](HANDOFF.md) says exactly where the work stands.

Words you will meet everywhere:

| Word | Meaning |
|---|---|
| Comparativo | the Google sheet with one row per legend and his FM27 status |
| squad sheets | one Google spreadsheet per country: which legend plays at which club |
| players-for-script | the Google sheet with the players the Legends Creator still has to build |
| Part 1 | fixing a country file against the FM27 database |
| Part 2 | cleaning the real FM27 squads at the clubs that have many legends |
| real / created record | a legend built on a person FM already has / built from nothing |
| purple, orange, green... | a legend's status; the list is in `README.md`, "FM27 Part 1" |
| probe | a small XML with a few named players, to check by eye in the editor |

## Setup

### 1. Access to ask Domingos for

- **GitHub:** the repository is public, so anyone can read and clone it. To
  push, you need to be added as a collaborator.
- **Google:** the Comparativo, the squad sheets and the players-for-script sheet
  are private. Ask for them to be shared with your Google account.
- **The data folders** below, which are too big or too private for git.

### 2. Software

Python 3.14, Git, Claude Code, and the FM26 and FM27 editors from Steam. The
README's [Installation](README.md#installation) section has the steps. Then:

```powershell
py -m pip install pytest openpyxl
```

### 3. Clone

Any folder will do. The scripts look for the two data folders next to the repository
(`FM27_FILES_DIR` and `FM26_FILES_DIR` point them elsewhere):

```powershell
git clone https://github.com/domingosc6/fmpt-players-creator.git
```

### 4. Set your own git identity

In the repository folder, with your own name and GitHub email. Claude uses it to
know who it is working with:

```powershell
git config user.name "Your Name"
```

```powershell
git config user.email "you@example.com"
```

The repository is public, and so is the email on every commit. GitHub's private
address (Settings, Emails, ends in `@users.noreply.github.com`) avoids showing
your real one.

### 5. Install the git hooks

The tests before every commit, and a check that a commit message has no emojis:

```powershell
Copy-Item scripts/pre-commit .git/hooks/pre-commit
```

```powershell
Copy-Item scripts/commit-msg .git/hooks/commit-msg
```

Claude Code also runs the project's own hooks (`.claude/settings.json`): they stop
or ask before the risky actions listed in `CLAUDE.md`, "Hard rules and what enforces
them". When one stops Claude, that is the rule working.

### 6. Copy the data

You do not need all of it. Pick by what you will do:

| You want to | Copy from Domingos | Size |
|---|---|---|
| read or change code, run the rules tests | nothing | |
| check players in the FM editor | the probe or country file in question | small |
| look things up in the files, run the `data` tests | `../FM 27 converted files/` | 3.8 GB |
| run the FM27 scripts (agree it with Domingos first) | also `../fm_26_xml_files/`, `work/`, `creator/cache/` and `scripts/fm_names_cache.json` | 5.8 GB more |
| run the Legends Creator | `creator/cache/` (it fills itself, but slowly) and `../FM 27 converted files/` | 4.9 GB |

`work\squad_sheet_ids.json` holds the private spreadsheet ids. It must never be
committed.

### 7. Tell your Claude who you are

Copy the template and fill it in. Git ignores the copy, and Claude reads it in
every session:

```powershell
Copy-Item CLAUDE.local.example.md CLAUDE.local.md
```

### 8. Check that it works

```powershell
py -X utf8 -m pytest -m "not data and not slow"
```

Every test should pass in a few seconds (one is marked as an expected failure).
Then open Claude Code in the folder and ask: *"I'm new to this project. Where
are we, and what can I help with?"*

## Working as two people

Git merges code. It cannot merge the country files, the Google sheets or the id
ledger, so those need an agreement between the two of you.

1. **One person holds a country at a time.** The country files are not in git.
   If both of you change Spain, one version is lost. Agree on who has it, and
   hand the finished file back (with its `work\` files for that country).
2. **One person writes to a Google sheet at a time.** The scripts write by row
   number. A row that the other person inserts meanwhile puts every status on
   the wrong player.
3. **One person creates players at a time.** `creator/ids.json` gives every
   legend his id. `git pull` before any run that creates players, then commit
   and push the ledger right after it. Two ledgers that differ give one legend
   two ids, and FM shows him twice.
4. **Code and docs go through a branch and a pull request.** The ledger is the
   exception: it goes straight to `main`, so it is never out of date.
5. **Nothing private in git.** No spreadsheet ids or links, emails, or FM data.
   The repository is public.

## Good places to start

These need no risky writes:

- **Look up real careers and birth years.** `HANDOFF.md`, "Repairs from the
  probe", names 14 legends whose career has no years, and about 44 more who may be
  a season ahead. Find each one's seasons, clubs, games and goals, or his real
  birth year, with the source. The repairs wait for this. Agree with Domingos
  first who takes which names.
- **Check the repair trial in the FM27 editor.** Ask Domingos whether
  `probe_repairs_2026-12-15.xml` (11 players) is still to be checked. `HANDOFF.md`
  says what to look at for each player.
- **Check Spain, Italy and England in the FM27 editor**, a few players of each
  status.
- **Settle purple and orange legends by hand.** `legends/fm27_status.csv` lists
  them with the reason.

---

## For Claude

This section is for a Claude Code session whose user is **not** Domingos.

### Start of the first session

1. `git config user.name` and `git config user.email`. If either is empty or is
   Domingos' on a machine that is not Domingos', help the user set their own
   (Setup, step 4) before any commit.
2. Read `CLAUDE.local.md` if it exists. If not, offer to make it from
   `CLAUDE.local.example.md`, asking the user for what it needs.
3. Check what this machine has, without changing anything: `../FM 27 converted files`,
   `../fm_26_xml_files`, `work/` and `creator/cache/` exist; the rules tests pass.
4. Say in a few lines what they can do with what they have, and what to ask
   Domingos for. A missing folder is normal on a new machine. Never work around
   it by rebuilding data that Domingos already has.

In later sessions: `git pull`, read `HANDOFF.md`, and say what changed since
last time (`git log`).

### What is different from working with Domingos

- **Domingos' decisions stand.** The rules in `CLAUDE.md` §5 to §5j and the entries
  in `legends/*_decisions.json` were settled case by case. If the user disagrees
  with one, or finds a case that no rule covers, write it down as a question for
  Domingos. Do not change the rule, its test or its decision entry until Domingos
  has agreed.
- **Record who decided.** Decision entries end with who and when. Entries that
  read "user" are Domingos'. Write the collaborator's name in new ones.
- **Assume less.** The user may not know the changeset format, the sheets or the
  scripts. Explain a term the first time it comes up, say what a command will
  change before running it, and prefer `--dry-run` first where a script has it.
- **Use the user's language.** Domingos works in English. Follow the user's own
  choice in conversation, and keep code, docs and commits in English.
- **What lives only in Domingos' Claude memory is not available to you.** The
  rules that matter are in this repository. If something is missing (a
  spreadsheet link, an unwritten rule), ask the user to get it from Domingos. Do
  not guess.

### Before any write

Stop and get a clear yes from the user, saying exactly what will change:

| Write | Check first |
|---|---|
| a country file (`fm27_fix.py`, `fm27_purple.py`, `fm27_finish.py`, `fm27_repair.py`, `fm27_part2.py xml`) | the user holds that country now, and a copy of the file exists |
| a Google sheet | nobody else is writing to it; read it fresh, then read back every cell written |
| `creator/ids.json` (the creator, `fm27_fix.py` recreations, `fm27_purple.py`) | `git pull` just done, nobody else is creating players; commit and push right after |
| `legends/*_decisions.json` | the decision is Domingos', or Domingos agreed to it |

Never:

- rerun `fm27_part2.py plan` or `xml` on a country. Part 2 is written everywhere,
  and the plans carry fixes made by hand.
- rerun `fm27_fix.py`, `fm27_purple.py` or `fm27_finish.py` on a country to
  "refresh" it. The first restarts from the unfixed copy and loses the Part 2
  changes; the other two would apply their work a second time (`README.md`,
  Runbook §7). If a rerun is really needed, it is Domingos' call.
- write into `FM 27 converted files/old`, or run two writers at once.
- resolve a merge conflict in `creator/ids.json` by hand. Keep the version on
  `main`, tell both people, and rebuild whatever was made with the other one.
- resolve a conflict in `legends/fm27_status.csv` or `legends/players_index.csv`
  by hand. They are generated: keep `main`'s and regenerate from the files.
- commit as Domingos, commit or push without being asked, or put spreadsheet ids,
  emails or FM data in git.

### Helping with the usual requests

| The user asks | Do |
|---|---|
| "where are we?" | summarise `HANDOFF.md`: the status table, then "Next steps" |
| "why is this player purple / dropped / held?" | his row in `legends/fm27_status.csv` (the reason), then the rule in `CLAUDE.md` §5h to §5j, then the country's decisions file |
| "which file changes this player?" | `legends/players_index.csv` |
| "I checked these players in the editor" | note per player what is right and wrong; ask about every doubtful case; write it up for Domingos before changing a file |
| "create / fix these players" | `README.md`, Legends Creator and Runbook §10 |
| "convert / fix a country" | stop: every country is done, and a rerun loses work (see "Never"). Find out what is wrong and write it up for Domingos. New fixes go through `fm27_repair.py`, which works on the finished files |
| "change this script" | read the script's docstring and its rules in `CLAUDE.md`; add or change the test in the same commit; run the rules tests; open a pull request |

### End of a session that changed something

Update `HANDOFF.md` when the state of the project changed (what was done, by whom,
what is open), and list for the user anything Domingos has to decide or any file
that has to be handed back.
