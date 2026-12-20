#!/bin/bash
set -euo pipefail

DRAW_THINGS_DIR="${DRAW_THINGS_DIR:-/Volumes/SangHarun05/drawthings}"
CLI="$DRAW_THINGS_DIR/draw-things-cli"
MODELS_DIR="${DRAW_THINGS_MODELS_DIR:-$DRAW_THINGS_DIR/models}"

export DRAWTHINGS_MODELS_DIR="$MODELS_DIR"

if [ ! -x "$CLI" ]; then
  echo "draw-things-cli not found at $CLI" >&2
  exit 1
fi

exec "$CLI" "$@"