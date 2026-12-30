#!/usr/bin/env bash
set -euo pipefail

usage() {
  printf 'Usage: %s <Orbitals-PID>\n' "${0##*/}"
  printf 'Run on SteamMachine with the PID from pgrep -n -x Orbitals.\n'
  printf 'Briefly pauses the game and reinitializes both controllers; sudo may prompt.\n'
}

fail() {
  printf 'Error: %s\n' "$*" >&2
  exit 1
}

if [[ $# == 1 && $1 == --help ]]; then
  usage
  exit 0
fi

if [[ $# != 1 || ! ${1:-} =~ ^[1-9][0-9]*$ ]]; then
  usage >&2
  exit 2
fi

pid=$1
[[ -O /proc/$pid/status ]] || fail "PID $pid is not a process owned by the current user."
IFS= read -r name < "/proc/$pid/comm" || fail "Cannot read the name of PID $pid."
[[ $name == Orbitals ]] || fail "PID $pid is '$name', not Orbitals."

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ -r $script_dir/pad-reinit.gdb ]] || fail "Missing GDB commands in $script_dir/pad-reinit.gdb."
[[ -x /usr/bin/gdb ]] || fail "Expected an executable /usr/bin/gdb on SteamMachine."
command -v sudo >/dev/null || fail "sudo is required."
command -v timeout >/dev/null || fail "GNU timeout is required."

status=0
sudo timeout -s INT 90 /usr/bin/gdb -nx -batch \
  -iex 'set auto-load off' -iex 'set auto-solib-add off' \
  -p "$pid" -x "$script_dir/pad-reinit.gdb" || status=$?

if ! grep -Eq '^TracerPid:[[:space:]]+0$' "/proc/$pid/status"; then
  printf 'Error: Could not verify that GDB detached from PID %s. Check the process before retrying.\n' "$pid" >&2
  if (( status == 0 )); then
    status=1
  fi
fi
if (( status != 0 )); then
  printf 'Controller recovery failed (exit %s); inspect GDB output and Orbitals.log before retrying.\n' "$status" >&2
  exit "$status"
fi
printf 'GDB detached. Check Orbitals.log for both player attachments.\n'
