"""One progress line per operation: which player, and what is being done with
him ("checking Rui Costa for Benfica", "rebuilding the history of Eusebio") -
never the field-by-field detail.

Lines go to stderr with the elapsed time, so a script's report on stdout stays
clean and a redirected run can still be followed. FMPT_QUIET=1 switches them off.
"""
import os
import sys
import time

_T0 = time.time()
QUIET = os.environ.get("FMPT_QUIET") == "1"


def say(msg, *args):
    if QUIET:
        return
    if args:
        msg = msg % args
    t = int(time.time() - _T0)
    print("[%d:%02d] %s" % (t // 60, t % 60, msg), file=sys.stderr, flush=True)


def each(items, what, name=str):
    """Yield items, saying `what` (e.g. "checking %s for Benfica") for each,
    with its position in the list."""
    items = list(items)
    n = len(items)
    for k, x in enumerate(items, 1):
        say("(%d/%d) " % (k, n) + what, name(x))
        yield x
