# ytbot

Telegram-бот: ссылка на YouTube/Shorts → видео в чат (до 2 ГБ, MTProto через kurigram).

## Первый запуск на VPS

```bash
# на сервере, от root
curl -fsSL https://raw.githubusercontent.com/<user>/<repo>/main/deploy/setup.sh -o setup.sh
bash setup.sh https://github.com/<user>/<repo>.git
nano /opt/ytbot/.env        # API_ID, API_HASH (my.telegram.org), BOT_TOKEN (@BotFather)
systemctl start ytbot
journalctl -u ytbot -f
```

## Автодеплой

Push в `main` → GitHub Actions заходит по SSH, делает `git reset --hard`,
обновляет зависимости, рестартит сервис.

Secrets репозитория (Settings → Secrets and variables → Actions):

- `VPS_HOST` — IP сервера
- `VPS_USER` — `root` (или юзер с правом systemctl restart ytbot без пароля)
- `VPS_SSH_KEY` — приватный ключ (лучше отдельный deploy-ключ: `ssh-keygen -t ed25519`,
  публичную часть в `~/.ssh/authorized_keys` на сервере)

## Куки YouTube (когда с VPS начнёт требовать авторизацию)

1. В браузере под (лучше отдельным) Google-аккаунтом поставить расширение
   "Get cookies.txt LOCALLY", экспортировать куки youtube.com.
2. Положить в `/opt/ytbot/cookies.txt`, в `.env`: `COOKIES_FILE=/opt/ytbot/cookies.txt`.
3. `systemctl restart ytbot`.

## Настройки (.env)

`ALLOWED_USERS` — whitelist user_id через запятую (пусто = доступ всем, не советую);
`MAX_HEIGHT` — потолок качества (1080); `MAX_CONCURRENT` — параллельные загрузки (2).
