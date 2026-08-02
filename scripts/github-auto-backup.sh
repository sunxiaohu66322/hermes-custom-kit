#!/bin/bash
# Hermes State GitHub Auto Backup
# Run daily or on session end

cd /c/Users/Administrator/.hermes || exit 1

# Stage changes
git add -A

# Check if there are changes to commit
if git diff --cached --quiet; then
    echo "No changes to backup"
    exit 0
fi

# Commit with date stamp
DATE=$(date +%Y-%m-%d_%H%M)
git commit -m "auto-backup: ${DATE}" --no-allow-empty-message

# Push to GitHub
git -c http.proxy="" -c https.proxy="" push origin master 2>&1 || {
    echo "Push failed, will retry next cycle"
    exit 1
}

echo "Backup pushed: ${DATE}"
