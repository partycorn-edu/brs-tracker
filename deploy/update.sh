#!/bin/sh
# Подтягивает свежий образ и перезапускает контейнер, только если образ изменился
cd "$(dirname "$0")" && docker compose pull -q && docker compose up -d && docker image prune -f >/dev/null
