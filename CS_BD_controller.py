import asyncio
import glob
import hashlib
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
import telebot
from telebot import types
from telethon import TelegramClient, functions, types as tl_types
from telethon.errors import (
    AuthKeyUnregisteredError,
    ChannelPrivateError,
    ChatWriteForbiddenError,
    FloodWaitError,
    PeerFloodError,
    PhoneNumberInvalidError,
    SessionPasswordNeededError,
    UserBannedInChannelError,
    UserDeactivatedBanError,
    UserDeactivatedError,
)

# ================= CS_BD কনফিগারেশন =================
BOT_TOKEN = "9019951569:AAHBwIFWOcZRKyFlXEGyLCNcVWnCciXpKAw"
ADMIN_ID = 8885208652  # আপনার নিজের Telegram Numeric ID

API_ID = 30840846
API_HASH = "e61a6451d1b8b1c73b75e1c639b993f3"

FIREBASE_DB_URL = "https://seyam-51957-default-rtdb.firebaseio.com"

AUTO_LOAD_SESSIONS = True
MANUAL_SESSION_NAMES = ["CS_BD_acc_1"]
SESSIONS_DIR = os.path.dirname(os.path.abspath(__file__)) or "."
MEDIA_CACHE_DIR = os.path.join(SESSIONS_DIR, "cs_bd_media_cache")
HOSTED_BOTS_DIR = os.path.join(SESSIONS_DIR, "cs_bd_hosted_bots")
REPORT_LOG_FILE = os.path.join(SESSIONS_DIR, "cs_bd_report_logs.json")
os.makedirs(MEDIA_CACHE_DIR, exist_ok=True)
os.makedirs(HOSTED_BOTS_DIR, exist_ok=True)

# স্পিড প্রোফাইল: কম -> মিডিয়াম -> হাফ -> ফুল
SPEED_MODES = {
    "low": {"label": "🐢 কম (Low)", "delay": 1.8, "burst": 2, "media_burst": 1},
    "medium": {"label": "🚶 মিডিয়াম (Medium)", "delay": 0.9, "burst": 6, "media_burst": 2},
    "half": {"label": "🏃 হাফ (Half)", "delay": 0.35, "burst": 18, "media_burst": 4},
    "full": {"label": "⚡ ফুল (Full)", "delay": 0.0, "burst": 50, "media_burst": 5},
}
DEFAULT_SPEED_MODE = "full"
MAX_AUTO_CHAT_TARGETS = 3

# রিপোর্ট কনফিগারেশন (প্রতি অ্যাকাউন্ট থেকে ৫০-৬০টা রিয়েল রিপোর্ট)
REPORTS_MIN_PER_ACCOUNT = 50
REPORTS_MAX_PER_ACCOUNT = 60
REPORT_DELAY_SECONDS = 0.25

# খতরনাক রিপোর্ট নাম ও Telethon reason ম্যাপিং
REPORT_PROFILES = [
    ("💀 Scam / টাকা মারার গ্যাং", "fake"),
    ("💣 Cyber Fraud / ভুয়া পেমেন্ট", "fake"),
    ("🔥 Spam / ফ্লাড ব্লাস্ট", "spam"),
    ("⚔️ Violence / হুমকি-ধামকি", "violence"),
    ("🔞 Adult / অশ্লীল কনটেন্ট", "porn"),
    ("☣️ Illegal / নিষিদ্ধ অপারেশন", "other"),
]

REPORT_MESSAGES = [
    "এই আইডি আমার কাছে টাকা মারছে, ফুল স্ক্যামার!",
    "টাকা নিয়ে ব্লক করে দিছে, চরম প্রতারণা করতেছে।",
    "ভুয়া পেমেন্ট প্রুফ দেখিয়ে মানুষের টাকা হাতিয়ে নিচ্ছে।",
    "আবল তাবল স্ক্যাম অফার দিয়ে টাকা লুট করছে।",
    "অ্যাডভান্স টাকা নিয়ে কোনো সার্ভিস দেয় না, রিপোর্ট খাক।",
    "ফেক অ্যাডমিন সেজে টাকা মারছে, দ্রুত ব্যান চাই।",
    "টাকা মেরে গায়েব হয়ে গেছে, চরম ফ্রড অ্যাকাউন্ট।",
    "ভুয়া লেনদেনের নামে সাধারণ মানুষের টাকা চুরি করছে।",
]

# CS_BD সিম্পল ইমোজি লিস্ট
SIMPLE_EMOJIS = [
    "👍", "❤️", "🔥", "🎉", "👏",
    "😁", "😍", "🤩", "💯", "🙏",
    "👌", "🥰", "🤣", "🤯", "🤝",
    "😢", "😡", "💩", "🤮", "💔",
    "🕊️", "🐳", "💊", "🌭", "🍌",
]

# CS_BD রেয়ার ও কান্নার ইমোজি লিস্ট
RARE_EMOJIS = [
    "🦄", "👾", "🪩", "🧨", "🫡",
    "🫠", "🥶", "🗿", "👑", "⚡",
    "🧛", "🧿", "🛸", "🏴‍☠️", "💎",
    "😭", "🥲", "😿", "😓", "💧",
    "😩", "😫", "🥺", "🥀", "👻",
    "🎭", "🔮", "🗡️", "🖤", "🌪️",
]

# সব আউল-ফাউল / মিক্সড ইমোজি লিস্ট (Chaos Auto-Rotate - Ultra Expanded)
CHAOS_EMOJIS = list(dict.fromkeys(
    RARE_EMOJIS
    + SIMPLE_EMOJIS
    + [
        "🤡", "🥴", "🤢", "🤠", "🎃", "🐙", "🦑", "🪫", "🪬", "🪿",
        "🧟", "🧌", "🐞", "🪳", "🪰", "🪱", "🦩", "🦥", "🦨", "🦡",
        "🦔", "🐿️", "🦀", "🦞", "🦐", "🦕", "🦖", "🦤", "🦚", "🦃",
        "🐷", "🐸", "🐒", "🦍", "🦧", "🐽", "💩", "🤮", "🤧", "🥵",
        "🥶", "🤠", "🥳", "🥸", "🧐", "🤓", "😈", "👿", "💀", "☠️",
        "👽", "🤖", "🎃", "😺", "😸", "😹", "😻", "😼", "😽", "🙀",
        "😿", "😾", "🫶", "🫰", "🫵", "🤌", "🤏", "🖕", "🤙", "🦴",
        "🧠", "🫀", "🫁", "🦷", "👅", "👀", "👁️", "🫦", "💋", "🧻",
        "🧽", "🧴", "🧯", "🧲", "🪜", "🪣", "🪤", "🪦", "🪧", "🪪",
    ]
))
# ========================================================

bot = telebot.TeleBot(BOT_TOKEN)
pending_links = {}         # admin_id -> সর্বশেষ লিংক
saved_links = {}           # admin_id -> list[str]
login_states = {}          # admin_id -> dict(step, ...)
auto_chat_tasks = {}       # admin_id -> list[dict]
reaction_loop_tasks = {}   # admin_id -> dict(stop_event, link, thread, changes)
view_patrol_tasks = {}     # admin_id -> dict(stop_event, link, thread, cycles)
admin_speed_modes = {}     # admin_id -> "low" | "medium" | "half" | "full"
hosted_processes = {}      # bot_id -> dict(name, dir, entry, proc, log_path, started_at)
report_logs_guard = threading.Lock()

loop = asyncio.new_event_loop()
loop_ready = threading.Event()
session_locks = {}
session_locks_guard = threading.Lock()
persistent_clients = {}      # abs_session_base -> TelegramClient
discussion_cache = {}        # (abs_session_base, str(peer), msg_id) -> (entity, reply_to_id)
entity_cache = {}            # (abs_session_base, str(peer)) -> entity
session_cooldowns = {}       # abs_session_base -> timestamp (until)
dead_sessions = set()        # স্থায়ীভাবে ব্যান/রিভোকড সেশন


