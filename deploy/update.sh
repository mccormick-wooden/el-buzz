#!/bin/sh
set -eu
cd /opt/el-buzz

# Alerter dedupe state lives in memory, so restarting mid-window would re-buzz
# trains already alerted. Deploys wait until the window closes.
if python3 -c 'import sys; from elbuzz.config import load_config; from elbuzz.timeutil import chicago_now, in_window; sys.exit(0 if in_window(load_config().windows, chicago_now()) else 1)'; then
  echo "inside an alert window; deferring"
  exit 0
fi

git fetch --quiet origin main
old=$(git rev-parse HEAD)
new=$(git rev-parse origin/main)
[ "$old" = "$new" ] && exit 0

git reset --hard --quiet "$new"
if ! python3 -m unittest -q; then
  echo "tests failed at $new; staying on $old"
  git reset --hard --quiet "$old"
  exit 1
fi

systemctl daemon-reload
systemctl restart el-buzz
echo "deployed $old -> $new"
