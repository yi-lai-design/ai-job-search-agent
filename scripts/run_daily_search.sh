#!/bin/bash
# Wrapper invoked by launchd (see ~/Library/LaunchAgents/com.aijobsearch.schedule.plist)
# to run /designjobsearch unattended every morning. Not meant to be run by hand
# except to test the automation itself — for a normal manual run, just open this
# repo in Claude Code and type /designjobsearch.
#
# Runs fully unattended: no permission prompts, no pause before submitting real
# applications. This is only safe because /application-review's safety checks
# and preferences.json's daily_application_target still gate what gets applied to.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLAUDE_BIN="$(command -v claude || echo "$HOME/.local/bin/claude")"
LOG_DIR="$REPO_DIR/data/run_logs"
mkdir -p "$LOG_DIR"

TIMESTAMP="$(date +%Y-%m-%dT%H-%M-%S)"
LOG_FILE="$LOG_DIR/$TIMESTAMP.log"

cd "$REPO_DIR"

"$CLAUDE_BIN" -p "/designjobsearch" \
  --chrome \
  --dangerously-skip-permissions \
  --add-dir "$REPO_DIR" \
  --max-budget-usd 5 \
  --output-format text \
  > "$LOG_FILE" 2>&1

echo "$TIMESTAMP: run complete, log at $LOG_FILE" >> "$LOG_DIR/history.log"
