# Выкладка на VPS через GHCR

Схема: `git push` → GitHub Actions собирает образ и кладёт в GHCR → на VPS одна команда подтягивает его.

## Один раз

1. Залей проект в репозиторий GitHub (ветка `main`). После первого пуша во вкладке Actions появится сборка.
2. Открой пакет: GitHub → профиль → Packages → твой образ → Package settings → Change visibility → Public.
   Тогда на VPS не нужен логин. Если оставишь приватным, один раз выполни `docker login ghcr.io -u ЛОГИН` с токеном, у которого есть право `read:packages`.
3. На VPS должен стоять Docker с плагином compose. Скопируй папку `deploy/` на сервер, например в `/opt/brs/`.
4. В ней: `cp .env.example .env`, впиши свой `BRS_IMAGE`, почту для `VAPID_SUBJECT`, при желании `REG_CODE`.
5. Запуск: `./update.sh`. Приложение слушает `127.0.0.1:8000`, поставь перед ним nginx или Caddy с https (без https не работают push и установка на телефон).

Если раньше стоял systemd-вариант, перенеси `brs.db` в том: `docker compose cp brs.db brs:/data/brs.db`, затем `docker compose restart`.

## Каждое обновление

`git push`, подожди зелёную галочку в Actions (2–4 минуты), на VPS выполни `/opt/brs/update.sh`. Миграции базы применяются сами.

Хочешь без рук, добавь в `crontab -e`: `*/10 * * * * /opt/brs/update.sh`.

Бэкап: кнопка в админке или `docker compose cp brs:/data/brs.db .`. Образ собирается под x86-64; для ARM-сервера добавь в workflow `platforms: linux/amd64,linux/arm64`.
