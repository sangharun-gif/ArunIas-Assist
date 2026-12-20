#!/bin/bash
set -euo pipefail

CLI="/Volumes/SangHarun05/drawthings/draw-things-cli"
MODELS_DIR="/Volumes/SangHarun05/drawthings/models"

export DRAWTHINGS_MODELS_DIR="$MODELS_DIR"

if [ ! -x "$CLI" ]; then
  echo "draw-things-cli not found at $CLI" >&2
  exit 1
fi

exec "$CLI" "$@"
