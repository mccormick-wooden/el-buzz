#!/bin/sh
set -eu
cd /opt/el-buzz

if [ ! -f config.json ]; then
  echo "config.json missing: scp it to /opt/el-buzz/config.json first" >&2
  exit 1
fi

apt-get install -y python3
id elbuzz >/dev/null 2>&1 || useradd --system --no-create-home --home-dir /opt/el-buzz --shell /usr/sbin/nologin elbuzz
chown elbuzz config.json
chmod 600 config.json

systemctl link /opt/el-buzz/deploy/el-buzz-update.service
systemctl enable --now /opt/el-buzz/deploy/el-buzz.service /opt/el-buzz/deploy/el-buzz-update.timer
systemctl status --no-pager el-buzz
