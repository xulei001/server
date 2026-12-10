#!/bin/bash
# 每日更新 SRS 推流鉴权码为当天日期的平方
CONF="/usr/local/srs/conf/srs.conf"
TODAY=$(date +%Y%m%d)
NEW_KEY=$((TODAY * TODAY))

sed -i "s/key [0-9]*/key ${NEW_KEY}/" "$CONF"
systemctl reload srs 2>/dev/null || kill -HUP $(cat /usr/local/srs/objs/srs.pid 2>/dev/null) 2>/dev/null
echo "$(date '+%Y-%m-%d %H:%M:%S') Updated auth key to ${NEW_KEY} (date: ${TODAY})" >> /var/log/srs-auth-update.log
