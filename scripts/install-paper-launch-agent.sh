#!/bin/bash
set -euo pipefail

if [[ "$(uname -s)" != Darwin ]]; then
    echo "Run this installer on macOS." >&2
    exit 1
fi

repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
python_bin="$(command -v python3)"
label=com.athemventures.soxl-paper
domain="gui/$(id -u)"
agent_dir="$HOME/Library/LaunchAgents"
data_dir="$HOME/Library/Application Support/SOXL Paper Bot"
plist="$agent_dir/$label.plist"

umask 077
mkdir -p "$agent_dir" "$data_dir"
if launchctl print "$domain/$label" >/dev/null 2>&1; then
    launchctl bootout "$domain/$label"
fi
if /usr/sbin/lsof -nP -iTCP:8765 -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port 8765 is occupied. Stop the existing foreground simulator and rerun." >&2
    exit 1
fi

"$python_bin" - "$plist" "$label" "$repo_dir" "$data_dir" <<'PY'
import os
import plistlib
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Python 3.10 or newer is required.")

plist, label, repo, data = sys.argv[1:]
data_dir = Path(data)
target = Path(plist)
tmp = target.with_suffix(".tmp")
with tmp.open("wb") as stream:
    plistlib.dump({
        "Label": label,
        "ProgramArguments": [sys.executable, str(Path(repo) / "paper_bot.py")],
        "EnvironmentVariables": {"SOXL_PAPER_DB": str(data_dir / "state.sqlite3")},
        "WorkingDirectory": data,
        "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False},
        "ThrottleInterval": 10,
        "StandardOutPath": str(data_dir / "stdout.log"),
        "StandardErrorPath": str(data_dir / "stderr.log"),
    }, stream)
os.replace(tmp, target)
PY

plutil -lint "$plist"
launchctl enable "$domain/$label"
launchctl bootstrap "$domain" "$plist"
for ((attempt=0; attempt<15; attempt++)); do
    if curl --silent --fail --max-time 1 http://127.0.0.1:8765/status >/dev/null; then
        echo "Paper dashboard ready at http://127.0.0.1:8765/"
        exit 0
    fi
    sleep 1
done
echo "Paper dashboard did not respond. See $data_dir/stderr.log." >&2
exit 1
