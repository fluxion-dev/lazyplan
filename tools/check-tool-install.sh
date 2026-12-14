#!/usr/bin/env bash
# Tool-install smoke: install lazyplan with uv and pipx in throwaway homes,
# prove both commands and the detected method, then exercise the upgrade path.
# Fails instead of skipping when uv or pipx is missing.
# Usage:
#   ./tools/check-tool-install.sh [--version X.Y.Z] [--from-version X.Y.Z]
#   ./tools/check-tool-install.sh --from-previous   # upgrade from the prior PyPI release
#   ./tools/check-tool-install.sh --wheel dist/lazyplan_tui-X.Y.Z-py3-none-any.whl
#   VERSION=0.51.1 ./tools/check-tool-install.sh
# Without --version the latest PyPI release is used. --wheel proves a local
# build instead and skips the PyPI upgrade exercise.
# Requires: uv, pipx, python3, curl (curl only for the PyPI paths).
set -euo pipefail
cd "$(dirname "$0")/.."

PKG="lazyplan-tui"
VERSION="${VERSION:-}"
FROM_VERSION=""
FROM_PREVIOUS=0
WHEEL=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version=*) VERSION="${1#--version=}"; shift ;;
    --version) VERSION="${2:-}"; shift 2 ;;
    --from-version=*) FROM_VERSION="${1#--from-version=}"; shift ;;
    --from-version) FROM_VERSION="${2:-}"; shift 2 ;;
    --from-previous) FROM_PREVIOUS=1; shift ;;
    --wheel=*) WHEEL="${1#--wheel=}"; shift ;;
    --wheel) WHEEL="${2:-}"; shift 2 ;;
    -h|--help)
      sed -n '2,12p' "$0"; exit 0 ;;
    -*)
      echo "error: unknown flag '$1'" >&2; exit 2 ;;
    *)
      echo "error: unknown arg '$1'" >&2; exit 2 ;;
  esac
done

# A release gate runs seconds after publish; a cached simple index would hide
# the new version from uv until the cache expires.
export UV_NO_CACHE=1

for tool in uv pipx python3; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "error: $tool is required for the tool-install smoke" >&2
    exit 2
  fi
done
if [[ -z "$WHEEL" ]] && ! command -v curl >/dev/null 2>&1; then
  echo "error: curl is required to resolve PyPI releases" >&2
  exit 2
fi
if [[ -n "$WHEEL" && ! -f "$WHEEL" ]]; then
  echo "error: wheel not found: $WHEEL" >&2
  exit 1
fi

latest_version() {
  curl -fsSL "https://pypi.org/pypi/$PKG/json" |
    python3 -c 'import json, sys; print(json.load(sys.stdin)["info"]["version"])'
}

detected_method() {
  "$1" upgrade --diagnose --json |
    python3 -c 'import json, sys; print(json.load(sys.stdin)["method"])'
}

previous_version() {
  curl -fsSL "https://pypi.org/pypi/$PKG/json" |
    python3 -c '
import json, sys

target = tuple(map(int, sys.argv[1].split(".")))
releases = [
    version
    for version in json.load(sys.stdin)["releases"]
    if len(version.split(".")) == 3 and all(part.isdigit() for part in version.split("."))
]
older = [version for version in releases if tuple(map(int, version.split("."))) < target]
print(max(older, key=lambda version: tuple(map(int, version.split(".")))) if older else "")
' "$1"
}

if [[ -z "$WHEEL" ]]; then
  if [[ -z "$VERSION" ]]; then
    VERSION="$(latest_version)"
  fi
  if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "error: cannot resolve version (got '$VERSION')" >&2
    exit 1
  fi
  if [[ "$FROM_PREVIOUS" -eq 1 ]]; then
    FROM_VERSION="$(previous_version "$VERSION")"
    if [[ -z "$FROM_VERSION" ]]; then
      echo "error: no release older than $VERSION on PyPI" >&2
      exit 1
    fi
  fi
fi

FILE_PKG="${PKG//-/_}"

# uv resolves the PEP 691 JSON view; the HTML view can show a release before
# uv sees it. Wait on the same view the install uses, then let
# install_with_retry cover any remaining edge lag.
wait_for_index() {
  local version="$1" attempt
  for attempt in $(seq 1 24); do
    if curl -fsSL -H 'Accept: application/vnd.pypi.simple.v1+json' \
      "https://pypi.org/simple/$PKG/" 2>/dev/null |
      python3 -c '
import json
import sys

try:
    files = json.load(sys.stdin)["files"]
except (ValueError, KeyError):
    raise SystemExit(1)
raise SystemExit(0 if any(sys.argv[1] in row["filename"] for row in files) else 1)
' "$FILE_PKG-$version-"; then
      return 0
    fi
    sleep 5
  done
  echo "error: PyPI does not list $PKG $version" >&2
  return 1
}

# The simple index can list a release before every CDN edge resolves it for uv
# or pipx. Retry the install, not just the index probe, so the release gate
# does not fail on that propagation gap.
install_with_retry() {
  local label="$1" attempt
  shift
  for attempt in $(seq 1 24); do
    if "$@" >/dev/null 2>&1; then
      return 0
    fi
    sleep 5
  done
  echo "error: $label did not succeed after 2 minutes" >&2
  "$@"
}

if [[ -z "$WHEEL" ]]; then
  wait_for_index "$VERSION"
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

export UV_TOOL_DIR="$WORK/uv/tools"
export UV_TOOL_BIN_DIR="$WORK/uv/bin"
export PIPX_HOME="$WORK/pipx/home"
export PIPX_BIN_DIR="$WORK/pipx/bin"
mkdir -p "$UV_TOOL_BIN_DIR" "$PIPX_BIN_DIR"

