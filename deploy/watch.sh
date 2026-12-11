#!/bin/sh
# Раз в минуту (cron): если в админке нажали «Обновить сайт», запускаем обновление
cd "$(dirname "$0")" || exit 1
if docker compose exec -T brs test -f /data/update.request 2>/dev/null; then
  docker compose exec -T brs rm -f /data/update.request
  ./update.sh
fi
