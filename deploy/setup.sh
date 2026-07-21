#!/usr/bin/env bash
# Первичная настройка VPS. Запускать от root:
#   bash setup.sh <git-repo-url>
set -euo pipefail

REPO_URL=${1:?usage: setup.sh <git-repo-url>}
DIR=/opt/ytbot

apt-get update
apt-get install -y ffmpeg git python3-venv

if [ ! -d "$DIR/.git" ]; then
    git clone "$REPO_URL" "$DIR"
fi
cd "$DIR"

python3 -m venv .venv
.venv/bin/pip install -U pip setuptools wheel
.venv/bin/pip install -r requirements.txt

cp -n .env.example .env || true
cp deploy/ytbot.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable ytbot

# Еженедельное обновление yt-dlp (он регулярно протухает).
cat > /etc/cron.d/ytbot-update <<'EOF'
0 4 * * 1 root /opt/ytbot/.venv/bin/pip install -q -U yt-dlp && systemctl restart ytbot
EOF

echo
echo "Дальше:"
echo "  1. nano $DIR/.env   # заполнить API_ID, API_HASH, BOT_TOKEN"
echo "  2. systemctl start ytbot && journalctl -u ytbot -f"