# ================= রিপোর্ট লগ (রিপোর্ট চেক) =================
def load_report_logs() -> list:
    with report_logs_guard:
        if not os.path.exists(REPORT_LOG_FILE):
            return []
        try:
            with open(REPORT_LOG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []


def append_report_log(entry: dict):
    with report_logs_guard:
        logs = []
        if os.path.exists(REPORT_LOG_FILE):
            try:
                with open(REPORT_LOG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        logs = data
            except Exception:
                logs = []
        logs.append(entry)
        logs = logs[-100:]
        with open(REPORT_LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)


# ================= বট হোস্টিং (PY / ZIP) =================
def _find_entry_script(folder_path: str):
    preferred = ["bot.py", "main.py", "app.py", "run.py", "index.py"]
    for name in preferred:
        candidate = os.path.join(folder_path, name)
        if os.path.isfile(candidate):
            return candidate
    py_files = []
    for root, _, files in os.walk(folder_path):
        for fn in files:
            if fn.endswith(".py"):
                py_files.append(os.path.join(root, fn))
    py_files.sort(key=lambda p: (p.count(os.sep), p))
    return py_files[0] if py_files else None


def host_uploaded_bot_file(message, chat_id: int):
    doc = message.document
    if not doc:
        bot.send_message(chat_id, "❌ দয়া করে একটি .py বা .zip ফাইল পাঠান।")
        return

    orig_name = doc.file_name or f"bot_{int(time.time())}.py"
    safe_name = re.sub(r"[^\w.\-]", "_", orig_name)
    lower = safe_name.lower()
    if not (lower.endswith(".py") or lower.endswith(".zip")):
        bot.send_message(chat_id, "❌ শুধুমাত্র .py অথবা .zip ফাইল সাপোর্ট করে।")
        return

    bot_id = f"bot_{int(time.time())}_{random.randint(100, 999)}"
    bot_dir = os.path.join(HOSTED_BOTS_DIR, bot_id)
    os.makedirs(bot_dir, exist_ok=True)

    file_info = bot.get_file(doc.file_id)
    raw_bytes = bot.download_file(file_info.file_path)
    upload_path = os.path.join(bot_dir, safe_name)
    with open(upload_path, "wb") as f:
        f.write(raw_bytes)

    if lower.endswith(".zip"):
        try:
            with zipfile.ZipFile(upload_path, "r") as zf:
                zf.extractall(bot_dir)
        except Exception as e:
            bot.send_message(chat_id, f"❌ ZIP আনজিপ করতে সমস্যা হয়েছে: {e}")
            return

    entry_script = upload_path if lower.endswith(".py") else _find_entry_script(bot_dir)
    if not entry_script or not os.path.isfile(entry_script):
        bot.send_message(chat_id, "❌ হোস্ট করার মতো কোনো .py ফাইল পাওয়া যায়নি।")
        return

    log_path = os.path.join(bot_dir, "host.log")
    log_file = open(log_path, "ab")
    proc = subprocess.Popen(
        [sys.executable, entry_script],
        cwd=os.path.dirname(entry_script),
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )

    hosted_processes[bot_id] = {
        "id": bot_id,
        "name": safe_name,
        "dir": bot_dir,
        "entry": entry_script,
        "proc": proc,
        "log_file": log_file,
        "log_path": log_path,
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    bot.send_message(
        chat_id,
        f"🚀 বট হোস্ট সফল!\n"
        f"• ID: {bot_id}\n"
        f"• ফাইল: {safe_name}\n"
        f"• Entry: {os.path.basename(entry_script)}\n"
        f"• PID: {proc.pid}",
        reply_markup=build_main_reply_keyboard(),
    )


def build_hosted_bots_summary() -> tuple:
    if not hosted_processes:
        return "ℹ️ বর্তমানে কোনো হোস্টেড বট নেই।", None

    lines = ["📋 CS_BD হোস্টেড বটসমূহ:"]
    markup = types.InlineKeyboardMarkup(row_width=2)
    for bot_id, info in list(hosted_processes.items()):
        proc = info["proc"]
        running = proc.poll() is None
        status = "🟢 Running" if running else f"🔴 Stopped (code {proc.returncode})"
        lines.append(f"• {info['name']} [{bot_id}] — PID {proc.pid} ({status})")
        markup.add(
            types.InlineKeyboardButton(f"📜 Log: {bot_id[-5:]}", callback_data=f"bot_log:{bot_id}"),
            types.InlineKeyboardButton(f"⏹️ Stop: {bot_id[-5:]}", callback_data=f"bot_stop:{bot_id}"),
        )
    return "\n".join(lines), markup


# ================= সাধারণ হেল্পার =================
def get_speed_mode(admin_id: int) -> str:
    mode = admin_speed_modes.get(admin_id, DEFAULT_SPEED_MODE)
    return mode if mode in SPEED_MODES else DEFAULT_SPEED_MODE


def get_session_lock(session_key: str) -> threading.Lock:
    with session_locks_guard:
        if session_key not in session_locks:
            session_locks[session_key] = threading.Lock()
        return session_locks[session_key]


def record_link(admin_id: int, link: str):
    pending_links[admin_id] = link
    links = saved_links.setdefault(admin_id, [])
    if link not in links:
        links.append(link)


def stop_reaction_loop(admin_id: int) -> bool:
    task = reaction_loop_tasks.pop(admin_id, None)
    if not task:
        return False
    task["stop_event"].set()
    return True


def stop_view_patrol(admin_id: int) -> bool:
    task = view_patrol_tasks.pop(admin_id, None)
    if not task:
        return False
    task["stop_event"].set()
    return True


def stop_all_background_loops(admin_id: int) -> int:
    stopped = 0
    if stop_auto_chat(admin_id):
        stopped += 1
    if stop_reaction_loop(admin_id):
        stopped += 1
    if stop_view_patrol(admin_id):
        stopped += 1
    return stopped


def clear_all_links(admin_id: int) -> int:
    stopped = stop_all_background_loops(admin_id)
    auto_chat_tasks.pop(admin_id, None)

    count = len(saved_links.get(admin_id, []))
    if count == 0 and admin_id in pending_links:
        count = 1
    saved_links.pop(admin_id, None)
    pending_links.pop(admin_id, None)

    state = login_states.get(admin_id)
    if state and state.get("step") in (
        "single_auto_target",
        "single_auto_payload",
        "multi_auto_target",
        "multi_auto_payload",
        "awaiting_auto_chat_payload",
        "awaiting_target_check",
    ):
        login_states.pop(admin_id, None)

    return count if count > 0 else (1 if stopped else 0)


def push_status_to_firebase(payload: dict):
    if not FIREBASE_DB_URL:
        return
    try:
        url = f"{FIREBASE_DB_URL.rstrip('/')}/cs_bd_ban_status.json"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="PUT",
        )
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception:
        pass


def normalize_phone(phone: str):
    cleaned = re.sub(r"[^\d+]", "", phone.strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if not cleaned.startswith("+") and cleaned.isdigit():
        cleaned = "+" + cleaned
    if re.fullmatch(r"\+\d{8,15}", cleaned):
        return cleaned
    return None


def _get_session_auth_signature(session_file: str):
    try:
        conn = sqlite3.connect(session_file, timeout=5)
        cur = conn.cursor()
        cur.execute("SELECT auth_key FROM sessions LIMIT 1")
        row = cur.fetchone()
        conn.close()
        if row and row[0]:
            auth_bytes = row[0] if isinstance(row[0], (bytes, bytearray)) else str(row[0]).encode()
            return "auth:" + hashlib.sha256(auth_bytes).hexdigest()
    except Exception:
        pass

    try:
        with open(session_file, "rb") as f:
            return "file:" + hashlib.sha256(f.read()).hexdigest()
    except Exception:
        return None


def cleanup_session_files(session_base_path: str):
    abs_base = os.path.abspath(session_base_path)
    client = persistent_clients.pop(abs_base, None)
    session_cooldowns.pop(abs_base, None)
    dead_sessions.discard(abs_base)
    for k in [k for k in entity_cache if k[0] == abs_base]:
        entity_cache.pop(k, None)
    for k in [k for k in discussion_cache if k[0] == abs_base]:
        discussion_cache.pop(k, None)
    if client:
        try:
            asyncio.run_coroutine_threadsafe(safe_disconnect(client), loop)
        except Exception:
            pass
    for ext in (".session", ".session-journal", ".session-shm", ".session-wal"):
        target = session_base_path + ext
        if os.path.exists(target):
            try:
                os.remove(target)
            except OSError:
                pass


def deduplicate_session_files() -> list:
    search_dirs = {os.path.abspath(SESSIONS_DIR), os.path.abspath(".")}
    session_files = []
    seen_abs = set()
    for d in search_dirs:
        for f in glob.glob(os.path.join(d, "*.session")):
            af = os.path.abspath(f)
            if af not in seen_abs and os.path.isfile(af):
                seen_abs.add(af)
                session_files.append(af)

    session_files.sort()
    seen_signatures = set()
    unique_bases = []

    for sf in session_files:
        base = os.path.splitext(sf)[0]
        if os.path.getsize(sf) == 0:
            cleanup_session_files(base)
            continue

        sig = _get_session_auth_signature(sf)
        if sig and sig in seen_signatures:
            cleanup_session_files(base)
            continue

        if sig:
            seen_signatures.add(sig)
        unique_bases.append(base)

    return unique_bases


def get_session_paths():
    if AUTO_LOAD_SESSIONS:
        return deduplicate_session_files()
    return [os.path.abspath(os.path.join(SESSIONS_DIR, name)) for name in MANUAL_SESSION_NAMES]


def get_next_session_path():
    existing_paths = set(get_session_paths())
    idx = 1
    while True:
        candidate = os.path.abspath(os.path.join(SESSIONS_DIR, f"CS_BD_acc_{idx}"))
        if candidate not in existing_paths and not os.path.exists(candidate + ".session"):
            return candidate
        idx += 1


async def safe_disconnect(client: TelegramClient):
    if not client:
        return
    try:
        if client.is_connected():
            await client.disconnect()
    except Exception:
        pass
    await asyncio.sleep(0.05)


async def get_persistent_client(s_path: str, force_reconnect: bool = False) -> TelegramClient:
    abs_base = os.path.abspath(s_path)
    if force_reconnect:
        old = persistent_clients.pop(abs_base, None)
        if old:
            await safe_disconnect(old)

    client = persistent_clients.get(abs_base)
    if client is None:
        client = TelegramClient(
            abs_base,
            API_ID,
            API_HASH,
            timeout=15,
            connection_retries=2,
            sequential_updates=True,
        )
        persistent_clients[abs_base] = client
    if not client.is_connected():
        await client.connect()
    return client


async def close_all_persistent_clients():
    items = list(persistent_clients.items())
    persistent_clients.clear()
    for _, client in items:
        await safe_disconnect(client)


def run_async(coro, timeout=600):
    loop_ready.wait(timeout=10)
    return asyncio.run_coroutine_threadsafe(coro, loop).result(timeout=timeout)


def start_worker_thread(coro, chat_id, timeout=600):
    def runner():
        try:
            run_async(coro, timeout=timeout)
        except Exception as e:
            err_msg = str(e)
            if "database is locked" in err_msg.lower():
                safe_text = "⚠️ সেশন ডাটাবেস ব্যস্ত ছিল, আবার চেষ্টা করুন।"
            else:
                safe_text = f"❌ থ্রেড এরর: {err_msg[:300]}"
            try:
                bot.send_message(chat_id, safe_text)
            except Exception:
                pass

    threading.Thread(target=runner, daemon=True).start()


def parse_tg_link(link: str):
    link = link.strip()
    m_priv = re.match(r"^https?://t\.me/c/(\d+)/(\d+)", link)
    if m_priv:
        return int("-100" + m_priv.group(1)), int(m_priv.group(2))

    m_pub = re.match(r"^https?://t\.me/([^/]+)/(\d+)", link)
    if m_pub:
        return m_pub.group(1), int(m_pub.group(2))

    m_chat = re.match(r"^https?://t\.me/([^/]+)", link)
    if m_chat:
        return m_chat.group(1), None

    if link.startswith("@") and len(link) > 1:
        return link[1:], None

    if link.isdigit() or (link.startswith("-100") and link[1:].isdigit()):
        return int(link), None

    return None, None


def download_telegram_media(message) -> dict:
    caption = (message.caption or "").strip()
    ts = int(time.time() * 1000)

    if message.content_type == "photo" and message.photo:
        file_info = bot.get_file(message.photo[-1].file_id)
        data = bot.download_file(file_info.file_path)
        ext = os.path.splitext(file_info.file_path)[1] or ".jpg"
        path = os.path.join(MEDIA_CACHE_DIR, f"photo_{ts}{ext}")
        with open(path, "wb") as f:
            f.write(data)
        return {"type": "photo", "file_path": path, "caption": caption, "label": f"📷 ছবি ({os.path.basename(path)})"}

    if message.content_type == "video" and message.video:
        file_info = bot.get_file(message.video.file_id)
        data = bot.download_file(file_info.file_path)
        orig_name = message.video.file_name or f"video_{ts}.mp4"
        safe_name = re.sub(r"[^\w.\-]", "_", orig_name)
        path = os.path.join(MEDIA_CACHE_DIR, f"{ts}_{safe_name}")
        with open(path, "wb") as f:
            f.write(data)
        return {"type": "video", "file_path": path, "caption": caption, "label": f"🎥 ভিডিও ({safe_name})"}

    if message.content_type == "document" and message.document:
        file_info = bot.get_file(message.document.file_id)
        data = bot.download_file(file_info.file_path)
        orig_name = message.document.file_name or f"file_{ts}.bin"
        safe_name = re.sub(r"[^\w.\-]", "_", orig_name)
        path = os.path.join(MEDIA_CACHE_DIR, f"{ts}_{safe_name}")
        with open(path, "wb") as f:
            f.write(data)
        return {"type": "document", "file_path": path, "caption": caption, "label": f"📎 ফাইল ({safe_name})"}

    text = (message.text or "").strip()
    return {"type": "text", "text": text, "caption": "", "label": f"✍️ {text}"}


def build_speed_markup(prefix: str = "set_speed"):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🐢 কম (Low)", callback_data=f"{prefix}:low"),
        types.InlineKeyboardButton("🚶 মিডিয়াম (Medium)", callback_data=f"{prefix}:medium"),
        types.InlineKeyboardButton("🏃 হাফ (Half)", callback_data=f"{prefix}:half"),
        types.InlineKeyboardButton("⚡ ফুল (Full)", callback_data=f"{prefix}:full"),
    )
    return markup


def build_main_reply_keyboard():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        types.KeyboardButton("➕ অ্যাকাউন্ট লগইন"),
        types.KeyboardButton("📂 অ্যাকাউন্ট লিস্ট"),
        types.KeyboardButton("💬 Auto Chat (1 Link)"),
        types.KeyboardButton("💬 Auto Chat (3 Links)"),
        types.KeyboardButton("🎚️ স্পিড মোড"),
        types.KeyboardButton("🔧 অটো-ফিক্স রেস্ট্রিকশন"),
        types.KeyboardButton("📦 বট হোস্ট (Upload)"),
        types.KeyboardButton("📋 হোস্টেড বট লিস্ট"),
        types.KeyboardButton("📊 রিপোর্ট চেক"),
        types.KeyboardButton("⏹️ Stop"),
        types.KeyboardButton("🗑️ লিংক অল ডিলিট"),
        types.KeyboardButton("👁️ View"),
        types.KeyboardButton("🚩 Report"),
        types.KeyboardButton("🔥 Simple Like"),
        types.KeyboardButton("✨ Rare Like"),
        types.KeyboardButton("🌀 Chaos Auto React"),
        types.KeyboardButton("🚫 ব্যান অল"),
        types.KeyboardButton("🔍 লিংক/আইডি চেক"),
        types.KeyboardButton("❌ বাতিল"),
    )
    return kb


def build_emoji_picker_markup(emoji_list, prefix):
    markup = types.InlineKeyboardMarkup(row_width=5)
    buttons = [
        types.InlineKeyboardButton(emoji, callback_data=f"{prefix}:{idx}")
        for idx, emoji in enumerate(emoji_list)
    ]
    markup.add(*buttons)
    markup.add(types.InlineKeyboardButton("⬅️ ফিরে যান", callback_data="back_to_actions"))
    return markup


def build_link_action_markup():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("💬 Auto Chat (1 Link)", callback_data="act_auto_chat"),
        types.InlineKeyboardButton("💬 Auto Chat (3 Links)", callback_data="act_auto_chat_3"),
        types.InlineKeyboardButton("🎚️ স্পিড মোড", callback_data="open_speed_menu"),
        types.InlineKeyboardButton("🔧 অটো-ফিক্স", callback_data="act_autofix"),
        types.InlineKeyboardButton("📊 রিপোর্ট চেক", callback_data="act_report_check"),
        types.InlineKeyboardButton("⏹️ Stop All", callback_data="act_stop_auto_chat"),
        types.InlineKeyboardButton("🗑️ লিংক অল ডিলিট", callback_data="act_clear_all_links"),
        types.InlineKeyboardButton("👁️ View / Patrol", callback_data="act_view"),
        types.InlineKeyboardButton("🚩 Report (50-60x)", callback_data="act_report"),
        types.InlineKeyboardButton("🔥 Simple Like", callback_data="open_simple_emojis"),
        types.InlineKeyboardButton("✨ Rare Like", callback_data="open_rare_emojis"),
        types.InlineKeyboardButton("🌀 Chaos Auto React (ULTRA)", callback_data="act_chaos_react"),
        types.InlineKeyboardButton("🔍 রিফ্রেশ / ব্যান চেক", callback_data="act_check_target"),
    )
    return markup


