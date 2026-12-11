#!/bin/sh
# Установка на VPS, один раз. Из папки проекта:
#   ./deploy/install.sh ghcr.io/ВЛАДЕЛЕЦ/brs-tracker
# Повторный запуск безопасен: база и настройки сохраняются, просто обновится образ.
set -e
cd "$(dirname "$0")"
IMAGE="$1"
[ -n "$IMAGE" ] || { echo "Укажи образ: ./deploy/install.sh ghcr.io/владелец/brs-tracker"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "Сначала установи Docker: https://docs.docker.com/engine/install/"; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "Нужен плагин docker compose"; exit 1; }
[ -f .env ] || cp .env.example .env
sed -i "s|^BRS_IMAGE=.*|BRS_IMAGE=$IMAGE:latest|" .env
chmod +x update.sh watch.sh
./update.sh
if command -v crontab >/dev/null 2>&1; then
  (crontab -l 2>/dev/null | grep -v 'watch.sh'; echo "* * * * * $(pwd)/watch.sh >/dev/null 2>&1") | crontab -
  echo "Кнопка «Обновить сайт» в админке включена (cron раз в минуту)."
else
  echo "cron не найден: кнопка обновления работать не будет, обновляй через ./deploy/update.sh"
fi
echo "Готово. Приложение слушает http://127.0.0.1:8000. Дальше поставь nginx или Caddy с https (см. README)."