if [[ -n "$WHEEL" ]]; then
  echo "== uv tool install $WHEEL =="
  install_with_retry "uv tool install $WHEEL" uv tool install --quiet "$WHEEL"
else
  echo "== uv tool install $PKG==$VERSION =="
  install_with_retry "uv tool install $PKG==$VERSION" uv tool install --quiet "$PKG==$VERSION"
fi
UV_LPUI="$UV_TOOL_BIN_DIR/lpui"
test -x "$UV_LPUI"
test -x "$UV_TOOL_BIN_DIR/lazyplan"
if [[ -z "$WHEEL" ]]; then
  [[ "$("$UV_LPUI" --version)" == "$VERSION" ]]
else
  VERSION="$("$UV_LPUI" --version)"
fi

echo "== uv method detection =="
UV_DIAG="$("$UV_LPUI" upgrade --diagnose --json)"
python3 - "$UV_DIAG" <<'PY'
import json
import sys

data = json.loads(sys.argv[1])
if data["method"] != "uv" or not data["upgradeable"]:
    raise SystemExit(f"uv install not detected: {data['method']} {data['upgradeable']}")
PY

# pipx >= 1.19 refuses to reuse an environment whose interpreter sits under a
# path another account can change, such as GitHub's /opt/hostedtoolcache.
# Give pipx a trusted system interpreter so its --force upgrade path works.
PIPX_PYTHON=""
for candidate in /usr/bin/python3 /usr/local/bin/python3; do
  if [[ -x "$candidate" ]] &&
    "$candidate" -c 'import sys; raise SystemExit(sys.version_info < (3, 11))' 2>/dev/null; then
    PIPX_PYTHON="$candidate"
    break
  fi
done
PIPX_PYTHON_ARG=""
if [[ -n "$PIPX_PYTHON" ]]; then
  PIPX_PYTHON_ARG="--python $PIPX_PYTHON"
  # `lpui upgrade` spawns pipx itself, without our --python flag; the
  # environment default makes those child calls inherit the same
  # trusted interpreter (already-released binaries included).
  export PIPX_DEFAULT_PYTHON="$PIPX_PYTHON"
fi

if [[ -n "$WHEEL" ]]; then
  echo "== pipx install $WHEEL =="
  install_with_retry "pipx install $WHEEL" \
    pipx install --quiet $PIPX_PYTHON_ARG "$WHEEL"
else
  echo "== pipx install $PKG==$VERSION =="
  install_with_retry "pipx install $PKG==$VERSION" \
    pipx install --quiet $PIPX_PYTHON_ARG "$PKG==$VERSION"
fi
PIPX_LPUI="$PIPX_BIN_DIR/lpui"
test -x "$PIPX_LPUI"
test -x "$PIPX_BIN_DIR/lazyplan"
[[ "$("$PIPX_LPUI" --version)" == "$VERSION" ]]

echo "== pipx method detection =="
PIPX_DIAG="$("$PIPX_LPUI" upgrade --diagnose --json)"
python3 - "$PIPX_DIAG" <<'PY'
import json
import sys

data = json.loads(sys.argv[1])
if data["method"] != "pipx" or not data["upgradeable"]:
    raise SystemExit(f"pipx install not detected: {data['method']} {data['upgradeable']}")
PY

if [[ -n "$WHEEL" ]]; then
  echo "wheel smoke only: PyPI upgrade exercise skipped"
elif [[ -n "$FROM_VERSION" ]]; then
  echo "== upgrade uv from $FROM_VERSION to $VERSION =="
  install_with_retry "uv tool install $PKG==$FROM_VERSION" uv tool install --quiet "$PKG==$FROM_VERSION" --force
  [[ "$("$UV_LPUI" --version)" == "$FROM_VERSION" ]]
  FROM_METHOD="$(detected_method "$UV_LPUI")"
  if [[ "$FROM_METHOD" == "uv" ]]; then
    "$UV_LPUI" upgrade
  else
    # The first uv-aware release follows one that cannot detect its own uv
    # install. Use the documented forced install, then prove the new version
    # can upgrade itself next time.
    echo "previous release reports '$FROM_METHOD'; using uv tool install --force"
    install_with_retry "uv tool install $PKG==$VERSION" uv tool install --quiet "$PKG==$VERSION" --force
  fi
  [[ "$("$UV_LPUI" --version)" == "$VERSION" ]]

  echo "== upgraded uv method detection =="
  UV_DIAG="$("$UV_LPUI" upgrade --diagnose --json)"
  python3 - "$UV_DIAG" <<'PY'
import json
import sys

data = json.loads(sys.argv[1])
if data["method"] != "uv" or not data["upgradeable"]:
    raise SystemExit(f"upgraded uv install not detected: {data['method']} {data['upgradeable']}")
PY

  echo "== upgrade pipx from $FROM_VERSION to $VERSION =="
  install_with_retry "pipx install $PKG==$FROM_VERSION" \
    pipx install --quiet $PIPX_PYTHON_ARG "$PKG==$FROM_VERSION" --force
  [[ "$("$PIPX_LPUI" --version)" == "$FROM_VERSION" ]]
  "$PIPX_LPUI" upgrade
  [[ "$("$PIPX_LPUI" --version)" == "$VERSION" ]]
else
  echo "== upgrade is a guarded no-op at the latest release =="
  "$UV_LPUI" upgrade
  "$PIPX_LPUI" upgrade
fi

echo "tool-install smoke green (v$VERSION)"
