#!/bin/zsh
set -eu
ROOT="${0:A:h}"
cd "$ROOT"
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
exec "$ROOT/.buro/env/bin/python" -IB "$ROOT/Bureau/doctor.py"
