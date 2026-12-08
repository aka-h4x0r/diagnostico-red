#!/usr/bin/env bash
dir="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$dir/reportes" && cd "$dir/reportes" && python3 "$dir/diagnostico_red.py" "$@"
