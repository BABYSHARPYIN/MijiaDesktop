#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
npm run build --prefix "$ROOT/apps/web"
echo "Web build: $ROOT/apps/web/dist"
