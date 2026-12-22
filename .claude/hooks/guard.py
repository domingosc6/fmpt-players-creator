"""Claude Code hooks for the hard rules in CLAUDE.md (wired in .claude/settings.json).

One script for every event; Claude Code sends the event as JSON on stdin.
    SessionStart        who is at the keyboard (git identity), CLAUDE.local.md, a running writer
    PreToolUse          refuse or ask before a command, a file edit, a sheet write, a page
    PostToolUse         the rules tests after a change to a script or a test
    Stop                creator/ids.json changed and not pushed

Answers: exit 0 with JSON on stdout. Nothing printed = carry on. Any error inside
this script lets the action through (it must never lock Claude out by accident).
Test by hand:  echo '{"hook_event_name":"PreToolUse","tool_name":"Bash",
               "tool_input":{"command":"git commit --no-verify"}}' | py -X utf8 .claude/hooks/guard.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

WRITERS = re.compile(r"\b(fm27_fix|fm27_purple|fm27_finish)\.py\b")
MINTS = re.compile(r"\b(create_legends|fm27_fix|fm27_purple)\.py\b")
WRITE_VERBS = re.compile(r"(^|[\s;&|(])(cp|mv|rm|tee|touch|truncate|sed\s+-i|Copy-Item|Move-Item|Remove-Item|"
                         r"Set-Content|Add-Content|Out-File|New-Item|del|copy|move)\b|>{1,2}")


def git(*args, timeout=10):
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def pre(decision, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def old_dir():
    import paths
    return os.path.normcase(os.path.join(os.path.abspath(paths.fm27_dir()), "old"))


def private_config():
    """work/claude_guards.json (gitignored): {"no_paste_sheet_ids": [...]} - the
    Comparativo Staff tab, whose filter hides rows."""
    try:
        with open(os.path.join(ROOT, "work", "claude_guards.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------- PreToolUse

# Commands that only read the files they name. Anything not listed counts as a run,
# so an unusual way of starting a writer still asks.
READERS = re.compile(r"(?:(?:do|then|else)\s+|[({!]\s*)*(?:"
                     r"(?:grep|egrep|fgrep|rg|cat|head|tail|less|more|wc|ls|dir|stat|file|diff|cmp|sed|echo|"
                     r"Get-Content|gc|Select-String|sls|Get-ChildItem|gci|Get-Item|Test-Path|Write-Output)(?=\s)|"
                     r"git(?:\s+-C\s+(?:\"[^\"]*\"|\S+))?\s+(?:--no-pager\s+)?"
                     r"(?:diff|log|show|status|add|blame|grep|ls-files)\b|"
                     r"(?:py|python3?)(?:\s+-X\s+\S+|\s+-3\S*)*\s+-m\s+(?:py_compile|pytest)\b)", re.I)
QUOTED = re.compile(r"""\\.|"(?:\\.|[^"\\])*"|'[^']*'""", re.S)
# the text of a file handed on to something that may execute it
HANDED_ON = re.compile(r"\bxargs\b|\|\s*(?:py|python3?|sh|bash|iex|Invoke-Expression)(?:\.exe)?"
                       r"(?:\s+-X\s+\S+)*(?:\s+-)?\s*(?:$|[;&|\n])", re.I)


def runs(script, cmd):
    """True when cmd may run the script, False when it only reads or lists it."""
    if not script.search(cmd):
        return False
    if HANDED_ON.search(cmd):
        return True
    # separators inside quotes (grep "a|b") do not end a command
    masked = QUOTED.sub(lambda m: re.sub(r"[;&|\n]", " ", m.group(0)), cmd)
    for part in re.split(r"[;&|\n]+", masked):
        if script.search(part) and (not READERS.match(part.strip()) or re.search(r"[$<>@]\(|`", part)):
            return True
    return False


HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2\b", re.S)


def shell(cmd):
    # a heredoc body is data (a commit message, a doc edit), not a command
    cmd = HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0], cmd)
    flat = " ".join(cmd.split())
    if re.search(r"\bgit\b.*--no-verify|\bgit\b.*\bcommit\b.*\s-n\b", flat):
        pre("deny", "Never skip the pre-commit tests (--no-verify). Fix the failing test or the rule it guards.")
    oldp = old_dir()
    low = os.path.normcase(flat.replace("/", os.sep).replace("\\\\", "\\"))
    if (oldp in low or re.search(r"fm 27 converted files[\\/]+old\b", flat, re.I)) and WRITE_VERBS.search(flat):
        pre("deny", "FM 27 converted files/old holds the unfixed copies: never written, moved or deleted.")
    if re.search(r"\bfm27_part2\.py\s+(plan|xml)\b", flat) and "--rerun" in flat:
        pre("ask", "Part 2 is written for every country and the plans carry hand fixes. "
                   "A rerun of plan/xml is Domingos' call - confirm he decided it.")
    if re.search(r"--shift-staff(?!-by-edition)\b", flat):
        pre("ask", "CLAUDE.md: always ask before shifting managers/staff (--shift-staff).")
    if runs(WRITERS, cmd) and "--dry-run" not in flat and "--help" not in flat:
        pre("ask", "Rerunning fm27_fix / fm27_purple / fm27_finish on a country can lose Part 2 and hand "
                   "fixes or apply work twice (README Runbook §7). Confirm this run was asked for.")
    if runs(MINTS, cmd) and "--dry-run" not in flat and "--no-creator" not in flat:
        if git("fetch", "--quiet", timeout=20) is not None:
            behind = git("rev-list", "--count", "HEAD..@{u}")
            if behind and behind != "0":
                pre("ask", "This run can mint ids, and this branch is %s commit(s) behind origin: "
                           "git pull first so creator/ids.json is current." % behind)
    if re.search(r"\bgit\b(\s+-C\s+\S+)?\s+config\b.*\buser\.(name|email)\s+\S", flat):
        pre("ask", "Changing the git identity: commit only as the person at the keyboard, never set "
                   "Domingos' identity on someone else's machine.")
    if re.search(r"\bgit\b(\s+-C\s+\S+)?\s+(commit|push)\b", flat):
        pre("ask", "Commit or push only when the user asked for it.")
    if re.search(r"(^|[\s;&|(])gh\s", flat) and "GITHUB_TOKEN" not in flat:
        email = git("config", "user.email") or ""
        if "domingosc6" in email:
            pre("deny", "On Domingos' machines gh runs as `env -u GITHUB_TOKEN gh ...`, or it acts "
                        "as the work account and cannot see the repo.")


