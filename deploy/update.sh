#!/bin/sh
# Обновление: на время работ показываем страницу «тех работы», подтягиваем образ и запускаем приложение.
# Если что-то пошло не так, приложение всё равно поднимается обратно.
cd "$(dirname "$0")" || exit 1
MAINT=brs-maintenance
finish() {
  docker rm -f "$MAINT" >/dev/null 2>&1
  docker compose up -d >/dev/null 2>&1
}
trap finish EXIT
docker compose stop brs >/dev/null 2>&1
docker run -d --rm --name "$MAINT" -p 127.0.0.1:8000:8000 \
  -v "$(pwd)/maintenance:/srv:ro" \
  public.ecr.aws/docker/library/python:3.12-slim \
  python -m http.server 8000 --directory /srv >/dev/null
docker compose pull -q
docker rm -f "$MAINT" >/dev/null 2>&1
docker compose up -d
docker image prune -f >/dev/null