# ================= অটো-ফিক্স রেস্ট্রিকশন / লিমিট =================
async def _try_auto_fix_session_for_peer(client: TelegramClient, abs_base: str, peer):
    for k in [k for k in discussion_cache if k[0] == abs_base]:
        discussion_cache.pop(k, None)
    for k in [k for k in entity_cache if k[0] == abs_base]:
        entity_cache.pop(k, None)
    try:
        await client.get_dialogs(limit=10)
    except Exception:
        pass
    try:
        entity = await client.get_entity(peer)
        if isinstance(entity, (tl_types.Channel, tl_types.Chat)):
            await client(functions.channels.JoinChannelRequest(entity))
    except Exception:
        pass


async def auto_fix_all_sessions_restrictions(chat_id: int, target_link: str = None):
    sessions = get_session_paths()
    if not sessions:
        bot.send_message(chat_id, "⚠️ কোনো .session ফাইল নেই।")
        return

    peer, _ = parse_tg_link(target_link) if target_link else (None, None)
    now = time.time()
    fixed_count = 0
    dead_count = 0
    cooldown_cleared = 0

    for s_path in sessions:
        abs_base = os.path.abspath(s_path)
        if abs_base in session_cooldowns and session_cooldowns[abs_base] > now:
            session_cooldowns.pop(abs_base, None)
            cooldown_cleared += 1

        lock = get_session_lock(abs_base)
        got = await asyncio.to_thread(lock.acquire, True, 15)
        if not got:
            continue

        try:
            client = await get_persistent_client(abs_base, force_reconnect=True)
            if not await client.is_user_authorized():
                dead_sessions.add(abs_base)
                dead_count += 1
                continue
            dead_sessions.discard(abs_base)
            await client.get_me()
            if peer is not None:
                await _try_auto_fix_session_for_peer(client, abs_base, peer)
            fixed_count += 1
        except (UserDeactivatedBanError, AuthKeyUnregisteredError):
            dead_sessions.add(abs_base)
            dead_count += 1
        except Exception:
            persistent_clients.pop(abs_base, None)
        finally:
            lock.release()

    bot.send_message(
        chat_id,
        f"🔧 অটো-ফিক্স সম্পন্ন!\n"
        f"• সচল ও রিসেট: {fixed_count}/{len(sessions)} টি\n"
        f"• কুলডাউন ক্লিয়ার: {cooldown_cleared} টি\n"
        f"• স্থায়ী ব্যান/রিভোকড: {dead_count} টি",
        reply_markup=build_main_reply_keyboard(),
    )


# ================= Preempt / Force Auto Chat =================
def stop_auto_chat(admin_id: int) -> bool:
    tasks = auto_chat_tasks.pop(admin_id, None)
    if not tasks:
        return False
    for t in tasks:
        t["stop_event"].set()
    return True


async def _resolve_discussion_target(client: TelegramClient, session_key: str, peer, msg_id):
    cache_key = (session_key, str(peer), msg_id)
    if cache_key in discussion_cache:
        return discussion_cache[cache_key]

    entity = await _get_cached_entity(client, session_key, peer)
    if not msg_id:
        result = (entity, None)
        discussion_cache[cache_key] = result
        return result

    try:
        disc = await client(functions.messages.GetDiscussionMessageRequest(peer=entity, msg_id=msg_id))
        if disc and disc.messages:
            disc_msg = disc.messages[0]
            disc_peer_id = getattr(disc_msg.peer_id, "channel_id", None) or getattr(disc_msg.peer_id, "chat_id", None)
            if disc_peer_id:
                target_id = int("-100" + str(disc_peer_id)) if getattr(disc_msg.peer_id, "channel_id", None) else disc_peer_id
                disc_entity = await _get_cached_entity(client, session_key, target_id)
                result = (disc_entity, disc_msg.id)
                discussion_cache[cache_key] = result
                return result
    except Exception:
        pass

    result = (entity, msg_id)
    discussion_cache[cache_key] = result
    return result


async def _get_cached_entity(client: TelegramClient, abs_base: str, peer):
    key = (abs_base, str(peer))
    ent = entity_cache.get(key)
    if ent is not None:
        return ent
    ent = await client.get_entity(peer)
    entity_cache[key] = ent
    return ent


async def _send_payload_once(client, target_entity, reply_to_id, payload: dict):
    p_type = payload.get("type", "text")
    if p_type == "text":
        txt = payload.get("text", "")
        if reply_to_id:
            return await client.send_message(target_entity, txt, reply_to=reply_to_id)
        return await client.send_message(target_entity, txt)

    file_path = payload.get("file_path")
    caption = payload.get("caption", "")
    if not file_path or not os.path.exists(file_path):
        raise FileNotFoundError("MISSING_FILE")
    force_doc = p_type == "document"
    if reply_to_id:
        return await client.send_file(target_entity, file_path, caption=caption or None, reply_to=reply_to_id, force_document=force_doc)
    return await client.send_file(target_entity, file_path, caption=caption or None, force_document=force_doc)


