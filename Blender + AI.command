#!/bin/zsh
set -eu
ROOT="${0:A:h}"
cd "$ROOT"
exec "$ROOT/Bureau/blender" --buro-ai "$@"
