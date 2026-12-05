#!/bin/sh
# Run thorx9 from this folder without installing it.
HERE="$(cd "$(dirname "$0")" && pwd)"
PYTHONPATH="$HERE${PYTHONPATH:+:$PYTHONPATH}" exec /usr/bin/env python3 -m thorx9 "$@"
