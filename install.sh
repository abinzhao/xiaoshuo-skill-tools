#!/usr/bin/env bash
set -euo pipefail

REPOSITORY="${NOVEL_SKILLS_REPOSITORY:-abinzhao/xiaoshuo-skill-tools}"
REF="${NOVEL_SKILLS_REF:-main}"
SCRIPT_PATH="${BASH_SOURCE[0]:-}"
SCRIPT_DIR=""
if [[ -n "${SCRIPT_PATH}" && -f "${SCRIPT_PATH}" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "${SCRIPT_PATH}")" && pwd)"
fi
TEMP_DIR=""
SOURCE_ROOT=""

cleanup() {
  if [[ -n "${TEMP_DIR}" && -d "${TEMP_DIR}" ]]; then
    rm -rf "${TEMP_DIR}"
  fi
}
trap cleanup EXIT

find_python() {
  if command -v python3 >/dev/null 2>&1; then
    printf '%s\n' "python3"
  elif command -v python >/dev/null 2>&1; then
    printf '%s\n' "python"
  else
    printf '%s\n' "Python 3 is required but was not found." >&2
    exit 1
  fi
}

prepare_source() {
  if [[ -n "${SCRIPT_DIR}" &&
        -f "${SCRIPT_DIR}/installer.py" &&
        -d "${SCRIPT_DIR}/skills" ]]; then
    SOURCE_ROOT="${SCRIPT_DIR}"
    return
  fi

  command -v curl >/dev/null 2>&1 || {
    printf '%s\n' "curl is required for remote installation." >&2
    exit 1
  }
  command -v tar >/dev/null 2>&1 || {
    printf '%s\n' "tar is required for remote installation." >&2
    exit 1
  }

  TEMP_DIR="$(mktemp -d)"
  mkdir -p "${TEMP_DIR}/source"
  curl -fsSL \
    "https://github.com/${REPOSITORY}/archive/refs/heads/${REF}.tar.gz" \
    | tar -xz --strip-components=1 -C "${TEMP_DIR}/source"
  SOURCE_ROOT="${TEMP_DIR}/source"
}

PYTHON="$(find_python)"
prepare_source

if [[ $# -eq 0 ]]; then
  set -- install
elif [[ "$1" == -* ]]; then
  set -- install "$@"
fi

"${PYTHON}" "${SOURCE_ROOT}/installer.py" "$@"
