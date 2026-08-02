#!/usr/bin/env bash
set -euo pipefail

# Ensure cron environment can find git credentials
export HOME="${HOME:-/home/simon}"
export PATH="/usr/bin:/bin:/usr/local/bin:$PATH"

# Hermes Custom Kit - Auto-sync to GitHub
# Runs every 5 min via cron, detects file changes and auto-commits+pushes

KIT_DIR="/mnt/j/SimonApp/AI-Workspace/hermes-custom-kit"
cd "$KIT_DIR"

LOG="$KIT_DIR/auto-sync.log"

if [ ! -d .git ]; then
  exit 0
fi

HAS_CHANGES=$(git status --porcelain 2>/dev/null | wc -l)

if [ "$HAS_CHANGES" -eq 0 ]; then
  exit 0
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Detected $HAS_CHANGES changed files, syncing..." >> "$LOG"

# Sensitive file check
SENSITIVE=0
for f in $(git diff --name-only 2>/dev/null); do
  # Skip self - the grep pattern itself contains these strings
  [ "$f" = "auto-sync.sh" ] && continue
  if grep -q "a2911c24\|MDNiNTcwZGE\|ghp_" "$f" 2>/dev/null; then
    SENSITIVE=$((SENSITIVE + 1))
  fi
done

if [ "$SENSITIVE" -gt 0 ]; then
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] WARNING: Sensitive files detected, skipping auto-sync" >> "$LOG"
  exit 1
fi

git add -A 2>>"$LOG"

CHANGED=$(git diff --cached --name-only 2>/dev/null | wc -l)
ADDED=$(git diff --cached --name-only --diff-filter=A 2>/dev/null | wc -l)
MODIFIED=$(git diff --cached --name-only --diff-filter=M 2>/dev/null | wc -l)
DELETED=$(git diff --cached --name-only --diff-filter=D 2>/dev/null | wc -l)

MSG="auto-sync $(date '+%Y-%m-%d %H:%M'): ${CHANGED} files"
[ "$ADDED" -gt 0 ] && MSG="${MSG} (+${ADDED} new)"
[ "$MODIFIED" -gt 0 ] && MSG="${MSG} (~${MODIFIED} modified)"
[ "$DELETED" -gt 0 ] && MSG="${MSG} (-${DELETED} deleted)"

git commit -m "$MSG" 2>>"$LOG"

if git push origin main 2>>"$LOG"; then
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] Pushed: $MSG" >> "$LOG"
else
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] Push FAILED" >> "$LOG"
fi