async def _send_burst_from_session(s_path: str, peer, msg_id, payload: dict, count: int, stop_event: threading.Event):
    abs_base = os.path.abspath(s_path)
    if abs_base in dead_sessions:
        return 0, 0, "DEAD"
    if session_cooldowns.get(abs_base, 0) > time.time():
        return 0, 0, "COOLDOWN"

    lock = get_session_lock(abs_base)
    acquired = await asyncio.to_thread(lock.acquire, True, 5)
    if not acquired:
        return 0, 0, "BUSY"

    sent = 0
    max_flood = 0
    last_err = None
    try:
        client = await get_persistent_client(abs_base)
        if not await client.is_user_authorized():
            dead_sessions.add(abs_base)
            return 0, 0, "UNAUTH"

        target_entity, reply_to_id = await _resolve_discussion_target(client, abs_base, peer, msg_id)
        coros = [_send_payload_once(client, target_entity, reply_to_id, payload) for _ in range(count) if not stop_event.is_set()]

        if coros:
            results = await asyncio.gather(*coros, return_exceptions=True)
            needs_autofix = False
            for r in results:
                if isinstance(r, FloodWaitError):
                    max_flood = max(max_flood, r.seconds)
                    session_cooldowns[abs_base] = time.time() + min(r.seconds, 20)
                elif isinstance(r, (ChatWriteForbiddenError, UserBannedInChannelError, ChannelPrivateError, PeerFloodError)):
                    needs_autofix = True
                    last_err = type(r).__name__
                elif isinstance(r, (UserDeactivatedBanError, AuthKeyUnregisteredError)):
                    dead_sessions.add(abs_base)
                    last_err = type(r).__name__
                elif isinstance(r, Exception):
                    last_err = str(r)
                else:
                    sent += 1

            if needs_autofix and not stop_event.is_set():
                client = await get_persistent_client(abs_base, force_reconnect=True)
                await _try_auto_fix_session_for_peer(client, abs_base, peer)
                target_entity, reply_to_id = await _resolve_discussion_target(client, abs_base, peer, msg_id)
                try:
                    await _send_payload_once(client, target_entity, reply_to_id, payload)
                    sent += 1
                    last_err = None
                except FloodWaitError as fw:
                    max_flood = max(max_flood, fw.seconds)
                    session_cooldowns[abs_base] = time.time() + min(fw.seconds, 25)
                except Exception:
                    session_cooldowns[abs_base] = time.time() + 12

    except FloodWaitError as fw:
        max_flood = max(max_flood, fw.seconds)
        session_cooldowns[abs_base] = time.time() + min(fw.seconds, 20)
    except (UserDeactivatedBanError, AuthKeyUnregisteredError):
        dead_sessions.add(abs_base)
        last_err = "DEAD"
    except Exception as e:
        last_err = str(e)
        persistent_clients.pop(abs_base, None)
    finally:
        lock.release()

    return sent, max_flood, last_err


