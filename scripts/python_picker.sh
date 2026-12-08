#!/usr/bin/env bash
# Pick a Python >= 3.10. macOS /usr/bin/python3 is often 3.9, which cannot install this project.
# Source this file, or run it to print the chosen interpreter.

python_is_usable() {
  local bin="$1"
  [[ -n "$bin" ]] || return 1
  if [[ "$bin" == */* ]]; then
    [[ -x "$bin" ]] || return 1
  else
    command -v "$bin" >/dev/null 2>&1 || return 1
  fi
  if "$bin" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    return 0
  fi
  return 1
}

_python_pick_print() {
  local bin="$1"
  if [[ "$bin" == */* ]]; then
    printf '%s\n' "$bin"
  else
    command -v "$bin"
  fi
}

select_python() {
  local candidates=()
  local candidate spec path
  if [[ -n "${MIJIA_PYTHON:-}" ]]; then
    candidates+=("$MIJIA_PYTHON")
  fi
  candidates+=(python3.12 python3.11 python3.13 python3.10)
  candidates+=(
    /opt/homebrew/bin/python3.12
    /opt/homebrew/bin/python3.11
    /opt/homebrew/bin/python3.13
    /opt/homebrew/bin/python3.10
    /usr/local/bin/python3.12
    /usr/local/bin/python3.11
    /usr/local/bin/python3.13
    /usr/local/bin/python3.10
  )
  for candidate in "${candidates[@]}"; do
    if python_is_usable "$candidate"; then
      _python_pick_print "$candidate"
      return 0
    fi
  done
  if [[ -z "${MIJIA_SKIP_UV:-}" ]] && command -v uv >/dev/null 2>&1; then
    for spec in 3.12 3.11 3.13 3.10; do
      path="$(uv python find "$spec" 2>/dev/null || true)"
      if [[ -n "$path" ]] && python_is_usable "$path"; then
        printf '%s\n' "$path"
        return 0
      fi
    done
  fi
  for candidate in python3; do
    if python_is_usable "$candidate"; then
      _python_pick_print "$candidate"
      return 0
    fi
  done
  return 1
}

python_requirement_message() {
  printf '%s\n' \
    "No usable Python >= 3.10 was found." \
    "macOS system python3 is often 3.9 and cannot install MijiaDesktop." \
    "" \
    "Install a newer interpreter, then run ./scripts/agent-bootstrap.sh again:" \
    "  brew install python@3.12" \
    "or:" \
    "  curl -LsSf https://astral.sh/uv/install.sh | sh" \
    "  uv python install 3.12" \
    "" \
    "Or point MIJIA_PYTHON at one interpreter:" \
    "  MIJIA_PYTHON=/opt/homebrew/bin/python3.12 ./scripts/agent-bootstrap.sh"
}

# A .venv is stale when it exists but its interpreter is missing or older than 3.10.
venv_is_stale() {
  local root="$1"
  local py="$root/.venv/bin/python"
  [[ -e "$root/.venv" ]] || return 1
  if [[ -x "$py" ]] && python_is_usable "$py"; then
    return 1
  fi
  return 0
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
  if ! selected="$(select_python)"; then
    python_requirement_message >&2
    exit 1
  fi
  printf '%s\n' "$selected"
fi
