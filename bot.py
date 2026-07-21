"""Telegram-бот: ссылка на YouTube/Shorts -> видео в чат.

Pyrogram (MTProto, лимит отправки 2 ГБ) + yt-dlp.
"""

import asyncio
import json
import logging
import os
import re
import shutil
import tempfile

from pathlib import Path

from dotenv import load_dotenv
from pyrogram import Client, filters
from pyrogram.enums import ChatAction
from pyrogram.types import Message
from yt_dlp import YoutubeDL

load_dotenv()

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
# Пусто = доступ всем. Иначе список user_id через запятую.
ALLOWED_USERS = {
    int(x) for x in os.getenv("ALLOWED_USERS", "").replace(" ", "").split(",") if x
}
COOKIES_FILE = os.getenv("COOKIES_FILE") or None
MAX_HEIGHT = int(os.getenv("MAX_HEIGHT", "1080"))
MAX_CONCURRENT = int(os.getenv("MAX_CONCURRENT", "2"))
CACHE_FILE = Path(os.getenv("CACHE_FILE", "file_id_cache.json"))

URL_RE = re.compile(
    r"(?:https?://)?(?:www\.|m\.)?"
    r"(?:youtube\.com/(?:watch\?\S*?v=|shorts/|live/|embed/)|youtu\.be/)"
    r"([\w-]{11})"
)

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
log = logging.getLogger("ytbot")

sem = asyncio.Semaphore(MAX_CONCURRENT)
cache: dict[str, str] = (
    json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}
)

app = Client("ytbot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)


def save_cache() -> None:
    CACHE_FILE.write_text(json.dumps(cache))


def download(video_id: str, outdir: str) -> dict:
    """Блокирующая загрузка через yt-dlp. Возвращает info-dict."""
    opts = {
        # H.264 + AAC в mp4: инлайн-плеер Telegram и нормальная пересылка.
        "format": (
            f"bv*[vcodec^=avc1][height<={MAX_HEIGHT}]+ba[acodec^=mp4a]"
            f"/b[ext=mp4]/b"
        ),
        "merge_output_format": "mp4",
        "outtmpl": os.path.join(outdir, "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "concurrent_fragment_downloads": 4,
    }
    if COOKIES_FILE:
        opts["cookiefile"] = COOKIES_FILE
    with YoutubeDL(opts) as ydl:
        return ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}")


@app.on_message(filters.command("start") & filters.private)
async def start(_, message: Message) -> None:
    await message.reply("Кинь ссылку на YouTube-видео или Shorts — пришлю файл.")


@app.on_message(filters.text & filters.private)
async def handle(client: Client, message: Message) -> None:
    if ALLOWED_USERS and message.from_user.id not in ALLOWED_USERS:
        return

    m = URL_RE.search(message.text)
    if not m:
        await message.reply("Не вижу ссылки на YouTube.")
        return
    video_id = m.group(1)

    # Кэш: то же видео отправляем мгновенно по file_id.
    if video_id in cache:
        try:
            await message.reply_video(cache[video_id])
            return
        except Exception:  # noqa: BLE001 - протухший file_id, качаем заново
            cache.pop(video_id, None)

    status = await message.reply("⏳ Скачиваю…")
    tmpdir = tempfile.mkdtemp(prefix="ytbot_")
    try:
        async with sem:
            info = await asyncio.to_thread(download, video_id, tmpdir)
            path = info["requested_downloads"][0]["filepath"]
            await status.edit_text("📤 Отправляю…")
            await client.send_chat_action(message.chat.id, ChatAction.UPLOAD_VIDEO)
            sent = await message.reply_video(
                path,
                duration=int(info.get("duration") or 0),
                width=info.get("width") or 0,
                height=info.get("height") or 0,
                supports_streaming=True,
            )
        if sent.video:
            cache[video_id] = sent.video.file_id
            save_cache()
        await status.delete()
    except Exception as e:  # noqa: BLE001
        log.exception("failed for %s", video_id)
        err = str(e).split("\n")[0][:300]
        await status.edit_text(f"❌ Не получилось: {err}")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    app.run()
