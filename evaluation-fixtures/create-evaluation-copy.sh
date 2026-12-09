#!/usr/bin/env bash
# Create a disposable evaluation copy of this repository.
#
#   evaluation-fixtures/create-evaluation-copy.sh <target-dir> [--scenario clean|filtering-regression] [--include-tickets]
#
#   --scenario clean                 (default) the committed baseline, unchanged
#   --scenario filtering-regression  the baseline plus the INTENTIONAL status filtering
#                                    regression in evaluation-fixtures/filtering-regression/
#   --include-tickets                keep evaluation-tickets/ in the copy (removed by default,
#                                    because tickets are supplied to the team individually)
#
# The copy is exported from the committed HEAD (uncommitted changes are not
# included), evaluation-only material is removed, and a fresh single-commit git
# history is created. The source repository is never modified.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"

TARGET=""
SCENARIO="clean"
INCLUDE_TICKETS=0
while [ $# -gt 0 ]; do
  case "$1" in
    --scenario) SCENARIO="$2"; shift 2 ;;
    --include-tickets) INCLUDE_TICKETS=1; shift ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    -*) echo "Unknown option: $1" >&2; exit 1 ;;
    *) TARGET="$1"; shift ;;
  esac
done

if [ -z "$TARGET" ]; then
  echo "Usage: $0 <target-dir> [--scenario clean|filtering-regression] [--include-tickets]" >&2
  exit 1
fi
case "$SCENARIO" in
  clean|filtering-regression) ;;
  *) echo "Unknown scenario: $SCENARIO" >&2; exit 1 ;;
esac
if [ -e "$TARGET" ]; then
  echo "Target $TARGET already exists. Choose a new directory." >&2
  exit 1
fi

TARGET_PARENT="$(cd "$(dirname "$TARGET")" && pwd)"
TARGET="$TARGET_PARENT/$(basename "$TARGET")"
case "$TARGET/" in
  "$SOURCE_DIR"/*) echo "Target must be outside the source repository." >&2; exit 1 ;;
esac

if [ -n "$(git -C "$SOURCE_DIR" status --porcelain)" ]; then
  echo "Note: the source has uncommitted changes; they are NOT included (copy uses HEAD)." >&2
fi

mkdir -p "$TARGET"
git -C "$SOURCE_DIR" archive --format=tar HEAD | tar -x -C "$TARGET"

if [ "$SCENARIO" = "filtering-regression" ]; then
  PATCH="$SOURCE_DIR/evaluation-fixtures/filtering-regression/filtering-regression.patch"
  (cd "$TARGET" && git apply --check "$PATCH" && git apply "$PATCH")
  echo "Applied intentional evaluation fault: filtering-regression"
fi

# Remove evaluation-only material so the copy looks like the ordinary application.
rm -rf "$TARGET/evaluation-fixtures" "$TARGET/ARTICLE_NOTES.md" "$TARGET/BASELINE_VERIFICATION.md"
if [ "$INCLUDE_TICKETS" -ne 1 ]; then
  rm -rf "$TARGET/evaluation-tickets"
fi
# Strip the README section that points at evaluation material.
python3 - "$TARGET/README.md" <<'PY'
import re, sys
path = sys.argv[1]
text = open(path, encoding="utf-8").read()
text = re.sub(r"\n<!-- evaluation-materials:start -->.*?<!-- evaluation-materials:end -->\n", "\n", text, flags=re.S)
open(path, "w", encoding="utf-8").write(text)
PY

git -C "$TARGET" init --quiet --initial-branch=main
git -C "$TARGET" add -A
git -C "$TARGET" \
  -c user.name="${GIT_AUTHOR_NAME:-$(git -C "$SOURCE_DIR" config user.name || echo 'Evaluation')}" \
  -c user.email="${GIT_AUTHOR_EMAIL:-$(git -C "$SOURCE_DIR" config user.email || echo 'evaluation@localhost')}" \
  commit --quiet -m "Initial import of Support Console"

echo "Created $SCENARIO evaluation copy at $TARGET"
echo "Next steps:"
echo "  cd \"$TARGET\""
echo "  scripts/setup.sh --with-browsers"
echo "  scripts/configure-environment.sh"
echo "  make db-reset && make dev"
