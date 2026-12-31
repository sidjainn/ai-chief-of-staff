#!/usr/bin/env bash
# Default to a local read plan. --connector takes host replies. Only --gws runs the CLI.
set -euo pipefail
umask 077
scripts="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$scripts/fetch_coach_sources.py" "$@"
