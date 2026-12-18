#!/bin/sh
# Runs guard.py with whichever Python this machine has (py on Windows, python3 on macOS).
here="$(dirname "$0")"
if command -v py >/dev/null 2>&1; then exec py -X utf8 "$here/guard.py"; fi
exec python3 -X utf8 "$here/guard.py"
