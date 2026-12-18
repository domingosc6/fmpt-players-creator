"""Commit messages are plain prose in the author's voice: no emojis (CLAUDE.md §2).

Run by the commit-msg hook (scripts/commit-msg):
    py -X utf8 scripts/commit_msg_check.py .git/COMMIT_EDITMSG
"""
import re
import sys

EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️]")


def emojis(text):
    lines = [l for l in text.splitlines() if not l.startswith("#")]
    return EMOJI.findall("\n".join(lines))


if __name__ == "__main__":
    found = emojis(open(sys.argv[1], encoding="utf-8", errors="ignore").read())
    if found:
        sys.exit("commit-msg: no emojis in commit messages (found %s)" % " ".join(sorted(set(found))))