def file_edit(path):
    if not path:
        return
    p = os.path.normcase(os.path.abspath(path))
    if p.startswith(old_dir() + os.sep):
        pre("deny", "FM 27 converted files/old holds the unfixed copies: never written.")


def sheets(tool_input):
    blob = json.dumps(tool_input)
    if "sortSpecs" in blob:
        pre("deny", "Never send a basic filter with sortSpecs: it sorts at once and misaligns every "
                    "status column outside the filter (2026-11-14). Players filter is A:L, no sort.")
    nopaste = {int(x) for x in private_config().get("no_paste_sheet_ids", [])}
    if nopaste and "copyPaste" in blob:
        for m in re.finditer(r'"destination"\s*:\s*\{[^{}]*"sheetId"\s*:\s*(\d+)', blob):
            if int(m.group(1)) in nopaste:
                pre("deny", "Never copyPaste into the Comparativo Staff tab: its filter hides rows and the "
                            "paste skips them. Write by exact address with update_values.")


def page(url):
    if re.search(r"(^|[/.])wikidata\.org", url or "", re.I):
        pre("deny", "Never check players on Wikidata. Ask the user before looking up a player's real data.")


def on_pre(ev):
    tool, ti = ev.get("tool_name", ""), ev.get("tool_input") or {}
    if tool in ("Bash", "PowerShell"):
        shell(ti.get("command", ""))
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        file_edit(ti.get("file_path") or ti.get("notebook_path"))
    elif re.search(r"__(update_spreadsheet|batch_update)$", tool):
        sheets(ti)
    elif tool.endswith("__navigate") or tool == "WebFetch":
        page(ti.get("url", ""))


# ---------------------------------------------------------------- other events

def on_session_start(_ev):
    name, email = git("config", "user.name") or "", git("config", "user.email") or ""
    lines = ["git identity at the keyboard: %s <%s>" % (name or "(none)", email or "(none)")]
    if not name or not email:
        lines.append("No git identity: ASK who is at the keyboard; never set it to Domingos by default.")
    elif "domingosc6" not in email:
        lines.append("This is not Domingos: read COLLABORATING.md, 'For Claude', before anything else.")
    if not os.path.exists(os.path.join(ROOT, "CLAUDE.local.md")):
        lines.append("CLAUDE.local.md is missing on this machine (template: CLAUDE.local.example.md).")
    try:
        import writer_lock
        h = writer_lock.holder()
        if h:
            lines.append("A writer is running now: %s (pid %s) - no other writer, no slow tests."
                         % (h.get("name"), h.get("pid")))
    except Exception:
        pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                             "additionalContext": "\n".join(lines)}}))


def on_post(ev):
    ti = ev.get("tool_input") or {}
    path = ti.get("file_path") or ""
    rel = os.path.relpath(os.path.abspath(path), ROOT).replace(os.sep, "/") if path else ""
    if not (rel.endswith(".py") and rel.split("/")[0] in ("scripts", "creator", "tests")):
        return
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-m", "not data and not slow", "-q",
                        "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, FMPT_QUIET="1"), timeout=170)
    if r.returncode != 0:
        tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-25:])
        print(json.dumps({"decision": "block",
                          "reason": "Rules tests fail after editing %s. A failing test is a finding to "
                                    "report, not something to relax:\n%s" % (rel, tail)}))


def on_stop(_ev):
    dirty = git("status", "--porcelain", "--", "creator/ids.json")
    unpushed = git("log", "--oneline", "@{u}..HEAD", "--", "creator/ids.json")
    if dirty or unpushed:
        print(json.dumps({"systemMessage": "creator/ids.json has %s: commit and push it right after "
                                           "minting ids, so the other computer never mints the same id."
                                           % ("uncommitted changes" if dirty else "commits not pushed")}))


def main():
    try:
        ev = json.load(sys.stdin)
    except ValueError:
        return
    {"PreToolUse": on_pre, "PostToolUse": on_post, "SessionStart": on_session_start,
     "Stop": on_stop}.get(ev.get("hook_event_name"), lambda e: None)(ev)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:                       # never block on a bug in the guard itself
        print(json.dumps({"systemMessage": "guard hook error (action allowed): %s" % e}))
