#!/bin/bash
# Execute an activity in a REAL macOS Terminal.app window and save the genuine
# visible terminal text to evidence/terminal_transcripts/activity_<N>.txt.
# The window stays open so the user can take a manual macOS screenshot.
set -e
ACT="$1"
ROOT="/Users/sanskarmetri/Documents/BigData_Systems_Project"
DIR="$ROOT/evidence/terminal_transcripts"
MARKER="$DIR/.done_${ACT}"
OUT="$DIR/activity_${ACT}.txt"
mkdir -p "$DIR"
rm -f "$MARKER" "$OUT"

before=$(osascript -e 'tell application "Terminal" to return id of every window')

osascript - "$ACT" <<'AS' >/dev/null
on run argv
    set act to item 1 of argv
    tell application "Terminal"
        activate
        do script "bash /Users/sanskarmetri/Documents/BigData_Systems_Project/scripts/run_activity.sh " & act
    end tell
end run
AS

after=$(osascript -e 'tell application "Terminal" to return id of every window')
WID=$(comm -13 <(printf '%s\n' "$before" | tr ',' '\n' | sed 's/^ *//' | sort) \
               <(printf '%s\n' "$after"  | tr ',' '\n' | sed 's/^ *//' | sort) | head -1)
if [ -z "$WID" ]; then
    echo "ERROR: could not identify the new Terminal window" >&2
    exit 1
fi
osascript - "$ACT" "$WID" <<'AS' >/dev/null
on run argv
    set act to item 1 of argv
    set wid to (item 2 of argv) as integer
    tell application "Terminal"
        set custom title of selected tab of window id wid to "ACT " & act & " - BDS Project"
    end tell
end run
AS
echo "Terminal window id: $WID (activity $ACT)"

for i in $(seq 1 180); do
    if [ -f "$MARKER" ]; then break; fi
    sleep 1
done
if [ ! -f "$MARKER" ]; then
    echo "ERROR: activity $ACT did not finish (marker missing)" >&2
    exit 1
fi
sleep 1
osascript - "$WID" <<'AS' > "$OUT"
on run argv
    set wid to (item 1 of argv) as integer
    tell application "Terminal"
        return (contents of selected tab of window id wid)
    end tell
end run
AS
echo "Transcript saved: $OUT ($(wc -l < "$OUT") lines)"