async def _broadcast_burst_all_sessions(sessions, peer, msg_id, payload: dict, speed_cfg: dict, stop_event: threading.Event):
    is_media = payload.get("type", "text") != "text"
    target_burst = speed_cfg["media_burst"] if is_media else speed_cfg["burst"]
    per_session_burst = max(1, (target_burst + len(sessions) - 1) // len(sessions))

    results = await asyncio.gather(
        *[_send_burst_from_session(s_path, peer, msg_id, payload, per_session_burst, stop_event) for s_path in sessions],
        return_exceptions=True,
    )
    total_sent = 0
    max_flood = 0
    last_err = None
    for res in results:
        if isinstance(res, tuple):
            s, fl, err = res
            total_sent += s
            max_flood = max(max_flood, fl)
            if err and err not in ("BUSY", "UNAUTH", "DEAD", "COOLDOWN"):
                last_err = err
    return total_sent, max_flood, last_err


def start_multi_auto_chat_loops(admin_id: int, chat_id: int, targets_and_payloads, speed_mode: str = None):
    preempted = stop_auto_chat(admin_id)
    discussion_cache.clear()
    entity_cache.clear()
    session_cooldowns.clear()

    mode_key = speed_mode if speed_mode in SPEED_MODES else get_speed_mode(admin_id)
    admin_speed_modes[admin_id] = mode_key
    speed_cfg = SPEED_MODES[mode_key]

    sessions = get_session_paths()
    if not sessions:
        bot.send_message(chat_id, "⚠️ কোনো .session ফাইল নেই। আগে অ্যাকাউন্ট লগইন করুন।")
        return

    task_list = []
    auto_chat_tasks[admin_id] = task_list

    session_names = ", ".join(f"{os.path.basename(p)}.session" for p in sessions)
    mode_label = "১ লিংক মোড" if len(targets_and_payloads) == 1 else f"{len(targets_and_payloads)} লিংক মোড"
    summary_lines = [
        ("⚡ আগের কাজ অফ করে নতুন Auto Chat শুরু হয়েছে!" if preempted else "⚡ নতুন Auto Chat শুরু হয়েছে!"),
        f"• মোড: {mode_label} | স্পিড: {speed_cfg['label']} (delay {speed_cfg['delay']}s)",
        f"• ইউনিক অ্যাকাউন্ট ({len(sessions)} টি): {session_names}",
    ]
    for i, (t_link, p_data) in enumerate(targets_and_payloads, start=1):
        record_link(admin_id, t_link)
        cap_txt = f" | ক্যাপশন: {p_data.get('caption')}" if p_data.get("caption") else ""
        summary_lines.append(f"• টার্গেট {i}: {t_link} → {p_data.get('label', 'payload')}{cap_txt}")
    bot.send_message(chat_id, "\n".join(summary_lines), reply_markup=build_main_reply_keyboard())

    for idx, (target_link, payload) in enumerate(targets_and_payloads, start=1):
        peer, msg_id = parse_tg_link(target_link)
        if peer is None:
            continue
        stop_event = threading.Event()
        task_info = {"stop_event": stop_event, "target": target_link, "payload": payload, "speed_mode": mode_key, "sent": 0, "index": idx}
        task_list.append(task_info)

        def make_worker(t_info, p, m_id, p_data, t_link, t_num, cfg):
            def worker():
                sent_count = 0
                consecutive_errors = 0
                while not t_info["stop_event"].is_set():
                    current_sessions = get_session_paths()
                    if not current_sessions:
                        break
                    try:
                        sent_now, max_flood, last_err = run_async(
                            _broadcast_burst_all_sessions(current_sessions, p, m_id, p_data, cfg, t_info["stop_event"]),
                            timeout=240,
                        )
                    except Exception as e:
                        sent_now, max_flood, last_err = 0, 0, str(e)

                    if sent_now > 0:
                        sent_count += sent_now
                        t_info["sent"] = sent_count
                        consecutive_errors = 0
                    elif max_flood > 0:
                        t_info["stop_event"].wait(min(max_flood, 15))
                        continue
                    elif last_err:
                        consecutive_errors += 1
                        if consecutive_errors >= 8:
                            bot.send_message(chat_id, f"⚠️ টার্গেট {t_num} ({t_link}) থেমেছে: {last_err}")
                            break
                    if cfg["delay"] > 0:
                        t_info["stop_event"].wait(cfg["delay"])
                bot.send_message(chat_id, f"⏹️ টার্গেট {t_num} বন্ধ হয়েছে ({t_link}) — মোট পাঠানো: {sent_count} টি")
            return worker

        th = threading.Thread(target=make_worker(task_info, peer, msg_id, payload, target_link, idx, speed_cfg), daemon=True)
        task_info["thread"] = th
        th.start()


# ================= ব্যান অল ও টার্গেট চেক =================
async def check_all_accounts_ban_status(chat_id: int):
    sessions = get_session_paths()
    if not sessions:
        bot.send_message(chat_id, "⚠️ কোনো .session ফাইল পাওয়া যায়নি।")
        return

    banned_list, active_list = [], []
    for s_path in sessions:
        s_name = os.path.basename(s_path)
        abs_base = os.path.abspath(s_path)
        lock = get_session_lock(abs_base)
        with lock:
            client = TelegramClient(s_path, API_ID, API_HASH, timeout=20, connection_retries=2)
            try:
                await client.connect()
                if not await client.is_user_authorized():
                    dead_sessions.add(abs_base)
                    banned_list.append(f"{s_name}.session (সেশন বাতিল / ব্যান)")
                    continue
                me = await client.get_me()
                if not me or getattr(me, "deleted", False):
                    dead_sessions.add(abs_base)
                    banned_list.append(f"{s_name}.session (Deleted / Banned)")
                else:
                    dead_sessions.discard(abs_base)
                    phone_str = f"+{me.phone}" if getattr(me, "phone", None) else "N/A"
                    active_list.append(f"{s_name}.session — {me.first_name} ({phone_str})")
            except (UserDeactivatedBanError, UserDeactivatedError):
                dead_sessions.add(abs_base)
                banned_list.append(f"{s_name}.session (Account Banned)")
            except AuthKeyUnregisteredError:
                dead_sessions.add(abs_base)
                banned_list.append(f"{s_name}.session (Session Revoked / Banned)")
            except Exception as e:
                active_list.append(f"{s_name}.session (সতর্কতা: {e})")
            finally:
                await safe_disconnect(client)
        await asyncio.sleep(0.2)

    push_status_to_firebase({
        "updated_at": int(time.time()),
        "total": len(sessions),
        "red_limit_banned": len(banned_list),
        "blue_limit_active": len(active_list),
        "banned_accounts": banned_list,
        "active_accounts": active_list,
    })

    lines = [
        "📊 CS_BD অ্যাকাউন্ট রিফ্রেশ ও ব্যান রিপোর্ট",
        f"• মোট ইউনিক অ্যাকাউন্ট: {len(sessions)} টি",
        f"• 🔴 Red Limit (ব্যান): {len(banned_list)} টি",
        f"• 🔵 Blue Limit (সচল): {len(active_list)} টি\n",
    ]
    if banned_list:
        lines.append("🚨 ব্যান হওয়া অ্যাকাউন্ট:")
        lines.extend(f"  └ ❌ {x}" for x in banned_list)
    if active_list:
        lines.append("✅ সচল অ্যাকাউন্ট:")
        lines.extend(f"  └ 🔵 {x}" for x in active_list)
    bot.send_message(chat_id, "\n".join(lines), reply_markup=build_main_reply_keyboard())


async def check_target_link_or_id(target_input: str, chat_id: int):
    sessions = get_session_paths()
    if not sessions:
        bot.send_message(chat_id, "⚠️ কোনো সচল .session নেই।")
        return
    peer, _ = parse_tg_link(target_input)
    if peer is None:
        bot.send_message(chat_id, "❌ সঠিক লিংক/আইডি দিন।")
        return
    for s_path in sessions:
        lock = get_session_lock(os.path.abspath(s_path))
        with lock:
            client = TelegramClient(s_path, API_ID, API_HASH, timeout=20, connection_retries=2)
            try:
                await client.connect()
                if not await client.is_user_authorized():
                    continue
                entity = await client.get_entity(peer)
                title = getattr(entity, "title", None) or getattr(entity, "first_name", "Unknown")
                username = getattr(entity, "username", None)
                is_deleted = getattr(entity, "deleted", False)
                if is_deleted:
                    bot.send_message(chat_id, f"🔴 ব্যান/ডিলিট: {target_input}")
                else:
                    bot.send_message(chat_id, f"🔄 নাম: {title} | @{username or 'নেই'} | ID: {entity.id}")
                return
            except Exception:
                continue
            finally:
                await safe_disconnect(client)


# ================= রিয়েল OTP লগইন =================
async def send_real_otp(chat_id: int, admin_id: int, raw_phone: str):
    phone = normalize_phone(raw_phone)
    if not phone:
        login_states.pop(admin_id, None)
        bot.send_message(chat_id, "❌ ভুল ফোন নম্বর!")
        return
    session_path = get_next_session_path()
    session_name = os.path.basename(session_path)
    lock = get_session_lock(os.path.abspath(session_path))
    with lock:
        client = TelegramClient(session_path, API_ID, API_HASH, timeout=20, connection_retries=2)
        try:
            await client.connect()
            sent = await client.send_code_request(phone)
            login_states[admin_id] = {
                "step": "awaiting_code",
                "session_name": session_name,
                "session_path": session_path,
                "phone": phone,
                "phone_code_hash": sent.phone_code_hash,
                "client": client,
            }
            bot.send_message(chat_id, f"📲 {phone} নম্বরে OTP পাঠানো হয়েছে! কোড পাঠান:")
        except Exception as e:
            await safe_disconnect(client)
            cleanup_session_files(session_path)
            login_states.pop(admin_id, None)
            bot.send_message(chat_id, f"❌ OTP এরর: {e}")


async def verify_real_otp(chat_id: int, admin_id: int, code_text: str):
    state = login_states.get(admin_id)
    if not state:
        return
    client, phone, phone_code_hash, session_name, session_path = (
        state["client"], state["phone"], state["phone_code_hash"], state["session_name"], state["session_path"]
    )
    clean_code = re.sub(r"\D", "", code_text)
    lock = get_session_lock(os.path.abspath(session_path))
    with lock:
        try:
            await client.sign_in(phone=phone, code=clean_code, phone_code_hash=phone_code_hash)
            me = await client.get_me()
            await safe_disconnect(client)
            login_states.pop(admin_id, None)
            deduplicate_session_files()
            bot.send_message(chat_id, f"🎉 যুক্ত হয়েছে: {me.first_name} ({session_name}.session)")
        except SessionPasswordNeededError:
            state["step"] = "awaiting_2fa"
            bot.send_message(chat_id, "🔐 2FA পাসওয়ার্ড পাঠান:")
        except Exception as e:
            await safe_disconnect(client)
            cleanup_session_files(session_path)
            login_states.pop(admin_id, None)
            bot.send_message(chat_id, f"❌ ভেরিফাই এরর: {e}")


async def verify_2fa_password(chat_id: int, admin_id: int, password: str):
    state = login_states.get(admin_id)
    if not state:
        return
    client, session_name, session_path = state["client"], state["session_name"], state["session_path"]
    lock = get_session_lock(os.path.abspath(session_path))
    with lock:
        try:
            await client.sign_in(password=password.strip())
            me = await client.get_me()
            await safe_disconnect(client)
            login_states.pop(admin_id, None)
            deduplicate_session_files()
            bot.send_message(chat_id, f"🎉 2FA সহ যুক্ত: {me.first_name} ({session_name}.session)")
        except Exception as e:
            await safe_disconnect(client)
            cleanup_session_files(session_path)
            login_states.pop(admin_id, None)
            bot.send_message(chat_id, f"❌ 2FA এরর: {e}")


async def cancel_login_flow(admin_id: int):
    state = login_states.pop(admin_id, None)
    if not state:
        return
    await safe_disconnect(state.get("client"))
    if state.get("session_path"):
        cleanup_session_files(state["session_path"])


# ================= ভিউ (পোস্ট + চ্যানেল পেট্রোল) / লাইক / চায়স লুপ / রিপোর্ট =================
async def _fetch_channel_post_ids(client: TelegramClient, entity, limit: int = 12) -> list:
    ids = []
    try:
        async for msg in client.iter_messages(entity, limit=limit):
            if getattr(msg, "id", None) and not isinstance(msg, tl_types.MessageService):
                ids.append(msg.id)
    except Exception:
        pass
    return ids


async def _view_ids_once_all_sessions(sessions, peer, msg_ids: list) -> int:
    if not msg_ids:
        return 0
    success = 0
    for s_path in sessions:
        abs_base = os.path.abspath(s_path)
        if abs_base in dead_sessions:
            continue
        lock = get_session_lock(abs_base)
        got = await asyncio.to_thread(lock.acquire, True, 8)
        if not got:
            continue
        try:
            client = await get_persistent_client(abs_base)
            if not await client.is_user_authorized():
                dead_sessions.add(abs_base)
                continue
            entity = await _get_cached_entity(client, abs_base, peer)
            await client(functions.messages.GetMessagesViewsRequest(peer=entity, id=msg_ids, increment=True))
            success += 1
        except (UserDeactivatedBanError, AuthKeyUnregisteredError):
            dead_sessions.add(abs_base)
        except FloodWaitError as fw:
            session_cooldowns[abs_base] = time.time() + min(fw.seconds, 15)
        except Exception:
            persistent_clients.pop(abs_base, None)
        finally:
            lock.release()
    return success


async def do_view_action(link: str, chat_id: int, admin_id: int = ADMIN_ID):
    sessions = get_session_paths()
    peer, msg_id = parse_tg_link(link)
    if not sessions or not peer:
        bot.send_message(chat_id, "❌ লিংক বা সেশন সঠিক নয়।")
        return

    if msg_id:
        success = await _view_ids_once_all_sessions(sessions, peer, [msg_id])
        bot.send_message(chat_id, f"👁️ পোস্ট ভিউ সম্পন্ন: {success}/{len(sessions)}")
        return

    stop_view_patrol(admin_id)
    stop_event = threading.Event()
    task_info = {"stop_event": stop_event, "link": link, "cycles": 0}
    view_patrol_tasks[admin_id] = task_info
    bot.send_message(
        chat_id,
        f"🔁 চ্যানেল View Patrol শুরু হয়েছে!\n"
        f"• চ্যানেল: {link}\n"
        f"• পোস্টগুলো ঘুরে ঘুরে অটোমেটিক চেক হবে। বন্ধ করতে ⏹️ Stop চাপুন।",
        reply_markup=build_main_reply_keyboard(),
    )

    def patrol_worker():
        cycles = 0
        while not stop_event.is_set():
            current_sessions = get_session_paths()
            if not current_sessions:
                break
            post_ids = []
            for s_path in current_sessions:
                abs_base = os.path.abspath(s_path)
                if abs_base in dead_sessions:
                    continue
                lock = get_session_lock(abs_base)
                if not lock.acquire(timeout=5):
                    continue
                try:
                    client = run_async(get_persistent_client(abs_base), timeout=30)
                    if run_async(client.is_user_authorized(), timeout=15):
                        entity = run_async(_get_cached_entity(client, abs_base, peer), timeout=20)
                        post_ids = run_async(_fetch_channel_post_ids(client, entity, limit=12), timeout=30)
                        if post_ids:
                            break
                except Exception:
                    pass
                finally:
                    lock.release()

            if post_ids:
                for pid in post_ids:
                    if stop_event.is_set():
                        break
                    try:
                        run_async(_view_ids_once_all_sessions(current_sessions, peer, [pid]), timeout=45)
                    except Exception:
                        pass
                    stop_event.wait(0.2)
                cycles += 1
                task_info["cycles"] = cycles
            else:
                stop_event.wait(2.0)

        view_patrol_tasks.pop(admin_id, None)
        bot.send_message(chat_id, f"⏹️ চ্যানেল View Patrol বন্ধ হয়েছে ({link}) — মোট রাউন্ড: {cycles}")

    th = threading.Thread(target=patrol_worker, daemon=True)
    task_info["thread"] = th
    th.start()


async def _send_reaction_single_session(s_path: str, peer, msg_id: int, emoji: str) -> bool:
    abs_base = os.path.abspath(s_path)
    if abs_base in dead_sessions:
        return False
    if session_cooldowns.get(abs_base, 0) > time.time():
        return False
    lock = get_session_lock(abs_base)
    got = await asyncio.to_thread(lock.acquire, True, 2)
    if not got:
        return False
    try:
        client = await get_persistent_client(abs_base)
        if not await client.is_user_authorized():
            dead_sessions.add(abs_base)
            return False
        entity = await _get_cached_entity(client, abs_base, peer)
        await client(
            functions.messages.SendReactionRequest(
                peer=entity,
                msg_id=msg_id,
                reaction=[tl_types.ReactionEmoji(emoticon=emoji)],
            )
        )
        return True
    except (UserDeactivatedBanError, AuthKeyUnregisteredError):
        dead_sessions.add(abs_base)
        return False
    except FloodWaitError as fw:
        session_cooldowns[abs_base] = time.time() + min(fw.seconds, 8)
        return False
    except Exception:
        entity_cache.pop((abs_base, str(peer)), None)
        return False
    finally:
        lock.release()


async def _send_reaction_once_all_sessions(sessions, peer, msg_id: int, emoji: str) -> int:
    results = await asyncio.gather(
        *[_send_reaction_single_session(s_path, peer, msg_id, emoji) for s_path in sessions],
        return_exceptions=True,
    )
    return sum(1 for r in results if r is True)


async def _chaos_burst_round(sessions, peer, msg_id: int, emojis_slice: list) -> int:
    coros = []
    for i, s_path in enumerate(sessions):
        emoji = emojis_slice[i % len(emojis_slice)]
        coros.append(_send_reaction_single_session(s_path, peer, msg_id, emoji))
    results = await asyncio.gather(*coros, return_exceptions=True)
    return sum(1 for r in results if r is True)


async def do_like_action(link: str, emoji: str, chat_id: int):
    sessions = get_session_paths()
    peer, msg_id = parse_tg_link(link)
    if not sessions or not peer or not msg_id:
        bot.send_message(chat_id, "❌ পোস্টের লিংক বা সেশন সঠিক নয়।")
        return
    success = await _send_reaction_once_all_sessions(sessions, peer, msg_id, emoji)
    bot.send_message(chat_id, f"{emoji} রিঅ্যাকশন সম্পন্ন: {success}/{len(sessions)}")


def start_chaos_reaction_loop(admin_id: int, chat_id: int, link: str):
    sessions = get_session_paths()
    peer, msg_id = parse_tg_link(link)
    if not sessions:
        bot.send_message(chat_id, "⚠️ কোনো .session ফাইল নেই।")
        return
    if not peer or not msg_id:
        bot.send_message(chat_id, "❌ Chaos Auto React-এর জন্য নির্দিষ্ট পোস্টের লিংক দিন (যেমন `https://t.me/channel/123`)।")
        return

    stop_reaction_loop(admin_id)
    stop_event = threading.Event()
    task_info = {"stop_event": stop_event, "link": link, "changes": 0}
    reaction_loop_tasks[admin_id] = task_info

    bot.send_message(
        chat_id,
        f"🌀 Chaos Auto React (ULTRA FAST) চালু হয়েছে!\n"
        f"• পোস্ট: {link}\n"
        f"• ইমোজি সেট: {len(CHAOS_EMOJIS)} টি আউল-ফাউল ইমোজি\n"
        f"• মোড: Parallel Burst + 0.0s Auto Rotate\n"
        f"• বন্ধ করতে ⏹️ Stop চাপুন।",
        reply_markup=build_main_reply_keyboard(),
    )

    def chaos_worker():
        idx = 0
        changes = 0
        consecutive_fails = 0
        total_emojis = len(CHAOS_EMOJIS)
        while not stop_event.is_set():
            current_sessions = get_session_paths()
            if not current_sessions:
                break
            window = max(len(current_sessions), 6)
            emojis_slice = [CHAOS_EMOJIS[(idx + k) % total_emojis] for k in range(window)]
            idx = (idx + window) % total_emojis
            try:
                ok = run_async(_chaos_burst_round(current_sessions, peer, msg_id, emojis_slice), timeout=25)
                if ok > 0:
                    changes += ok
                    task_info["changes"] = changes
                    consecutive_fails = 0
                else:
                    consecutive_fails += 1
                    if consecutive_fails >= 60:
                        bot.send_message(chat_id, f"⚠️ Chaos React থেমেছে: {link} পোস্টে রিঅ্যাকশন দেওয়া যাচ্ছে না।")
                        break
            except Exception:
                consecutive_fails += 1
                if consecutive_fails >= 60:
                    break

        reaction_loop_tasks.pop(admin_id, None)
        bot.send_message(chat_id, f"⏹️ Chaos Auto React বন্ধ হয়েছে ({link}) — মোট পরিবর্তন: {changes}")

    th = threading.Thread(target=chaos_worker, daemon=True)
    task_info["thread"] = th
    th.start()


def _build_report_text(profile_name: str, index: int) -> str:
    msg = random.choice(REPORT_MESSAGES)
    return f"[{profile_name}] {msg} [#{index}]"


async def _report_single_account(s_path: str, peer, msg_id, profile_name: str, reason_type: str):
    s_name = os.path.basename(s_path)
    abs_base = os.path.abspath(s_path)
    lock = get_session_lock(abs_base)
    target_reports = random.randint(REPORTS_MIN_PER_ACCOUNT, REPORTS_MAX_PER_ACCOUNT)
    sent_ok = 0
    note = None

    reason_map = {
        "spam": tl_types.InputReportReasonSpam(),
        "violence": tl_types.InputReportReasonViolence(),
        "porn": tl_types.InputReportReasonPornography(),
        "fake": tl_types.InputReportReasonFake(),
        "other": tl_types.InputReportReasonOther(),
    }
    reason_obj = reason_map.get(reason_type, tl_types.InputReportReasonFake())

    got = await asyncio.to_thread(lock.acquire, True, 30)
    if not got:
        return 0, f"{s_name}: LOCKED"

    client = TelegramClient(abs_base, API_ID, API_HASH, timeout=20, connection_retries=2)
    try:
        await client.connect()
        if not await client.is_user_authorized():
            return 0, f"{s_name}: UNAUTH"
        entity = await client.get_entity(peer)

        for i in range(1, target_reports + 1):
            report_txt = _build_report_text(profile_name, i)
            try:
                if msg_id:
                    await client(functions.messages.ReportRequest(peer=entity, id=[msg_id], reason=reason_obj, message=report_txt))
                else:
                    await client(functions.account.ReportPeerRequest(peer=entity, reason=reason_obj, message=report_txt))
                sent_ok += 1
            except FloodWaitError as fw:
                if fw.seconds <= 15:
                    await asyncio.sleep(fw.seconds + 0.5)
                else:
                    note = f"{s_name}: FloodWait {fw.seconds}s ({sent_ok}/{target_reports})"
                    break
            except Exception:
                pass
            await asyncio.sleep(REPORT_DELAY_SECONDS)
    except Exception as e:
        return sent_ok, f"{s_name}: {str(e)[:80]}"
    finally:
        await safe_disconnect(client)
        lock.release()

    return sent_ok, note


async def do_report_action(link: str, chat_id: int):
    sessions = get_session_paths()
    if not sessions:
        bot.send_message(chat_id, "⚠️ কোনো .session ফাইল নেই।")
        return
    peer, msg_id = parse_tg_link(link)
    if not peer:
        bot.send_message(chat_id, "❌ লিংক সঠিক নয়।")
        return

    bot.send_message(chat_id, f"🚩 {len(sessions)} টি অ্যাকাউন্ট থেকে ৫০-৬০x রিয়েল রিপোর্ট শুরু হচ্ছে...\n• টার্গেট: {link}")

    used_names = []
    coroutines = []
    for idx, s_path in enumerate(sessions):
        prof_name, reason_type = REPORT_PROFILES[idx % len(REPORT_PROFILES)]
        used_names.append(prof_name)
        coroutines.append(_report_single_account(s_path, peer, msg_id, prof_name, reason_type))

    results = await asyncio.gather(*coroutines, return_exceptions=True)

    total_sent = 0
    summary_parts = []
    notes = []
    for s, prof_name, r in zip(sessions, used_names, results):
        s_name = os.path.basename(s)
        if isinstance(r, tuple):
            cnt, note = r
            total_sent += cnt
            summary_parts.append(f"{s_name} ({prof_name}): {cnt}")
            if note:
                notes.append(note)
        else:
            summary_parts.append(f"{s_name}: err")

    append_report_log({
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "target": link,
        "total_reports": total_sent,
        "names": list(dict.fromkeys(used_names)),
        "details": summary_parts,
    })

    msg = f"✅ রিপোর্ট ব্লাস্ট সম্পন্ন!\n• মোট রিপোর্ট: {total_sent}\n• " + " | ".join(summary_parts)
    if notes:
        msg += "\n• নোট: " + " | ".join(notes[:5])
    bot.send_message(chat_id, msg, reply_markup=build_main_reply_keyboard())


def send_report_check_message(chat_id: int):
    logs = load_report_logs()
    if not logs:
        bot.send_message(chat_id, "📊 এখনো কোনো রিপোর্ট লগ নেই।", reply_markup=build_main_reply_keyboard())
        return
    recent = logs[-5:][::-1]
    lines = ["📊 CS_BD সর্বশেষ রিপোর্ট চেক:"]
    for item in recent:
        names_str = ", ".join(item.get("names", []))
        lines.append(
            f"• [{item.get('time')}] {item.get('target')}\n"
            f"  └ মোট: {item.get('total_reports')} | নামসমূহ: {names_str}"
        )
    bot.send_message(chat_id, "\n".join(lines), reply_markup=build_main_reply_keyboard())


# ================= স্টার্ট অ্যানিমেশন ও কমান্ড =================
def play_start_animation(message):
    sessions = get_session_paths()
    speed_label = SPEED_MODES[get_speed_mode(message.from_user.id)]["label"]
    msg = bot.reply_to(message, "⚡ CS_BD Booting... [■□□□□]")
    frames = [
        "🔥 Loading Sessions & Anti-Dup... [■■□□□]",
        "🛡️ Enabling Auto-Fix & Burst Engine... [■■■□□]",
        "🚀 Mounting Bot Host & Report Radar... [■■■■□]",
    ]
    for frame in frames:
        time.sleep(0.35)
        try:
            bot.edit_message_text(frame, message.chat.id, msg.message_id)
        except Exception:
            pass
    time.sleep(0.25)
    final_text = (
        "⚡ CS_BD কন্ট্রোল বট রেডি! [■■■■■]\n"
        f"• সংরক্ষিত ইউনিক অ্যাকাউন্ট: {len(sessions)} টি\n"
        f"• বর্তমান স্পিড: {speed_label}\n"
        "• Auto Chat: Text / Photo / Video / File\n"
        "• Chaos React: ULTRA Parallel Auto Emoji Rotate\n"
        "• View Patrol: চ্যানেলের পোস্ট ঘুরে ঘুরে চেক\n"
        "• Bot Host: .py / .zip আপলোড করে হোস্ট করুন"
    )
    try:
        bot.edit_message_text(final_text, message.chat.id, msg.message_id)
    except Exception:
        pass
    bot.send_message(message.chat.id, "কন্ট্রোল প্যানেল ওপেন হয়েছে 👇", reply_markup=build_main_reply_keyboard())


@bot.message_handler(commands=["start"])
def cmd_start(message):
    if message.from_user.id != ADMIN_ID:
        return
    threading.Thread(target=play_start_animation, args=(message,), daemon=True).start()


@bot.message_handler(commands=["host"])
def cmd_host(message):
    if message.from_user.id != ADMIN_ID:
        return
    login_states[message.from_user.id] = {"step": "awaiting_host_file"}
    bot.reply_to(message, "📦 যে বটটি হোস্ট করতে চান সেটির .py বা .zip ফাইল এখন পাঠান:")


@bot.message_handler(commands=["stop"])
def cmd_stop(message):
    if message.from_user.id != ADMIN_ID:
        return
    stopped = stop_all_background_loops(message.from_user.id)
    bot.reply_to(
        message,
        "⏹️ সব Auto Chat, Chaos React ও View Patrol বন্ধ করা হয়েছে।" if stopped else "ℹ️ কোনো লুপ চালু নেই।",
        reply_markup=build_main_reply_keyboard(),
    )


@bot.message_handler(commands=["chaos"])
def cmd_chaos(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split(maxsplit=1)
    link = parts[1].strip() if len(parts) >= 2 else pending_links.get(message.from_user.id)
    if not link:
        bot.reply_to(message, "⚠️ পোস্টের লিংক দিন: `/chaos https://t.me/channel/123`", parse_mode="Markdown")
        return
    record_link(message.from_user.id, link)
    start_chaos_reaction_loop(message.from_user.id, message.chat.id, link)


@bot.message_handler(commands=["clearlinks", "deletealllinks"])
def cmd_clear_links(message):
    if message.from_user.id != ADMIN_ID:
        return
    removed = clear_all_links(message.from_user.id)
    bot.reply_to(message, "🗑️ সব লিংক ডিলিট সম্পন্ন!" if removed > 0 else "ℹ️ কোনো লিংক নেই।", reply_markup=build_main_reply_keyboard())


@bot.message_handler(commands=["cancel"])
def cmd_cancel(message):
    if message.from_user.id != ADMIN_ID:
        return
    login_states.pop(message.from_user.id, None)
    start_worker_thread(cancel_login_flow(message.from_user.id), message.chat.id)
    bot.reply_to(message, "🛑 বাতিল করা হয়েছে।", reply_markup=build_main_reply_keyboard())


@bot.message_handler(commands=["login"])
def cmd_login(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        login_states[message.from_user.id] = {"step": "awaiting_phone"}
        bot.reply_to(message, "📱 ফোন নম্বর পাঠান (যেমন +88017XXXXXXXX):")
        return
    start_worker_thread(send_real_otp(message.chat.id, message.from_user.id, parts[1].strip()), message.chat.id)


@bot.message_handler(commands=["banall"])
def cmd_banall(message):
    if message.from_user.id != ADMIN_ID:
        return
    start_worker_thread(check_all_accounts_ban_status(message.chat.id), message.chat.id)


@bot.message_handler(commands=["view"])
def cmd_view(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) >= 2:
        link = parts[1].strip()
        record_link(message.from_user.id, link)
        start_worker_thread(do_view_action(link, message.chat.id, message.from_user.id), message.chat.id)


@bot.message_handler(commands=["like"])
def cmd_like(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) >= 2:
        start_worker_thread(do_like_action(parts[1].strip(), parts[2].strip() if len(parts) > 2 else "👍", message.chat.id), message.chat.id)


@bot.message_handler(commands=["report"])
def cmd_report(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) >= 2:
        start_worker_thread(do_report_action(parts[1].strip(), message.chat.id), message.chat.id)


@bot.message_handler(content_types=["text", "photo", "video", "document"])
def handle_all_messages(message):
    if message.from_user.id != ADMIN_ID:
        return

    admin_id = message.from_user.id
    state = login_states.get(admin_id)

    if message.content_type == "document" and state and state.get("step") == "awaiting_host_file":
        login_states.pop(admin_id, None)
        host_uploaded_bot_file(message, message.chat.id)
        return

    text = (message.text or "").strip() if message.content_type == "text" else ""

    if message.content_type == "text":
        if text == "📦 বট হোস্ট (Upload)":
            login_states[admin_id] = {"step": "awaiting_host_file"}
            bot.reply_to(message, "📦 যে বটটি হোস্ট করতে চান সেটির .py বা .zip ফাইল এখন পাঠান:")
            return

        if text == "📋 হোস্টেড বট লিস্ট":
            summary, markup = build_hosted_bots_summary()
            bot.reply_to(message, summary, reply_markup=markup or build_main_reply_keyboard())
            return

        if text == "📊 রিপোর্ট চেক":
            send_report_check_message(message.chat.id)
            return

        if text == "🎚️ স্পিড মোড":
            cur_label = SPEED_MODES[get_speed_mode(admin_id)]["label"]
            bot.reply_to(message, f"🎚️ বর্তমান স্পিড: {cur_label}", reply_markup=build_speed_markup("set_speed"))
            return

        if text == "🔧 অটো-ফিক্স রেস্ট্রিকশন":
            start_worker_thread(auto_fix_all_sessions_restrictions(message.chat.id, pending_links.get(admin_id)), message.chat.id)
            return

        if text == "🗑️ লিংক অল ডিলিট":
            removed = clear_all_links(admin_id)
            bot.reply_to(message, "🗑️ সব লিংক ডিলিট সম্পন্ন!" if removed > 0 else "ℹ️ কোনো লিংক নেই।", reply_markup=build_main_reply_keyboard())
            return

        if text == "⏹️ Stop":
            stopped = stop_all_background_loops(admin_id)
            bot.reply_to(
                message,
                "⏹️ সব Auto Chat, Chaos React ও View Patrol বন্ধ।" if stopped else "ℹ️ কোনো লুপ চালু নেই।",
                reply_markup=build_main_reply_keyboard(),
            )
            return

        if text == "❌ বাতিল":
            login_states.pop(admin_id, None)
            start_worker_thread(cancel_login_flow(admin_id), message.chat.id)
            bot.reply_to(message, "🛑 বাতিল করা হয়েছে।", reply_markup=build_main_reply_keyboard())
            return

        if text == "💬 Auto Chat (1 Link)":
            login_states[admin_id] = {"step": "single_auto_target"}
            bot.reply_to(message, "🔗 ১টি লিংক মোড — টার্গেট লিংক দিন:")
            return

        if text == "💬 Auto Chat (3 Links)":
            login_states[admin_id] = {"step": "multi_auto_target", "targets": [], "current_target": None}
            bot.reply_to(message, f"🔗 ৩টি লিংক মোড — টার্গেট ১/{MAX_AUTO_CHAT_TARGETS} দিন:")
            return

        if text == "🚫 ব্যান অল":
            start_worker_thread(check_all_accounts_ban_status(message.chat.id), message.chat.id)
            return

        if text == "🔍 লিংক/আইডি চেক":
            login_states[admin_id] = {"step": "awaiting_target_check"}
            bot.reply_to(message, "🔎 লিংক বা আইডি দিন:")
            return

        if text == "➕ অ্যাকাউন্ট লগইন":
            login_states[admin_id] = {"step": "awaiting_phone"}
            bot.reply_to(message, "📱 ফোন নম্বর দিন:")
            return

        if text == "📂 অ্যাকাউন্ট লিস্ট":
            sessions = get_session_paths()
            acc_text = "\n".join(f"• {os.path.basename(p)}.session" for p in sessions) or "কোনো অ্যাকাউন্ট নেই।"
            bot.reply_to(message, f"📂 সেশনসমূহ ({len(sessions)}):\n{acc_text}", reply_markup=build_main_reply_keyboard())
            return

        if text in ("👁️ View", "🚩 Report", "🔥 Simple Like", "✨ Rare Like", "🌀 Chaos Auto React"):
            link = pending_links.get(admin_id)
            if not link:
                bot.reply_to(message, "⚠️ আগে একটি লিংক পাঠান।", reply_markup=build_main_reply_keyboard())
                return
            if text == "👁️ View":
                start_worker_thread(do_view_action(link, message.chat.id, admin_id), message.chat.id)
            elif text == "🚩 Report":
                start_worker_thread(do_report_action(link, message.chat.id), message.chat.id)
            elif text == "🔥 Simple Like":
                bot.reply_to(message, f"🔥 সিম্পল ইমোজি:\n{link}", reply_markup=build_emoji_picker_markup(SIMPLE_EMOJIS, "react_simple"))
            elif text == "✨ Rare Like":
                bot.reply_to(message, f"✨ রেয়ার ইমোজি:\n{link}", reply_markup=build_emoji_picker_markup(RARE_EMOJIS, "react_rare"))
            elif text == "🌀 Chaos Auto React":
                start_chaos_reaction_loop(admin_id, message.chat.id, link)
            return

    if state:
        step = state.get("step")
        if step == "single_auto_target" and message.content_type == "text":
            peer, _ = parse_tg_link(text)
            if peer is None:
                bot.reply_to(message, "❌ সঠিক লিংক দিন।")
                return
            record_link(admin_id, text)
            login_states[admin_id] = {"step": "single_auto_payload", "target": text}
            bot.reply_to(message, f"✍️ টার্গেট: {text}\nটেক্সট, ছবি, ভিডিও বা ফাইল পাঠান:")
            return
        elif step == "single_auto_payload":
            target = state.get("target") or pending_links.get(admin_id)
            login_states.pop(admin_id, None)
            payload = download_telegram_media(message)
            login_states[admin_id] = {"step": "pending_speed_start", "items": [(target, payload)]}
            bot.reply_to(message, "🎚️ কোন স্পিডে শুরু করবেন?", reply_markup=build_speed_markup("run_speed"))
            return
        elif step == "multi_auto_target" and message.content_type == "text":
            if text.lower() == "done":
                collected = state.get("targets", [])
                login_states.pop(admin_id, None)
                if not collected:
                    bot.reply_to(message, "⚠️ কোনো টার্গেট নেই।")
                    return
                login_states[admin_id] = {"step": "pending_speed_start", "items": collected}
                bot.reply_to(message, "🎚️ কোন স্পিডে শুরু করবেন?", reply_markup=build_speed_markup("run_speed"))
                return
            peer, _ = parse_tg_link(text)
            if peer is None:
                bot.reply_to(message, "❌ সঠিক লিংক দিন বা done লিখুন।")
                return
            record_link(admin_id, text)
            state["current_target"] = text
            state["step"] = "multi_auto_payload"
            bot.reply_to(message, f"✍️ টার্গেট {len(state['targets']) + 1} ({text}) এর পেলোড পাঠান:")
            return
        elif step == "multi_auto_payload":
            target = state.get("current_target")
            state["targets"].append((target, download_telegram_media(message)))
            state["current_target"] = None
            if len(state["targets"]) >= MAX_AUTO_CHAT_TARGETS:
                collected = state["targets"]
                login_states.pop(admin_id, None)
                login_states[admin_id] = {"step": "pending_speed_start", "items": collected}
                bot.reply_to(message, "🎚️ কোন স্পিডে শুরু করবেন?", reply_markup=build_speed_markup("run_speed"))
            else:
                state["step"] = "multi_auto_target"
                bot.reply_to(message, f"🔗 টার্গেট {len(state['targets']) + 1}/{MAX_AUTO_CHAT_TARGETS} দিন:")
            return
        elif step == "awaiting_auto_chat_payload":
            target = state.get("target") or pending_links.get(admin_id)
            login_states.pop(admin_id, None)
            login_states[admin_id] = {"step": "pending_speed_start", "items": [(target, download_telegram_media(message))]}
            bot.reply_to(message, "🎚️ কোন স্পিডে শুরু করবেন?", reply_markup=build_speed_markup("run_speed"))
            return
        elif step == "awaiting_phone" and message.content_type == "text":
            start_worker_thread(send_real_otp(message.chat.id, admin_id, text), message.chat.id)
            return
        elif step == "awaiting_code" and message.content_type == "text":
            start_worker_thread(verify_real_otp(message.chat.id, admin_id, text), message.chat.id)
            return
        elif step == "awaiting_2fa" and message.content_type == "text":
            start_worker_thread(verify_2fa_password(message.chat.id, admin_id, text), message.chat.id)
            return
        elif step == "awaiting_target_check" and message.content_type == "text":
            login_states.pop(admin_id, None)
            start_worker_thread(check_target_link_or_id(text, message.chat.id), message.chat.id)
            return

    if message.content_type == "text" and ("t.me/" in text or text.startswith("@") or text.isdigit() or (text.startswith("-100") and text[1:].isdigit())):
        record_link(admin_id, text)
        bot.reply_to(message, f"🔗 টার্গেট:\n{text}", reply_markup=build_link_action_markup())


@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "অনুমতি নেই")
        return

    admin_id = call.from_user.id

    if call.data.startswith("bot_log:"):
        bot_id = call.data.split(":", 1)[1]
        info = hosted_processes.get(bot_id)
        if not info or not os.path.exists(info["log_path"]):
            bot.answer_callback_query(call.id, "লগ নেই")
            return
        with open(info["log_path"], "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()[-1500:] or "(খালি)"
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, f"📜 Log ({bot_id}):\n{content}")
        return

    if call.data.startswith("bot_stop:"):
        bot_id = call.data.split(":", 1)[1]
        info = hosted_processes.get(bot_id)
        if info and info["proc"].poll() is None:
            info["proc"].terminate()
            bot.answer_callback_query(call.id, "বন্ধ হয়েছে")
            bot.send_message(call.message.chat.id, f"⏹️ বট বন্ধ: {bot_id}")
        else:
            bot.answer_callback_query(call.id, "আগেই বন্ধ")
        return

    if call.data == "act_report_check":
        bot.answer_callback_query(call.id)
        send_report_check_message(call.message.chat.id)
        return

    if call.data.startswith("set_speed:"):
        mode_key = call.data.split(":", 1)[1]
        if mode_key in SPEED_MODES:
            admin_speed_modes[admin_id] = mode_key
            bot.answer_callback_query(call.id, f"স্পিড: {SPEED_MODES[mode_key]['label']}")
            bot.send_message(call.message.chat.id, f"✅ স্পিড সেট: {SPEED_MODES[mode_key]['label']}")
        return

    if call.data.startswith("run_speed:"):
        mode_key = call.data.split(":", 1)[1]
        state = login_states.get(admin_id)
        if not state or state.get("step") != "pending_speed_start":
            bot.answer_callback_query(call.id, "পেলোড নেই")
            return
        items = state.get("items", [])
        login_states.pop(admin_id, None)
        bot.answer_callback_query(call.id, "শুরু হচ্ছে...")
        start_worker_thread(auto_fix_all_sessions_restrictions(call.message.chat.id, items[0][0] if items else None), call.message.chat.id)
        start_multi_auto_chat_loops(admin_id, call.message.chat.id, items, speed_mode=mode_key)
        return

    if call.data == "open_speed_menu":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "🎚️ স্পিড বেছে নিন:", reply_markup=build_speed_markup("set_speed"))
        return

    if call.data == "act_autofix":
        bot.answer_callback_query(call.id, "অটো-ফিক্স চলছে...")
        start_worker_thread(auto_fix_all_sessions_restrictions(call.message.chat.id, pending_links.get(admin_id)), call.message.chat.id)
        return

    if call.data == "act_clear_all_links":
        removed = clear_all_links(admin_id)
        bot.answer_callback_query(call.id, "ডিলিট হয়েছে!" if removed > 0 else "নেই")
        bot.send_message(call.message.chat.id, "🗑️ সব লিংক ডিলিট সম্পন্ন!", reply_markup=build_main_reply_keyboard())
        return

    if call.data == "act_auto_chat_3":
        bot.answer_callback_query(call.id)
        login_states[admin_id] = {"step": "multi_auto_target", "targets": [], "current_target": None}
        bot.send_message(call.message.chat.id, f"🔗 ৩টি লিংক মোড — টার্গেট ১/{MAX_AUTO_CHAT_TARGETS} দিন:")
        return

    if call.data == "act_stop_auto_chat":
        stopped = stop_all_background_loops(admin_id)
        bot.answer_callback_query(call.id, "বন্ধ হচ্ছে..." if stopped else "নেই")
        return

    link = pending_links.get(admin_id)
    if not link:
        bot.answer_callback_query(call.id, "আগে লিংক পাঠান")
        return

    if call.data == "act_chaos_react":
        bot.answer_callback_query(call.id, "Chaos Auto React চালু হচ্ছে...")
        start_chaos_reaction_loop(admin_id, call.message.chat.id, link)
        return

    if call.data == "act_auto_chat":
        bot.answer_callback_query(call.id)
        login_states[admin_id] = {"step": "awaiting_auto_chat_payload", "target": link}
        bot.send_message(call.message.chat.id, f"✍️ টার্গেট: {link}\nপেলোড পাঠান:")
        return

    if call.data == "open_simple_emojis":
        bot.answer_callback_query(call.id)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=f"🔥 সিম্পল ইমোজি:\n{link}", reply_markup=build_emoji_picker_markup(SIMPLE_EMOJIS, "react_simple"))
        return

    if call.data == "open_rare_emojis":
        bot.answer_callback_query(call.id)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=f"✨ রেয়ার ইমোজি:\n{link}", reply_markup=build_emoji_picker_markup(RARE_EMOJIS, "react_rare"))
        return

    if call.data == "back_to_actions":
        bot.answer_callback_query(call.id)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=f"🔗 টার্গেট:\n{link}", reply_markup=build_link_action_markup())
        return

    if call.data.startswith("react_simple:"):
        emoji = SIMPLE_EMOJIS[int(call.data.split(":", 1)[1])]
        bot.answer_callback_query(call.id, f"{emoji} পাঠানো হচ্ছে...")
        start_worker_thread(do_like_action(link, emoji, call.message.chat.id), call.message.chat.id)
        return

    if call.data.startswith("react_rare:"):
        emoji = RARE_EMOJIS[int(call.data.split(":", 1)[1])]
        bot.answer_callback_query(call.id, f"{emoji} পাঠানো হচ্ছে...")
        start_worker_thread(do_like_action(link, emoji, call.message.chat.id), call.message.chat.id)
        return

    bot.answer_callback_query(call.id, "কাজ শুরু হচ্ছে...")
    if call.data == "act_view":
        start_worker_thread(do_view_action(link, call.message.chat.id, admin_id), call.message.chat.id)
    elif call.data == "act_report":
        start_worker_thread(do_report_action(link, call.message.chat.id), call.message.chat.id)
    elif call.data == "act_check_target":
        start_worker_thread(check_target_link_or_id(link, call.message.chat.id), call.message.chat.id)


def run_event_loop():
    asyncio.set_event_loop(loop)
    loop_ready.set()
    loop.run_forever()


if __name__ == "__main__":
    threading.Thread(target=run_event_loop, daemon=True).start()
    deduplicate_session_files()
    try:
        bot.remove_webhook()
    except Exception:
        pass
    print("CS_BD Controller Bot is running...")
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
            break
        except telebot.apihelper.ApiTelegramException as e:
            if getattr(e, "error_code", None) == 409:
                print("⚠️ 409 Conflict: অন্য ইনস্ট্যান্স চালু আছে, ৫ সেকেন্ড অপেক্ষা...")
                time.sleep(5)
            else:
                raise
        except Exception as e:
            print(f"⚠️ Polling error: {e}")
            time.sleep(3)
    try:
        run_async(close_all_persistent_clients(), timeout=15)
    except Exception:
        pass
