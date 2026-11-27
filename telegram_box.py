#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
   TELEGRAMBOX (LOLZTEAM / ZELENKA EDITION)
   Многофункциональный комбайн для Telegram Session / TData на Python
   Прогрев, P2P диалоги, офлайн-конвертер TData, спам-чекер @SpamBot
   Автор: brutozavrxd
=============================================================================
"""

import os
import re
import sys
import io
import json
import shutil
import random
import hashlib
import asyncio
from datetime import datetime
from pathlib import Path

# Фикс кодировки UTF-8 в консоли Windows при прямом запуске (без start.bat)
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Библиотека Rich для профессионального TUI интерфейса
try:
    from rich.console import Console
    from rich.table import Table
    from rich.align import Align
    from rich.markup import escape as rich_escape
    console = Console()
except ImportError:
    print("Ошибка: Установите rich: pip install rich")
    sys.exit(1)

# Telethon импорты
try:
    from telethon import TelegramClient, types, errors
    from telethon.tl.functions.channels import JoinChannelRequest
    from telethon.tl.functions.messages import (
        GetMessagesViewsRequest,
        SendReactionRequest,
        SetTypingRequest,
        SendVoteRequest
    )
    from telethon.tl.functions.account import (
        UpdateStatusRequest,
        UpdateNotifySettingsRequest,
        GetAuthorizationsRequest,
        ResetAuthorizationRequest
    )
    from telethon.tl.functions.contacts import SearchRequest, ImportContactsRequest, GetContactsRequest
except ImportError:
    console.print("[red]Ошибка: Установите зависимости: pip install -r requirements.txt[/red]")
    sys.exit(1)

try:
    import aiohttp
except ImportError:
    aiohttp = None

try:
    import socks
    SOCKS5_TYPE = socks.SOCKS5
    HTTP_TYPE = socks.HTTP
except ImportError:
    try:
        import python_socks
        SOCKS5_TYPE = python_socks.ProxyType.SOCKS5
        HTTP_TYPE = python_socks.ProxyType.HTTP
    except ImportError:
        SOCKS5_TYPE = "socks5"
        HTTP_TYPE = "http"

# Папки и пути проекта
BASE_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = BASE_DIR / "config.json"
SESSIONS_DIR = BASE_DIR / "sessions"
TDATAS_DIR = BASE_DIR / "tdatas"
DEAD_DIR = BASE_DIR / "dead_sessions"
LOGS_DIR = BASE_DIR / "logs"
PROXIES_FILE = BASE_DIR / "proxy.txt"
CHANNELS_FILE = BASE_DIR / "channels.txt"
REPORT_FILE = BASE_DIR / "report_lolz.txt"

# Официальные ключи клиентов
TDESKTOP_API_ID = 2040
TDESKTOP_API_HASH = "b18441a1ff607e10a989891a5462e627"

# Пул Desktop-отпечатков (строго для api_id == 2040 и TData)
DESKTOP_DEVICES = [
    {
        "device_model": "Desktop",
        "system_version": "Windows 11",
        "app_version": "5.6.3 x64",
        "lang_code": "ru",
        "system_lang_code": "ru-RU"
    },
    {
        "device_model": "PC 64bit",
        "system_version": "Windows 10",
        "app_version": "5.5.5 x64",
        "lang_code": "ru",
        "system_lang_code": "ru-RU"
    },
    {
        "device_model": "ASUS ROG Strix G16",
        "system_version": "Windows 11",
        "app_version": "5.6.2 x64",
        "lang_code": "en",
        "system_lang_code": "en-US"
    },
    {
        "device_model": "Lenovo ThinkPad X1",
        "system_version": "Windows 10",
        "app_version": "5.4.1 x64",
        "lang_code": "ru",
        "system_lang_code": "ru-RU"
    },
    {
        "device_model": "MacBook Pro M3",
        "system_version": "macOS 14.6",
        "app_version": "5.6.3",
        "lang_code": "en",
        "system_lang_code": "en-US"
    }
]

# Пул Android-отпечатков (для мобильных api_id: 6 / 21724 / маркет-сессий)
ANDROID_DEVICES = [
    {
        "device_model": "Samsung Galaxy S24 Ultra",
        "system_version": "Android 14 (OneUI 6.1)",
        "app_version": "11.2.1 (5310)",
        "lang_code": "ru",
        "system_lang_code": "ru-RU"
    },
    {
        "device_model": "Xiaomi 14 Pro",
        "system_version": "Android 14 (HyperOS 1.0)",
        "app_version": "11.1.3 (5240)",
        "lang_code": "ru",
        "system_lang_code": "ru-RU"
    },
    {
        "device_model": "Google Pixel 8 Pro",
        "system_version": "Android 14",
        "app_version": "11.2.0 (5291)",
        "lang_code": "en",
        "system_lang_code": "en-US"
    },
    {
        "device_model": "OnePlus 12",
        "system_version": "Android 14 (OxygenOS 14)",
        "app_version": "11.0.2 (5180)",
        "lang_code": "ru",
        "system_lang_code": "ru-RU"
    },
    {
        "device_model": "Samsung Galaxy A55 5G",
        "system_version": "Android 14 (OneUI 6.1)",
        "app_version": "11.1.0 (5210)",
        "lang_code": "ru",
        "system_lang_code": "ru-RU"
    }
]

# Алиас для обратной совместимости
MOBILE_DEVICES = ANDROID_DEVICES

# Spintax-шаблоны заметок в Избранное (защита от сигнатуры ботнета)
SAVED_NOTES_TEMPLATES = [
    "{Купить|Взять} {кофе|чай|молоко|хлеб|яблоки|сыр} и {печенье|орехи|йогурт|воду}",
    "{https://github.com/trending|https://habr.com/ru/top/|https://music.youtube.com|https://news.ycombinator.com|https://vc.ru/popular}",
    "{Задачи на завтра|План на день|Напоминание}: {закрыть тикеты|проверить почту|ответить клиенту|доделать отчет|оплатить интернет}",
    "{Созвон|Митинг|Звонок} {перенесен|назначен} на {вторник|среду|четверг|пятницу} в {11:00|14:30|16:00|17:30|19:00}",
    "{Глянуть|Проверить|Посмотреть} {курс вечером|погоду на выходные|билеты|новый выпуск|расписание}",
    "{Идея|Заметка} #{num}: {потестить скрипт|обновить таблицу|почистить диск|проверить бэкапы|позвонить в сервис}",
    "{Не забыть|Важно}: {забрать посылку|продлить подписку|скинуть документы|записаться на ТО} до {18:00|вечера|пятницы}"
]

# Spintax-шаблоны для P2P диалогов
P2P_DIALOG_TEMPLATES = [
    (
        "{Привет|Салют|Хай|Здарова}, {ты тут|на связи|не занят}?",
        "{Да|Ага|Привет}, {на связи|тут|слушаю}, {что скинуть|что хотел|че там}?",
        "{Позже|Через часик|Вечером} {ссылку|файлы|инфу} {отправлю|скину|закину}"
    ),
    (
        "{Привет|Ку|Здарова}, {как дела|как сам|че как}?",
        "{Всё норм|Потихоньку|Нормально}, {работаю|разбираюсь с делами|сижу за компом}. {Ты как|А у тебя}?",
        "{Тоже норм|Да тоже работаю|Всё ок}, {вечером спишемся|на связи тогда}"
    ),
    (
        "{Ку|Привет}, {глянь|посмотри} {потом|как освободишься} {лс|почту|таблицу}",
        "{Окей|Добро|Принято}, через {полчаса|час|пару часов} {освобожусь|гляну}",
        "{Договорились|Отлично|Ок, спасибо}"
    ),
    (
        "{Привет|Салют}, {файлы|скрины|доки} {дошли|открылись}?",
        "{Да|Ага}, {всё скачалось|всё открылось} {без проблем|нормально}",
        "{Отлично|Супер|Класс}, {спасибо|хорошего дня}!"
    ),
    (
        "{Привет|Хай}, {завтра|сегодня вечером} {в силе|получится созвониться}?",
        "{Да|Вроде да}, {ближе к делу|после обеда} {напишу|подтвержу}",
        "{Ок|Лады|Договорились}, {жду|на связи}"
    )
]

TIPS_POOL = [
    "Свежие автореги с маркета лучше не инвайтить в первые 48 часов после покупки.",
    "Мут уведомлений после подписки на канал (с шансом ~80%) — сильнейший сигнал живого пользователя.",
    "Telegram анализирует время чтения и ReadHistory: живой клиент всегда помечает посты прочитанными.",
    "Для TData (api_id 2040) используйте Desktop-отпечатки, а для мобильных сессий (api_id 6) — Android.",
    "P2P диалоги работают безопасно только при разных IP на аккаунтах (минимум 2 разных прокси).",
    "Загрузка легкой миниатюры (thumb=0) через CDN подтверждает рендеринг экрана без расхода трафика.",
    "Имитация поиска через глобальную строку снимает подозрение в слепом телепорте по ссылкам.",
    "Spintax делает текст заметок и P2P-диалогов уникальным для каждого аккаунта — антифрод не видит шаблон."
]

DEFAULT_CHANNELS = [
    "telegram", "durov", "habr_com", "reddit_memes", "tproger",
    "breakingmash", "rian_ru", "rbc_news", "vcnews", "rozetked",
    "wylsared", "d_code", "python2day", "exploitex", "banksta",
    "varlamov_news", "mudakoff", "dvachannel", "techmedia", "kinopoisk"
]

# Пресеты 4-дневной отлежки (начиная с Дня 1)
WARMUP_PRESETS = [
    (
        "День 1 (Лайт / Вход)",
        {
            "read_channels": True, "simulate_search": True, "fetch_media_preview": True,
            "vote_in_polls": False, "subscribe_channels": False, "mute_after_join": False,
            "leave_reactions": False, "warm_saved_messages": True, "enable_p2p": False,
            "check_spambot": False
        }
    ),
    (
        "День 2 (Чтение + Опросы)",
        {
            "read_channels": True, "simulate_search": True, "fetch_media_preview": True,
            "vote_in_polls": True, "subscribe_channels": False, "mute_after_join": False,
            "leave_reactions": False, "warm_saved_messages": True, "enable_p2p": False,
            "check_spambot": False
        }
    ),
    (
        "День 3 (Прогрев + Реакции)",
        {
            "read_channels": True, "simulate_search": True, "fetch_media_preview": True,
            "vote_in_polls": True, "subscribe_channels": True, "mute_after_join": True,
            "leave_reactions": True, "warm_saved_messages": True, "enable_p2p": False,
            "check_spambot": True
        }
    ),
    (
        "День 4+ (Полный + P2P)",
        {
            "read_channels": True, "simulate_search": True, "fetch_media_preview": True,
            "vote_in_polls": True, "subscribe_channels": True, "mute_after_join": True,
            "leave_reactions": True, "warm_saved_messages": True, "enable_p2p": True,
            "check_spambot": True
        }
    )
]

_SPINTAX_RE = re.compile(r"\{([^{}]+)\}")
_RICH_TAG_RE = re.compile(r"\[/?[a-zA-Z0-9_ =#,-]+\]")
_CRED_RE = re.compile(r"([a-zA-Z0-9_.-]+):([^@\s/]+)@")


def _mask_secrets(text: str) -> str:
    """Маскирует логины/пароли прокси и URL в логах"""
    return _CRED_RE.sub(r"***:***@", str(text))


def render_spintax(template: str) -> str:
    """Рекурсивный генератор Spintax {a|b|c} + динамические переменные"""
    text = template.replace("{num}", str(random.randint(10, 999)))
    while True:
        match = _SPINTAX_RE.search(text)
        if not match:
            break
        options = match.group(1).split("|")
        text = text[:match.start()] + random.choice(options) + text[match.end():]
    return text


def _write_log_file(level: str, thread_name: str, plain_msg: str, strip_tags: bool = False):
    """Запись чистой строки лога в logs/telegrambox_YYYY-MM-DD.log (с ротацией > 10 МБ)"""
    try:
        LOGS_DIR.mkdir(exist_ok=True)
        log_file = LOGS_DIR / f"telegrambox_{datetime.now().strftime('%Y-%m-%d')}.log"
        if log_file.exists() and log_file.stat().st_size > 10 * 1024 * 1024:
            rotated = log_file.with_suffix(".log.1")
            if rotated.exists():
                rotated.unlink()
            os.replace(log_file, rotated)
        now = datetime.now().strftime("%H:%M:%S")
        t_part = f"[{thread_name}] " if thread_name else ""
        clean_msg = _RICH_TAG_RE.sub("", plain_msg) if strip_tags else plain_msg
        clean_msg = _mask_secrets(clean_msg)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"{now} [{level}] {t_part}{clean_msg}\n")
    except Exception:
        pass


def rlog(msg: str, level: str = "INFO", thread_name: str = "", raw_markup: bool = False):
    """Стилизованный лог через Rich (совместим с CMD и Windows Terminal) с защитой от Markup Injection и записью в файл"""
    now = datetime.now().strftime("%H:%M:%S")
    masked = _mask_secrets(str(msg))
    safe_msg = masked if raw_markup else rich_escape(masked)
    safe_thread = rich_escape(str(thread_name)) if thread_name else ""
    t_tag = f"[bold bright_blue]\\[{safe_thread}][/bold bright_blue] " if safe_thread else ""

    if level == "INFO":
        console.print(f"[bright_black]{now}[/bright_black] [bold bright_blue]•[/bold bright_blue] {t_tag}[white]{safe_msg}[/white]")
    elif level == "WARN":
        console.print(f"[bright_black]{now}[/bright_black] [bold yellow]![/bold yellow] {t_tag}[yellow]{safe_msg}[/yellow]")
    elif level == "ERROR":
        console.print(f"[bright_black]{now}[/bright_black] [bold red]×[/bold red] {t_tag}[red]{safe_msg}[/red]")
    elif level == "SUCCESS":
        console.print(f"[bright_black]{now}[/bright_black] [bold green]+[/bold green] {t_tag}[green]{safe_msg}[/green]")
    elif level == "ORGANIC":
        console.print(f"[bright_black]{now}[/bright_black] [bold cyan]~[/bold cyan] {t_tag}[bright_white]{safe_msg}[/bright_white]")
    else:
        console.print(f"[bright_black]{now}[/bright_black] {t_tag}{safe_msg}")

    _write_log_file(level, thread_name, masked, strip_tags=raw_markup)


def _deep_merge_defaults(user_cfg: dict, default_cfg: dict) -> dict:
    """Мягкая миграция: добавляет новые ключи из default_cfg без затирания настроек юзера"""
    merged = dict(default_cfg)
    for k, v in user_cfg.items():
        if k in merged and isinstance(merged[k], dict) and isinstance(v, dict):
            merged[k] = _deep_merge_defaults(v, merged[k])
        else:
            merged[k] = v
    return merged


def load_config() -> dict:
    default_cfg = {
        "api_id": TDESKTOP_API_ID,
        "api_hash": TDESKTOP_API_HASH,
        "use_proxy": False,
        "proxy_type": "socks5",
        "rotation_url": "",
        "workers": 1,
        "channels_per_run": [3, 5],
        "channels": [],
        "toggles": {
            "read_channels": True,
            "simulate_search": True,
            "fetch_media_preview": True,
            "vote_in_polls": True,
            "subscribe_channels": True,
            "subscription_chance_percent": 20,
            "mute_after_join": True,
            "mute_chance_percent": 80,
            "leave_reactions": True,
            "reaction_chance_percent": 30,
            "reactions_pool": ["👍", "🔥", "❤️", "👏", "🎉", "👌"],
            "warm_saved_messages": True,
            "enable_p2p": False,
            "check_spambot": True,
            "kill_other_sessions": False
        },
        "delays": {
            "between_channels": [8, 16],
            "between_sessions": [10, 25],
            "typing_duration": [3, 6]
        }
    }
    if not CONFIG_FILE.exists():
        save_config(default_cfg)
        return default_cfg

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        try:
            loaded = json.load(f)
            if isinstance(loaded, dict):
                return _deep_merge_defaults(loaded, default_cfg)
        except Exception:
            pass
    return default_cfg


def save_config(cfg: dict):
    """Атомарная запись config.json (защита от обнуления файла при обрыве/Ctrl+C)"""
    tmp_path = CONFIG_FILE.with_suffix(".json.tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, CONFIG_FILE)


def _clean_channel_name(raw: str) -> str:
    s = raw.strip()
    if not s or s.startswith("#"):
        return ""
    s = s.replace("https://t.me/", "").replace("http://t.me/", "").replace("t.me/", "")
    s = s.lstrip("@").split("?")[0].split("/")[0].strip()
    return s


def load_channels(config: dict | None = None) -> list[str]:
    """Загружает пул каналов из channels.txt (при отсутствии — создает из config или DEFAULT_CHANNELS)"""
    if not CHANNELS_FILE.exists():
        seed = (config or {}).get("channels") or list(DEFAULT_CHANNELS)
        try:
            header = [
                "# База публичных Telegram-каналов (по одному username на строку, без @)",
                "# Строки с # игнорируются.",
                ""
            ]
            CHANNELS_FILE.write_text("\n".join(header + list(seed)) + "\n", encoding="utf-8")
        except Exception:
            return list(seed)

    channels: list[str] = []
    seen: set[str] = set()
    try:
        with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                ch = _clean_channel_name(line)
                if ch and ch.lower() not in seen:
                    seen.add(ch.lower())
                    channels.append(ch)
    except Exception:
        pass

    if not channels:
        channels = list((config or {}).get("channels") or DEFAULT_CHANNELS)
    return channels


def append_channel_to_file(username: str) -> bool:
    """Добавляет канал в конец channels.txt, сохраняя все комментарии категорий"""
    ch = _clean_channel_name(username)
    if not ch:
        return False
    existing = {c.lower() for c in load_channels()}
    if ch.lower() in existing:
        return False
    with open(CHANNELS_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n{ch}\n")
    return True


def remove_channel_from_file(username: str) -> bool:
    """Удаляет канал из channels.txt, не трогая комментарии категорий"""
    if not CHANNELS_FILE.exists():
        return False
    target = username.lower()
    lines = CHANNELS_FILE.read_text(encoding="utf-8").splitlines()
    new_lines = []
    removed = False
    for line in lines:
        cleaned = _clean_channel_name(line)
        if cleaned and cleaned.lower() == target and not removed:
            removed = True
            continue
        new_lines.append(line)
    if removed:
        CHANNELS_FILE.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return removed


def parse_proxy_line(line: str, default_type: str = "socks5") -> dict | None:
    """Отказоустойчивый парсер прокси (ip:port, ip:port:user:pass, user:pass@ip:port, schema://...)"""
    try:
        line = line.strip().rstrip("/")
        if not line or line.startswith("#"):
            return None

        ptype = SOCKS5_TYPE if default_type.lower() == "socks5" else HTTP_TYPE
        if "://" in line:
            schema, rest = line.split("://", 1)
            ptype = HTTP_TYPE if "http" in schema.lower() else SOCKS5_TYPE
            line = rest.strip().rstrip("/")

        if "@" in line:
            # Формат user:pass@host:port (безопасно даже если в пароле есть двоеточие)
            auth, hostport = line.rsplit("@", 1)
            if ":" not in hostport:
                return None
            h, prt = hostport.rsplit(":", 1)
            port = int(prt)
            if not (1 <= port <= 65535) or not h:
                return None
            if ":" in auth:
                u, p = auth.split(":", 1)
                return {"proxy_type": ptype, "addr": h, "port": port, "username": u, "password": p}
            return {"proxy_type": ptype, "addr": h, "port": port, "username": auth, "password": ""}

        parts = line.split(":")
        if len(parts) == 2:
            port = int(parts[1])
            if not (1 <= port <= 65535) or not parts[0]:
                return None
            return {"proxy_type": ptype, "addr": parts[0], "port": port}
        elif len(parts) == 4:
            port = int(parts[1])
            if not (1 <= port <= 65535) or not parts[0]:
                return None
            return {
                "proxy_type": ptype,
                "addr": parts[0],
                "port": port,
                "username": parts[2],
                "password": parts[3]
            }
    except (ValueError, IndexError):
        return None
    return None


async def trigger_proxy_rotation(rotation_url: str, thread_id: str = ""):
    """Асинхронная смена IP мобильного прокси через URL ротации"""
    if not rotation_url or not rotation_url.strip():
        return
    rlog("Отправка запроса на смену IP мобильного прокси...", "INFO", thread_id)
    try:
        url = rotation_url.strip()
        if aiohttp:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    res_text = await resp.text()
                    rlog(f"IP успешно сменен: {res_text.strip()[:40]}", "SUCCESS", thread_id)
        else:
            import urllib.request
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, lambda: urllib.request.urlopen(url, timeout=15).read())
            rlog("Запрос на смену IP отправлен", "SUCCESS", thread_id)
        await asyncio.sleep(7.0)  # Ожидание переподключения модема
    except Exception as e:
        rlog(f"Не удалось сменить IP по rotation_url: {e}", "WARN", thread_id)


def _deterministic_device(seed_str: str, api_id: int) -> dict:
    """Детерминированный выбор устройства: одна сессия = один постоянный отпечаток без device mismatch"""
    pool = DESKTOP_DEVICES if int(api_id) == TDESKTOP_API_ID else ANDROID_DEVICES
    digest = int(hashlib.md5(seed_str.encode("utf-8")).hexdigest(), 16)
    return dict(pool[digest % len(pool)])


def get_session_meta(session_path: Path, default_cfg: dict) -> dict:
    """Извлекает родные параметры из .json или подбирает постоянный согласованный с api_id отпечаток"""
    json_path = session_path.with_suffix(".json")
    default_api_id = int(default_cfg.get("api_id", TDESKTOP_API_ID))
    meta = {
        "api_id": default_api_id,
        "api_hash": default_cfg.get("api_hash", TDESKTOP_API_HASH),
        "device_model": None,
        "system_version": None,
        "app_version": None,
        "lang_code": "ru",
        "system_lang_code": "ru-RU",
        "two_fa": None,
        "has_json": False
    }

    if json_path.exists():
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                meta["has_json"] = True
                raw_api_id = data.get("app_id") or data.get("api_id") or meta["api_id"]
                meta["api_id"] = int(raw_api_id)
                meta["api_hash"] = data.get("app_hash") or data.get("api_hash") or meta["api_hash"]
                meta["device_model"] = data.get("device_model") or data.get("device")
                meta["system_version"] = data.get("system_version") or data.get("sdk")
                meta["app_version"] = data.get("app_version")
                meta["lang_code"] = data.get("lang_code", "ru")
                meta["system_lang_code"] = data.get("system_lang_code", "ru-RU")
                meta["two_fa"] = data.get("twoFA") or data.get("password")
        except Exception:
            pass

    if not meta["device_model"] or not meta["system_version"] or not meta["app_version"]:
        fp = _deterministic_device(session_path.stem, meta["api_id"])
        meta["device_model"] = meta["device_model"] or fp["device_model"]
        meta["system_version"] = meta["system_version"] or fp["system_version"]
        meta["app_version"] = meta["app_version"] or fp["app_version"]
        meta["lang_code"] = meta["lang_code"] or fp["lang_code"]
        meta["system_lang_code"] = meta["system_lang_code"] or fp["system_lang_code"]

    return meta


def move_to_dead(session_path: Path):
    """Безопасный перенос мертвой сессии (+ .json и -journal) в dead_sessions/ (совместимо с Windows)"""
    DEAD_DIR.mkdir(exist_ok=True)
    candidates = [
        session_path,
        session_path.with_suffix(".json"),
        Path(f"{session_path}-journal"),
    ]
    for src in candidates:
        if src.exists():
            dst = DEAD_DIR / src.name
            try:
                if dst.exists():
                    dst.unlink()
                shutil.move(str(src), str(dst))
            except Exception:
                pass


async def simulate_typing(client, peer, duration: float = 4.0):
    """Отправка MTProto-события 'печатает...' перед отправкой текста"""
    try:
        await client(SetTypingRequest(
            peer=peer,
            action=types.SendMessageTypingAction()
        ))
        await asyncio.sleep(duration)
    except Exception:
        pass


async def simulate_search_discovery(client, channel_name: str, session_name: str, thread_id: str):
    """Эмуляция живого поиска канала через глобальную строку поиска перед переходом"""
    try:
        min_len = min(4, len(channel_name))
        max_len = min(10, len(channel_name))
        prefix_len = random.randint(min_len, max_len)
        query = channel_name[:prefix_len]
        rlog(f"[{session_name}] Имитация поиска в Telegram: «{query}»...", "ORGANIC", thread_id)
        await client(SearchRequest(q=query, limit=random.randint(5, 10)))
        await asyncio.sleep(random.uniform(1.8, 3.8))
    except Exception:
        pass


async def simulate_media_chunk_fetch(client, messages, session_name: str, thread_id: str):
    """Загрузка легкой миниатюры (thumb=0, ~5 КБ) через CDN без расхода прокси-трафика"""
    media_messages = [
        m for m in messages
        if m.media and (
            getattr(m, "photo", None)
            or (getattr(m, "document", None) and getattr(m.document, "thumbs", None))
        )
    ]
    if media_messages:
        sample_msg = random.choice(media_messages)
        try:
            rlog(f"[{session_name}] Подгрузка легкой миниатюры медиа (CDN thumb=0)...", "ORGANIC", thread_id)
            buf = io.BytesIO()
            await client.download_media(sample_msg, file=buf, thumb=0)
            await asyncio.sleep(random.uniform(1.0, 2.5))
        except Exception:
            pass


async def simulate_poll_voting(client, entity, messages, session_name: str, thread_id: str):
    """Участие в открытых опросах канала с поддержкой Telethon 1.45 TextWithEntities"""
    for m in messages:
        if m.poll and not m.poll.poll.closed and m.poll.poll.answers:
            # Пропускаем, если уже голосовали
            results = getattr(getattr(m.poll, "results", None), "results", None) or []
            if any(getattr(r, "chosen", False) for r in results):
                continue
            if random.randint(1, 100) <= 30:
                chosen = random.choice(m.poll.poll.answers)
                chosen_text = getattr(chosen.text, "text", str(chosen.text))
                try:
                    await client(SendVoteRequest(peer=entity, msg_id=m.id, options=[chosen.option]))
                    rlog(f"[{session_name}] Голос в опросе #{m.id} (ответ: «{chosen_text}»)", "SUCCESS", thread_id)
                    await asyncio.sleep(random.uniform(2.0, 4.0))
                    break
                except Exception:
                    pass


async def check_spambot_status(client, session_name: str, thread_id: str = "") -> str:
    """Надежная проверка ограничений через @SpamBot (ждет входящий ответ, помечает прочитанным)"""
    rlog(f"[{session_name}] Запрос статуса у @SpamBot...", "INFO", thread_id)
    try:
        bot = await client.get_entity("SpamBot")
        await asyncio.sleep(random.uniform(1.0, 2.2))
        sent_msg = await client.send_message(bot, "/start")
        sent_id = getattr(sent_msg, "id", 0) or 0

        reply_msg = None
        for _ in range(3):
            await asyncio.sleep(3.0)
            messages = await client.get_messages(bot, limit=3)
            for m in messages or []:
                is_out = getattr(m, "out", False)
                m_id = getattr(m, "id", 0) or 0
                if not is_out and (sent_id == 0 or m_id > sent_id) and (m.message or "").strip():
                    reply_msg = m
                    break
            if reply_msg:
                break

        if not reply_msg:
            rlog(f"[{session_name}] @SpamBot не ответил вовремя (статус: UNKNOWN)", "WARN", thread_id)
            return "UNKNOWN"

        try:
            await client.send_read_acknowledge(bot, max_id=reply_msg.id)
        except Exception:
            pass

        reply_text = (reply_msg.message or "").lower()
        clean_markers = (
            "свободен", "free from", "good news", "no limits",
            "вільний", "sin límites", "aucune limite", "keine einschränkungen"
        )
        if any(marker in reply_text for marker in clean_markers):
            rlog(f"[{session_name}] Статус: ЧИСТЫЙ (Ограничений нет) ✅", "SUCCESS", thread_id)
            return "CLEAN"
        else:
            rlog(f"[{session_name}] Статус: СПАМБЛОК / ОГРАНИЧЕНИЯ ❌", "WARN", thread_id)
            return "SPAMBLOCK"
    except Exception as e:
        rlog(f"[{session_name}] Ошибка проверки @SpamBot: {e}", "WARN", thread_id)
    return "UNKNOWN"


async def kill_other_sessions(client, session_name: str, thread_id: str = ""):
    """Сброс чужих сессий (Kill other authorizations)"""
    rlog(f"[{session_name}] Сканирование активных авторизаций...", "INFO", thread_id)
    try:
        authorizations = await client(GetAuthorizationsRequest())
        killed = 0
        for auth in authorizations.authorizations:
            if not auth.current:
                try:
                    await client(ResetAuthorizationRequest(hash=auth.hash))
                    killed += 1
                except errors.FreshResetAuthorisationForbiddenError:
                    rlog(f"[{session_name}] Сброс чужих сессий заблокирован (требуется отлежка 24ч)", "WARN", thread_id)
                    return
                except Exception:
                    pass
        if killed > 0:
            rlog(f"[{session_name}] Сброшено чужих сессий: {killed} шт. 🚫", "SUCCESS", thread_id)
        else:
            rlog(f"[{session_name}] Сторонних сессий не обнаружено (только текущая)", "INFO", thread_id)
    except Exception as e:
        rlog(f"[{session_name}] Ошибка сброса сессий: {e}", "WARN", thread_id)


def _pick_organic_reaction(msg, fallback_pool: list[str] | None = None) -> str | None:
    """Выбирает реакцию строго из уже стоящих под постом; если реакций нет — возвращает None (пропуск)."""
    results = getattr(getattr(msg, "reactions", None), "results", None) or []
    existing = []
    for r in results:
        emoticon = getattr(getattr(r, "reaction", None), "emoticon", None)
        if isinstance(emoticon, str) and emoticon:
            existing.append(emoticon)
    if existing:
        return random.choice(existing[:3])
    return None


async def _safe_disconnect_client(client, send_offline: bool = True):
    """Гарантированно закрывает клиент и SQLite-сессию даже при Ctrl+C (CancelledError)"""
    if send_offline:
        try:
            await asyncio.wait_for(client(UpdateStatusRequest(offline=True)), timeout=4.0)
        except BaseException:
            pass
    try:
        await asyncio.wait_for(client.disconnect(), timeout=5.0)
    except BaseException:
        pass


async def _sync_client_cache(client, dialogs_limit: int) -> None:
    """Имитирует стартовую инициализацию клиента: подгрузка диалогов и книги контактов."""
    try:
        await client.get_dialogs(limit=dialogs_limit)
    except Exception:
        pass
    try:
        await client(GetContactsRequest(hash=0))
    except Exception:
        pass


async def organic_warm_single(
    session_path: Path,
    config: dict,
    proxy_dict: dict | None,
    stats: dict,
    thread_id: str = "",
    dead_channels: set | None = None
):
    """Основной цикл органического прогрева сессии"""
    session_name = session_path.stem
    meta = get_session_meta(session_path, config)
    toggles = config.get("toggles", {})
    delays = config.get("delays", {})
    if dead_channels is None:
        dead_channels = set()

    rlog(
        f"--- Старт аккаунта: {session_name} (JSON: {'ДА' if meta['has_json'] else 'НЕТ'} | {meta['device_model']} | API:{meta['api_id']}) ---",
        "INFO",
        thread_id
    )

    client = TelegramClient(
        str(session_path),
        api_id=meta["api_id"],
        api_hash=meta["api_hash"],
        proxy=proxy_dict,
        device_model=meta["device_model"],
        system_version=meta["system_version"],
        app_version=meta["app_version"],
        lang_code=meta["lang_code"],
        system_lang_code=meta["system_lang_code"],
        timeout=15,
        request_retries=2,
        connection_retries=2,
        retry_delay=2
    )

    should_move_dead = False
    counted_valid = False
    was_cancelled = False

    async def _send_saved_note():
        note = render_spintax(random.choice(SAVED_NOTES_TEMPLATES))
        await simulate_typing(client, "me", random.uniform(*delays.get("typing_duration", [3, 5])))
        await client.send_message("me", note)
        rlog(f"[{session_name}] Заметка в Избранное: «{note[:35]}»", "INFO", thread_id)
        await asyncio.sleep(random.uniform(3.5, 7.0))

    try:
        try:
            await client.connect()
        except Exception as e:
            rlog(f"[{session_name}] Ошибка сети: {e}", "ERROR", thread_id)
            stats["errors"] += 1
            return

        if not await client.is_user_authorized():
            rlog(f"[{session_name}] СЕССИЯ НЕВАЛИДНА! Перемещение в dead_sessions/", "ERROR", thread_id)
            stats["dead"] += 1
            should_move_dead = True
            return

        try:
            await client(UpdateStatusRequest(offline=False))
        except Exception:
            pass

        me = await client.get_me()
        rlog(f"[{session_name}] Авторизован: {me.first_name} (@{me.username}) ID:{me.id}", "SUCCESS", thread_id)
        stats["valid"] += 1
        counted_valid = True

        # ОРГАНИКА: Живой клиент при запуске подгружает список диалогов и контакты
        await _sync_client_cache(client, random.randint(10, 18))
        await asyncio.sleep(random.uniform(1.5, 3.0))

        # 1. Сброс чужих сессий (если включено)
        if toggles.get("kill_other_sessions", False):
            await kill_other_sessions(client, session_name, thread_id)

        # Случайный порядок действий: заметка в Избранное либо до каналов, либо после
        note_before = random.choice([True, False])
        if toggles.get("warm_saved_messages", True) and note_before:
            await _send_saved_note()

        # 2. Органическое чтение случайной выборки каналов (из channels.txt или config)
        if toggles.get("read_channels", True):
            raw_pool = list(config.get("channels") or []) or load_channels(config)
            all_channels = [ch for ch in raw_pool if ch.lower() not in dead_channels]
            random.shuffle(all_channels)
            cpr = config.get("channels_per_run", [3, 5])
            if not all_channels:
                limit_ch = 0
            elif isinstance(cpr, (list, tuple)) and len(cpr) == 2:
                lo, hi = sorted((max(1, int(cpr[0])), max(1, int(cpr[1]))))
                if len(all_channels) <= lo:
                    limit_ch = len(all_channels)
                else:
                    limit_ch = random.randint(lo, min(hi, len(all_channels)))
            else:
                limit_ch = len(all_channels)

            # Пресет «День 1 (Лайт)» автоматически держит мягкий лимит 1-2 канала
            if detect_preset_index(toggles) == 0 and limit_ch > 2:
                limit_ch = random.randint(1, 2)

            channels = all_channels[:limit_ch] if limit_ch > 0 else all_channels

            sub_chance = toggles.get("subscription_chance_percent", 20)
            mute_chance = toggles.get("mute_chance_percent", 80)

            for channel_name in channels:
                try:
                    # ОРГАНИКА: Имитация поиска в Telegram
                    if toggles.get("simulate_search", True):
                        await simulate_search_discovery(client, channel_name, session_name, thread_id)

                    rlog(f"[{session_name}] Открываем: @{channel_name}", "INFO", thread_id)
                    entity = await client.get_entity(channel_name)

                    # Получаем последние посты (как при открытии экрана канала)
                    messages = await client.get_messages(entity, limit=random.randint(4, 7))
                    if messages:
                        msg_ids = [m.id for m in messages if m.id]

                        # ОРГАНИКА: Подгрузка легкой миниатюры с медиа-DC (CDN thumb=0)
                        if toggles.get("fetch_media_preview", True):
                            await simulate_media_chunk_fetch(client, messages, session_name, thread_id)

                        # Короткий взгляд на экран -> регистрация просмотров (MTProto Views)
                        await asyncio.sleep(random.uniform(1.2, 2.4))
                        try:
                            await client(GetMessagesViewsRequest(peer=entity, id=msg_ids, increment=True))
                        except Exception:
                            pass

                        # Динамический WPM расчет времени чтения с естественным разбросом
                        total_chars = sum(len(m.message or "") for m in messages)
                        chars_per_sec = random.uniform(22.0, 34.0)
                        read_delay = max(5.0, min(22.0, total_chars / chars_per_sec + random.uniform(2.5, 7.5)))
                        rlog(f"[{session_name}] Чтение {len(messages)} постов (WPM пауза {read_delay:.1f} сек)...", "INFO", thread_id)
                        await asyncio.sleep(read_delay)

                        # ОРГАНИКА: Отправка ReadHistory (сдвигаем ползунок прочитанного)
                        try:
                            await client.send_read_acknowledge(entity, max_id=messages[0].id)
                        except Exception:
                            pass

                        # ОРГАНИКА: Голосование в опросах (строго ПОСЛЕ прочтения)
                        if toggles.get("vote_in_polls", True):
                            await simulate_poll_voting(client, entity, messages, session_name, thread_id)

                        # Умные живые реакции (макс. 2 на канал, приоритет уже существующим эмодзи поста)
                        if toggles.get("leave_reactions", True):
                            react_pool = toggles.get("reactions_pool", ["👍", "🔥"])
                            react_chance = toggles.get("reaction_chance_percent", 30)
                            reacted_cnt = 0
                            for m in messages:
                                if reacted_cnt >= 2:
                                    break
                                if random.randint(1, 100) <= react_chance:
                                    emoji = _pick_organic_reaction(m, react_pool)
                                    if not emoji:
                                        continue
                                    try:
                                        await client(SendReactionRequest(
                                            peer=entity,
                                            msg_id=m.id,
                                            reaction=[types.ReactionEmoji(emoticon=emoji)]
                                        ))
                                        reacted_cnt += 1
                                        rlog(f"[{session_name}] Реакция {emoji} на пост #{m.id}", "SUCCESS", thread_id)
                                        await asyncio.sleep(random.uniform(2.0, 4.2))
                                    except Exception:
                                        pass

                    # ОРГАНИЧЕСКАЯ ПОДПИСКА (Только по шансу, после чтения)
                    if toggles.get("subscribe_channels", True):
                        if random.randint(1, 100) <= sub_chance:
                            try:
                                await client(JoinChannelRequest(entity))
                                rlog(f"[{session_name}] Органическая подписка на @{channel_name} (шанс сработал)", "SUCCESS", thread_id)
                                await asyncio.sleep(random.uniform(3.0, 6.0))

                                # Мут уведомлений с естественным шансом (~80%)
                                if toggles.get("mute_after_join", True) and random.randint(1, 100) <= mute_chance:
                                    try:
                                        await client(UpdateNotifySettingsRequest(
                                            peer=entity,
                                            settings=types.InputPeerNotifySettings(mute_until=2147483647)
                                        ))
                                        rlog(f"[{session_name}] Уведомления @{channel_name} отключены (мут)", "INFO", thread_id)
                                    except Exception:
                                        pass
                            except errors.UserAlreadyParticipantError:
                                pass
                            except errors.FloodWaitError as fwe:
                                if fwe.seconds > 90:
                                    rlog(f"[{session_name}] Длительный FloodWait ({fwe.seconds} сек.) при подписке на @{channel_name}. Пропуск.", "WARN", thread_id)
                                else:
                                    wait_s = fwe.seconds + 5
                                    rlog(f"[{session_name}] FloodWait при подписке: ждём {wait_s} сек...", "WARN", thread_id)
                                    await asyncio.sleep(wait_s)

                    # Пауза между каналами
                    chan_delay = random.uniform(*delays.get("between_channels", [8, 16]))
                    await asyncio.sleep(chan_delay)

                except errors.FloodWaitError as fwe:
                    if fwe.seconds <= 90:
                        wait_s = fwe.seconds + 5
                        rlog(f"[{session_name}] FloodWait на @{channel_name}: пауза {wait_s} сек и идём дальше...", "WARN", thread_id)
                        await asyncio.sleep(wait_s)
                        continue
                    rlog(f"[{session_name}] Длительный FloodWait ({fwe.seconds} сек.) — досрочно завершаем эту сессию.", "WARN", thread_id)
                    stats["errors"] += 1
                    break
                except (errors.UsernameNotOccupiedError, errors.UsernameInvalidError, errors.ChannelPrivateError, ValueError) as e:
                    dead_channels.add(channel_name.lower())
                    rlog(f"[{session_name}] Канал @{channel_name} недоступен (помечен на пропуск в текущем прогоне): {e}", "WARN", thread_id)
                    continue
                except Exception as e:
                    rlog(f"[{session_name}] Пропуск @{channel_name}: {e}", "WARN", thread_id)
                    continue

        if toggles.get("warm_saved_messages", True) and not note_before:
            await _send_saved_note()

        # 3. Чекер спамблока через @SpamBot
        if toggles.get("check_spambot", True):
            sb_status = await check_spambot_status(client, session_name, thread_id)
            stats["spambot_results"][session_name] = sb_status

        rlog(f"[{session_name}] Прогрев аккаунта успешно завершен!", "SUCCESS", thread_id)

    except asyncio.CancelledError:
        was_cancelled = True
        raise
    except (errors.UserDeactivatedError, errors.UserDeactivatedBanError):
        rlog(f"[{session_name}] Аккаунт деактивирован Telegram! Перенос в dead_sessions/", "ERROR", thread_id)
        if counted_valid:
            stats["valid"] = max(0, stats["valid"] - 1)
        stats["dead"] += 1
        should_move_dead = True
    except errors.AuthKeyUnregisteredError:
        rlog(f"[{session_name}] Сессия отозвана! Перенос в dead_sessions/", "ERROR", thread_id)
        if counted_valid:
            stats["valid"] = max(0, stats["valid"] - 1)
        stats["dead"] += 1
        should_move_dead = True
    except errors.FloodWaitError as fwe:
        rlog(f"[{session_name}] Аккаунт во FloodWait на {fwe.seconds} сек. Завершаем работу.", "WARN", thread_id)
        stats["errors"] += 1
    except Exception as e:
        rlog(f"[{session_name}] Ошибка: {e}", "ERROR", thread_id)
        stats["errors"] += 1
    finally:
        await _safe_disconnect_client(client, send_offline=not was_cancelled)
        # Переносим строго ПОСЛЕ disconnect(), чтобы SQLite отпустил файл на Windows
        if should_move_dead:
            move_to_dead(session_path)


# Алиас для обратной совместимости с ранними версиями
warm_session = organic_warm_single


async def _resolve_p2p_peer(client_sender, target_me):
    """Безопасно находит собеседника по username или через ImportContactsRequest с проверкой результата"""
    if target_me.username:
        return target_me.username
    if target_me.phone:
        try:
            res = await client_sender(ImportContactsRequest([
                types.InputPhoneContact(
                    client_id=0,
                    phone=target_me.phone,
                    first_name=target_me.first_name or "Peer",
                    last_name=""
                )
            ]))
            if getattr(res, "users", None):
                return res.users[0]
        except Exception:
            pass
    return None


def _build_p2p_pairs(session_files: list) -> tuple[list[tuple], object | None]:
    """Разбивает перемешанный список сессий на непересекающиеся пары (остаток при нечётном числе пропускается)."""
    shuffled = list(session_files)
    random.shuffle(shuffled)
    pairs = [(shuffled[i], shuffled[i + 1]) for i in range(0, len(shuffled) - 1, 2) if shuffled[i] != shuffled[i + 1]]
    skipped = shuffled[-1] if len(shuffled) % 2 == 1 and shuffled else None
    return pairs, skipped


async def run_p2p_mesh(session_files: list, config: dict, proxies: list = None):
    """Модуль P2P диалогов между парами сессий (Spintax, строгая прокси-защита, безопасный импорт)"""
    if len(session_files) < 2:
        rlog("Для P2P прогрева нужно минимум 2 сессии в папке!", "WARN")
        return

    # Жесткая антифрод-защита: нельзя переписывать два аккаунта с одного IP (ни без прокси, ни с 1 прокси)
    unique_endpoints = {(p.get("addr"), p.get("port")) for p in (proxies or []) if isinstance(p, dict)}
    if not config.get("use_proxy", False) or len(unique_endpoints) < 2:
        rlog(
            "P2P пропущен ради безопасности: для переписки пар нужны включенные прокси и минимум 2 разных IP в proxy.txt "
            "(диалог с одного IP палит ферму!).",
            "WARN"
        )
        return

    rlog("=== ЗАПУСК P2P ВЗАИМНОГО ПРОГРЕВА МЕЖДУ СВОИМИ АККАУНТАМИ ===", "SUCCESS")

    pairs, skipped_sess = _build_p2p_pairs(session_files)
    if skipped_sess is not None:
        rlog(f"Сессия {skipped_sess.stem} пропущена в этом P2P-раунде (нечётное число аккаунтов).", "INFO")

    for pair_idx, (sess_a_path, sess_b_path) in enumerate(pairs, 1):
        if sess_a_path == sess_b_path:
            continue
        th_tag = f"P2P-{pair_idx}"
        meta_a = get_session_meta(sess_a_path, config)
        meta_b = get_session_meta(sess_b_path, config)

        proxy_a = proxies[(pair_idx * 2 - 2) % len(proxies)]
        proxy_b = proxies[(pair_idx * 2 - 1) % len(proxies)]
        if (proxy_a.get("addr"), proxy_a.get("port")) == (proxy_b.get("addr"), proxy_b.get("port")):
            for cand in proxies:
                if (cand.get("addr"), cand.get("port")) != (proxy_a.get("addr"), proxy_a.get("port")):
                    proxy_b = cand
                    break

        client_a = TelegramClient(
            str(sess_a_path),
            api_id=meta_a["api_id"],
            api_hash=meta_a["api_hash"],
            proxy=proxy_a,
            device_model=meta_a["device_model"],
            system_version=meta_a["system_version"],
            app_version=meta_a["app_version"],
            lang_code=meta_a["lang_code"],
            system_lang_code=meta_a["system_lang_code"],
            timeout=15,
            request_retries=2,
            connection_retries=2,
            retry_delay=2
        )
        client_b = TelegramClient(
            str(sess_b_path),
            api_id=meta_b["api_id"],
            api_hash=meta_b["api_hash"],
            proxy=proxy_b,
            device_model=meta_b["device_model"],
            system_version=meta_b["system_version"],
            app_version=meta_b["app_version"],
            lang_code=meta_b["lang_code"],
            system_lang_code=meta_b["system_lang_code"],
            timeout=15,
            request_retries=2,
            connection_retries=2,
            retry_delay=2
        )

        was_cancelled = False
        try:
            await client_a.connect()
            await client_b.connect()

            if not await client_a.is_user_authorized() or not await client_b.is_user_authorized():
                rlog(f"Одна из сессий пары {sess_a_path.stem} <-> {sess_b_path.stem} не авторизована, пропуск", "WARN", th_tag)
                continue

            for c in (client_a, client_b):
                try:
                    await c(UpdateStatusRequest(offline=False))
                except Exception:
                    pass
                await _sync_client_cache(c, random.randint(6, 12))

            me_a = await client_a.get_me()
            me_b = await client_b.get_me()
            rlog(f"Пара #{pair_idx}: {me_a.first_name} <---> {me_b.first_name}", "INFO", th_tag)

            target_b = await _resolve_p2p_peer(client_a, me_b)
            target_a = await _resolve_p2p_peer(client_b, me_a)

            if not target_b or not target_a:
                rlog(f"Не удалось связать {me_a.first_name} и {me_b.first_name} (нет @username и приватность скрывает номер)", "WARN", th_tag)
                continue

            tpl = random.choice(P2P_DIALOG_TEMPLATES)
            msg1, msg2, msg3 = render_spintax(tpl[0]), render_spintax(tpl[1]), render_spintax(tpl[2])

            await simulate_typing(client_a, target_b, max(2.2, min(6.0, len(msg1) / 8.0 + random.uniform(0.5, 1.8))))
            await client_a.send_message(target_b, msg1)
            rlog(f"[{me_a.first_name} -> {me_b.first_name}]: «{msg1}»", "SUCCESS", th_tag)
            await asyncio.sleep(random.uniform(7.0, 14.0))

            try:
                await client_b.send_read_acknowledge(target_a)
            except Exception:
                pass
            await simulate_typing(client_b, target_a, max(2.2, min(6.0, len(msg2) / 8.0 + random.uniform(0.5, 1.8))))
            await client_b.send_message(target_a, msg2)
            rlog(f"[{me_b.first_name} -> {me_a.first_name}]: «{msg2}»", "SUCCESS", th_tag)
            await asyncio.sleep(random.uniform(5.0, 11.0))

            try:
                await client_a.send_read_acknowledge(target_b)
            except Exception:
                pass
            await simulate_typing(client_a, target_b, max(2.0, min(5.5, len(msg3) / 8.0 + random.uniform(0.5, 1.5))))
            await client_a.send_message(target_b, msg3)
            rlog(f"[{me_a.first_name} -> {me_b.first_name}]: «{msg3}»", "SUCCESS", th_tag)

            rlog(f"P2P диалог пары #{pair_idx} завершен.", "SUCCESS", th_tag)
            await asyncio.sleep(random.uniform(3.0, 6.0))
        except asyncio.CancelledError:
            was_cancelled = True
            raise
        except Exception as e:
            rlog(f"Ошибка в P2P диалоге пары #{pair_idx}: {e}", "WARN", th_tag)
        finally:
            await _safe_disconnect_client(client_a, send_offline=not was_cancelled)
            await _safe_disconnect_client(client_b, send_offline=not was_cancelled)


async def convert_all_tdatas():
    """Пакетная ОФЛАЙН-конвертация tdata в .session + автогенерация Desktop .json (без утечки IP)"""
    try:
        from opentele.td import TDesktop
        from opentele.api import UseCurrentSession
    except ImportError:
        rlog("Библиотека opentele не установлена!", "ERROR")
        rlog("Установите опциональный пакет для TData: pip install -r requirements-tdata.txt", "INFO")
        return

    raw_dirs = [d for d in TDATAS_DIR.glob("*") if d.is_dir()]
    tdata_dirs = []
    for d in raw_dirs:
        if (d / "tdata").exists() and (d / "tdata").is_dir():
            tdata_dirs.append(d / "tdata")
        else:
            tdata_dirs.append(d)

    tdata_dirs = list(dict.fromkeys(tdata_dirs))

    if not tdata_dirs:
        rlog("Папка tdatas/ пуста! Положите папки с tdata туда.", "WARN")
        return

    rlog(f"Найдено папок TData для ОФЛАЙН-конвертации: {len(tdata_dirs)} шт. (сеть не используется, IP в безопасности)", "INFO")
    converted_cnt = 0
    skipped_cnt = 0

    for td_dir in tdata_dirs:
        base_stem = td_dir.parent.name if td_dir.name == "tdata" and td_dir.parent != TDATAS_DIR else td_dir.name
        out_session = SESSIONS_DIR / f"{base_stem}.session"

        # Защита от дублей: если сессия уже сконвертирована, не создаем клоны tdata_1, tdata_2
        if out_session.exists():
            rlog(f"Сессия {out_session.name} уже существует (пропуск дубликата для {td_dir.name})", "INFO")
            # Проверяем, что к ней создан Desktop .json
            json_file = out_session.with_suffix(".json")
            if not json_file.exists():
                fp = _deterministic_device(out_session.stem, TDESKTOP_API_ID)
                json_meta = {
                    "app_id": TDESKTOP_API_ID,
                    "app_hash": TDESKTOP_API_HASH,
                    "device": fp["device_model"],
                    "sdk": fp["system_version"],
                    "app_version": fp["app_version"],
                    "lang_code": fp["lang_code"],
                    "system_lang_code": fp["system_lang_code"],
                    "source": "tdata_offline_convert"
                }
                with open(json_file, "w", encoding="utf-8") as jf:
                    json.dump(json_meta, jf, indent=2, ensure_ascii=False)
            skipped_cnt += 1
            continue

        try:
            tdesk = TDesktop(str(td_dir))
            if tdesk.isLoaded():
                client = await tdesk.ToTelethon(str(out_session), UseCurrentSession)
                user_id = getattr(client, "UserId", None)
                try:
                    client.session.close()
                except Exception:
                    pass

                # Автогенерация родного Desktop .json для идеального соответствия api_id 2040
                fp = _deterministic_device(out_session.stem, TDESKTOP_API_ID)
                json_meta = {
                    "app_id": TDESKTOP_API_ID,
                    "app_hash": TDESKTOP_API_HASH,
                    "device": fp["device_model"],
                    "sdk": fp["system_version"],
                    "app_version": fp["app_version"],
                    "lang_code": fp["lang_code"],
                    "system_lang_code": fp["system_lang_code"],
                    "source": "tdata_offline_convert"
                }
                with open(out_session.with_suffix(".json"), "w", encoding="utf-8") as jf:
                    json.dump(json_meta, jf, indent=2, ensure_ascii=False)

                uid_info = f" (UserID:{user_id})" if user_id else ""
                rlog(f"Сконвертировано офлайн: {td_dir.name} -> sessions/{out_session.name} + .json{uid_info}", "SUCCESS")
                converted_cnt += 1
            else:
                rlog(f"Не удалось загрузить TData из {td_dir.name}", "WARN")
        except Exception as e:
            rlog(f"Ошибка конвертации {td_dir.name}: {e}", "ERROR")

    rlog(f"Итог конвертации: новых: {converted_cnt} шт., уже было в sessions/: {skipped_cnt} шт.", "INFO")


# =============================================================================
#   INTERACTIVE ARROW TUI (CYBER SLATE — БЕЗ ENTER, СТРЕЛКИ + ХОТКЕИ)
# =============================================================================

IS_TRUECOLOR = (console.color_system == "truecolor")

UI_INDIGO = "#818cf8" if IS_TRUECOLOR else "bright_cyan"
UI_EMERALD = "#10b981" if IS_TRUECOLOR else "bright_green"
UI_AMBER = "#fbbf24" if IS_TRUECOLOR else "bright_yellow"
UI_ROSE = "#f87171" if IS_TRUECOLOR else "bright_red"
UI_TEXT = "#f1f5f9" if IS_TRUECOLOR else "bright_white"
UI_MUTED = "#94a3b8" if IS_TRUECOLOR else "white"
UI_DIM = "#64748b" if IS_TRUECOLOR else "bright_black"
UI_LINE = "#334155" if IS_TRUECOLOR else "bright_black"
UI_ROW_BG = " on #1e293b" if IS_TRUECOLOR else ""
UI_START_BG = " on #142623" if IS_TRUECOLOR else ""
UI_TAB_ACTIVE = "bold #0c0f16 on #818cf8" if IS_TRUECOLOR else "bold bright_white on blue"

# Автомаппинг русской раскладки для мгновенных хоткеев
_RU_KEY_MAP = {
    "з": "p", "й": "q", "ф": "a", "и": "b",
    "д": "l", "с": "c", "у": "e", "к": "r",
    "в": "d", "ц": "w", "ы": "s", "б": "<", "ю": ">",
    "ж": ";", "э": "'", "х": "[", "ъ": "]",
}

MODULE_GROUPS = [
    ("ОРГАНИКА В КАНАЛАХ", [
        ("1", "read_channels", "Чтение постов + ReadHistory", "Базовый просмотр 4-7 постов"),
        ("2", "simulate_search", "Имитация глобального поиска", "Запрос в поиск перед входом"),
        ("3", "fetch_media_preview", "Загрузка миниатюр CDN (thumb=0)", "~5 КБ, без расхода трафика"),
        ("4", "vote_in_polls", "Голосование в открытых опросах", "Шанс 30%, пропуск пройденных"),
    ]),
    ("АКТИВНОСТЬ И ПОДПИСКИ", [
        ("5", "subscribe_channels", "Органические подписки (шанс 20%)", "Редкие вступления в каналы"),
        ("6", "mute_after_join", "Вероятностный авто-мут (80%)", "Отключение звука после входа"),
        ("7", "leave_reactions", "Живые реакции эмодзи (30%)", "Пул из 6 базовых реакций"),
        ("8", "warm_saved_messages", "Spintax-заметка в Избранное", "Уникальный текст каждый раз"),
    ]),
    ("СЕССИИ И ДИАЛОГИ", [
        ("9", "enable_p2p", "P2P-диалоги между аккаунтами", "Требует >= 2 сессий и >= 2 IP"),
        ("a", "check_spambot", "Финальная проверка @SpamBot", "CLEAN / SPAMBLOCK / UNKNOWN"),
        ("b", "kill_other_sessions", "Сброс чужих сессий (Kill others)", "Требует отлежку 24ч+"),
    ]),
]

ALL_MODULE_ITEMS = [item for _, grp in MODULE_GROUPS for item in grp]
PRESET_SHORT_NAMES = ["День 1", "День 2", "День 3", "День 4+ P2P", "Кастом"]


def clear_screen():
    """Полная очистка буфера консоли (без наложения строк в CMD conhost.exe и Windows Terminal)"""
    try:
        os.system("cls" if os.name == "nt" else "clear")
    except Exception:
        pass
    try:
        console.clear()
    except Exception:
        pass


def read_key() -> str:
    """Кроссплатформенное мгновенное чтение клавиши (стрелки, Tab, Space, Enter, Esc, хоткеи + RU раскладка)"""
    if not sys.stdin.isatty():
        raw = input("> ").strip().lower()
        if raw == "":
            return "ENTER"
        return _RU_KEY_MAP.get(raw[:1], raw[:1])

    if os.name == "nt":
        import msvcrt
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            ext = msvcrt.getwch()
            return {
                "H": "UP",
                "P": "DOWN",
                "K": "LEFT",
                "M": "RIGHT",
                "I": "PGUP",
                "Q": "PGDN",
                "S": "DELETE",
                "R": "INSERT",
                "G": "HOME",
                "O": "END",
            }.get(ext, "")
        if ch == "\x03":
            raise KeyboardInterrupt
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == "\t":
            return "TAB"
        if ch == " ":
            return "SPACE"
        if ch == "\x1b":
            return "ESC"
        if ch == "\x08":
            return "BACKSPACE"
        low = ch.lower()
        return _RU_KEY_MAP.get(low, low)
    else:
        import tty
        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x03":
                raise KeyboardInterrupt
            if ch in ("\r", "\n"):
                return "ENTER"
            if ch == "\t":
                return "TAB"
            if ch == " ":
                return "SPACE"
            if ch == "\x1b":
                import select
                if select.select([sys.stdin], [], [], 0.05)[0]:
                    seq = sys.stdin.read(2)
                    return {
                        "[A": "UP", "[B": "DOWN", "[D": "LEFT", "[C": "RIGHT",
                        "[5~": "PGUP", "[6~": "PGDN", "[3~": "DELETE", "[2~": "INSERT"
                    }.get(seq, "ESC")
                return "ESC"
            if ch in ("\x7f", "\x08"):
                return "BACKSPACE"
            low = ch.lower()
            return _RU_KEY_MAP.get(low, low)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def count_valid_proxies(config: dict) -> int:
    """Подсчитывает количество валидных строк в proxy.txt"""
    if not PROXIES_FILE.exists():
        return 0
    try:
        ptype = config.get("proxy_type", "socks5")
        with open(PROXIES_FILE, "r", encoding="utf-8") as f:
            return sum(1 for line in f if parse_proxy_line(line, ptype) is not None)
    except Exception:
        return 0


def detect_preset_index(toggles: dict) -> int:
    """Возвращает индекс активного пресета (0..3) или 4 для 'Кастом'"""
    for idx, (_, preset_map) in enumerate(WARMUP_PRESETS):
        if all(bool(toggles.get(k, False)) == bool(v) for k, v in preset_map.items()):
            return idx
    return len(WARMUP_PRESETS)  # 4 = Кастом


def summarize_active_modules(toggles: dict) -> tuple[str, int]:
    """Возвращает короткую 1-строчную сводку активных модулей и их количество"""
    labels = [
        ("simulate_search", "Поиск"),
        ("read_channels", "Чтение"),
        ("fetch_media_preview", "CDN"),
        ("subscribe_channels", "Подписки"),
        ("mute_after_join", "Мут"),
        ("leave_reactions", "Реакции"),
        ("vote_in_polls", "Опросы"),
        ("warm_saved_messages", "Избранное"),
        ("enable_p2p", "P2P"),
        ("check_spambot", "SpamBot"),
        ("kill_other_sessions", "Kill"),
    ]
    active = [name for key, name in labels if toggles.get(key, False)]
    summary = " · ".join(active) if active else "Ничего не включено"
    return summary, len(active)


def _ru_plural(n: int, form1: str, form2: str, form5: str) -> str:
    n_abs = abs(n) % 100
    if 11 <= n_abs <= 19:
        return f"{n} {form5}"
    last = n_abs % 10
    if last == 1:
        return f"{n} {form1}"
    if 2 <= last <= 4:
        return f"{n} {form2}"
    return f"{n} {form5}"


def _ui_pad(width: int = 76) -> str:
    """Динамический отступ для центрирования интерфейса по ширине консоли"""
    term_w = console.width if (console and console.width) else 80
    return " " * max(2, (term_w - width) // 2)


def _rule_line(width: int = 76) -> str:
    pad = _ui_pad(width)
    return f"{pad}[{UI_LINE}]{'─' * width}[/{UI_LINE}]"


def render_interactive_dashboard(config: dict, analytics: dict, selected_idx: int, daily_tip: str):
    """Главный экран Вариант 3: Cyber Slate Interactive Arrow TUI"""
    toggles = config.get("toggles", {})
    workers = config.get("workers", 1)
    use_proxy = config.get("use_proxy", False)
    proxies_count = analytics["proxy_count"]
    sessions_count = analytics["sessions_count"]
    tdata_count = analytics["tdata_count"]

    preset_idx = detect_preset_index(toggles)
    summary_str, active_cnt = summarize_active_modules(toggles)
    cpr = config.get("channels_per_run", [3, 5])
    channels_cnt = analytics.get("channels_count", len(load_channels(config)))
    est_min = max(1, round(sessions_count * 1.5 / max(1, workers))) if sessions_count else 0

    clear_screen()

    # 1. Шапка + статусная строка (читаема и в 16-цветном CMD, и в TrueColor Terminal)
    if not use_proxy:
        if proxies_count > 0:
            proxy_txt = f"[bold {UI_AMBER}]ВЫКЛ ({proxies_count} в файле)[/bold {UI_AMBER}]"
        else:
            proxy_txt = f"[bold {UI_AMBER}]ВЫКЛ[/bold {UI_AMBER}]"
    else:
        if proxies_count > 0:
            proxy_txt = f"[bold {UI_EMERALD}]ВКЛ ({proxies_count})[/bold {UI_EMERALD}]"
        else:
            proxy_txt = f"[bold {UI_ROSE}]ПУСТ![/bold {UI_ROSE}]"

    w_note = " (авто-1)" if config.get("rotation_url") and use_proxy and workers > 1 else ""
    sep = f"   [{UI_LINE}]│[/{UI_LINE}]   "

    pad = _ui_pad(76)

    # 1. Шапка: по центру заголовок TelegramBox и статусная строка
    console.print()
    console.print(Align.center(f"[bold {UI_INDIGO}]TelegramBox[/bold {UI_INDIGO}]"))

    stats_line = (
        f"[{UI_DIM}]Сессии:[/{UI_DIM}] [bold {UI_TEXT}]{sessions_count}[/bold {UI_TEXT}]"
        f"{sep}[{UI_DIM}]TData:[/{UI_DIM}] [bold {UI_INDIGO}]{tdata_count}[/bold {UI_INDIGO}]"
        f"{sep}[{UI_DIM}]Прокси:[/{UI_DIM}] {proxy_txt}"
        f"{sep}[{UI_DIM}]Потоки:[/{UI_DIM}] [bold {UI_TEXT}]{workers}{w_note}[/bold {UI_TEXT}]"
    )
    console.print(Align.center(stats_line))
    console.print()

    # 2. Табы пресетов (Tab / ← →)
    tabs_parts = []
    for idx, pname in enumerate(PRESET_SHORT_NAMES):
        if idx == preset_idx:
            tabs_parts.append(f"[{UI_TAB_ACTIVE}] ● {pname} [/]")
        else:
            tabs_parts.append(f"[{UI_DIM}] {pname} [/{UI_DIM}]")
    console.print(f"{pad}[{UI_MUTED}]Режим (Tab):[/{UI_MUTED}]  " + "  ".join(tabs_parts))
    console.print(f"{pad}[{UI_MUTED}]Состав:[/{UI_MUTED}]       [{UI_DIM}]{summary_str}[/{UI_DIM}]")
    console.print()
    console.print(_rule_line(76))
    console.print()

    # 3. Интерактивный список (7 пунктов)
    w_lbl = _ru_plural(workers, "поток", "потока", "потоков")
    net_hint = (
        f"{config.get('proxy_type', 'socks5').upper()} ({proxies_count} шт) · {w_lbl}"
        if use_proxy else f"Без прокси · {w_lbl}"
    )
    start_hint = (
        f"{_ru_plural(sessions_count, 'сессия', 'сессии', 'сессий')} · ~{est_min} мин"
        if sessions_count else "нет файлов в sessions/"
    )
    tdata_hint = f"{_ru_plural(tdata_count, 'папка', 'папки', 'папок')} -> sessions/"

    menu_rows = [
        ("1", "Запустить прогрев", start_hint, True),
        ("2", "Сеть, прокси и потоки", net_hint, False),
        ("3", "Тонкая настройка модулей", f"{active_cnt} из {len(ALL_MODULE_ITEMS)} опций активно", False),
        ("4", "Редактор каналов", f"{channels_cnt} в пуле · {cpr[0]}-{cpr[1]} за запуск", False),
        ("5", "Офлайн-конвертер TData", tdata_hint, False),
        ("6", "База знаний и схема отлежки", "FAQ и антифрод-правила", False),
        ("0", "Выход", "", False),
    ]

    for idx, (key_lbl, title, hint, is_primary) in enumerate(menu_rows):
        padded_title = f"{title:<31}"
        padded_hint = f"{hint:<31}"
        if idx == selected_idx:
            if is_primary:
                console.print(
                    f"{pad}[bold {UI_EMERALD}{UI_START_BG}] »  {key_lbl}   {padded_title} [/]"
                    f"[{UI_MUTED}{UI_START_BG}] {padded_hint} [/]"
                )
            else:
                console.print(
                    f"{pad}[bold {UI_INDIGO}{UI_ROW_BG}] »  {key_lbl}   [/]"
                    f"[bold {UI_TEXT}{UI_ROW_BG}]{padded_title} [/]"
                    f"[{UI_MUTED}{UI_ROW_BG}] {padded_hint} [/]"
                )
        else:
            k_col = UI_DIM if key_lbl == "0" else UI_MUTED
            t_col = UI_MUTED if key_lbl == "0" else (UI_EMERALD if is_primary else UI_TEXT)
            console.print(
                f"{pad}    [{k_col}]{key_lbl}[/{k_col}]   [{t_col}]{padded_title}[/{t_col}]  [{UI_DIM}]{hint}[/{UI_DIM}]"
            )

    console.print()
    console.print(_rule_line(76))
    console.print(
        f"{pad}[bold {UI_INDIGO}]↑↓[/bold {UI_INDIGO}] [{UI_MUTED}]выбор[/{UI_MUTED}]  "
        f"[bold {UI_INDIGO}]←→/Tab[/bold {UI_INDIGO}] [{UI_MUTED}]режим[/{UI_MUTED}]  "
        f"[bold {UI_INDIGO}]Enter[/bold {UI_INDIGO}] [{UI_MUTED}]открыть[/{UI_MUTED}]  "
        f"[bold {UI_INDIGO}]P[/bold {UI_INDIGO}] [{UI_MUTED}]прокси[/{UI_MUTED}]  "
        f"[bold {UI_INDIGO}]1-6[/bold {UI_INDIGO}] [{UI_MUTED}]быстро[/{UI_MUTED}]  "
        f"[bold {UI_INDIGO}]Q[/bold {UI_INDIGO}] [{UI_MUTED}]выход[/{UI_MUTED}]"
    )
    console.print(f"{pad}[{UI_AMBER}]tip[/{UI_AMBER}] [{UI_DIM}]{daily_tip}[/{UI_DIM}]")


def network_menu(config: dict):
    """Интерактивное подменю: Сеть, прокси, rotation_url и потоки"""
    selected = 0
    while True:
        use_proxy = config.get("use_proxy", False)
        ptype = config.get("proxy_type", "socks5").upper()
        workers = config.get("workers", 1)
        rot_url = (config.get("rotation_url") or "").strip()
        p_cnt = count_valid_proxies(config)

        pad = _ui_pad(76)
        clear_screen()
        console.print()
        console.print(
            f"{pad}[{UI_DIM}]← Назад [0 / Esc][/{UI_DIM}]   "
            f"[bold {UI_INDIGO}]СЕТЬ, ПРОКСИ И ПОТОКИ[/bold {UI_INDIGO}]   "
            f"[{UI_DIM}](proxy.txt: {p_cnt} валидных шт.)[/{UI_DIM}]"
        )
        console.print(_rule_line(76))
        console.print()

        proxy_val = f"[bold {UI_EMERALD}]● ВКЛ[/bold {UI_EMERALD}]" if use_proxy else f"[{UI_ROSE}]○ ВЫКЛ[/{UI_ROSE}]"
        rot_short = (rot_url[:34] + "…") if len(rot_url) > 35 else (rot_url or "не задан")
        w_extra = " (будет авто-1 из-за ротации)" if rot_url and use_proxy and workers > 1 else ""

        rows = [
            ("1", "Использовать прокси (use_proxy)", proxy_val, "Берет адреса из proxy.txt"),
            ("2", "Протокол по умолчанию", f"[bold {UI_TEXT}]{ptype}[/bold {UI_TEXT}]", "SOCKS5 или HTTP"),
            ("3", "Количество потоков (воркеров)", f"[bold {UI_TEXT}]{workers}[/bold {UI_TEXT}]{w_extra}", "Нажмите для цикла 1 → 5"),
            ("4", "URL ротации мобильного прокси", f"[{UI_INDIGO}]{rich_escape(rot_short)}[/{UI_INDIGO}]", "Задать или очистить ссылку"),
            ("0", "Назад в главное меню", "", ""),
        ]

        for idx, (k, label, val, desc) in enumerate(rows):
            pad_lbl = f"{label:<33}"
            if idx == selected:
                console.print(
                    f"{pad}[bold {UI_INDIGO}{UI_ROW_BG}] » [{k}]  [/]"
                    f"[bold {UI_TEXT}{UI_ROW_BG}]{pad_lbl}[/]  {val}   [{UI_DIM}]{desc}[/{UI_DIM}]"
                )
            else:
                k_col = UI_DIM if k == "0" else UI_MUTED
                t_col = UI_MUTED if k == "0" else UI_TEXT
                console.print(
                    f"{pad}   [{k_col}][{k}][/{k_col}]  [{t_col}]{pad_lbl}[/{t_col}]  {val}   [{UI_DIM}]{desc}[/{UI_DIM}]"
                )

        console.print()
        console.print(_rule_line(76))
        console.print(
            f"{pad}[bold {UI_INDIGO}]↑↓[/bold {UI_INDIGO}] [{UI_MUTED}]выбор[/{UI_MUTED}]  "
            f"[bold {UI_INDIGO}]Space/Enter[/bold {UI_INDIGO}] [{UI_MUTED}]изменить[/{UI_MUTED}]  "
            f"[bold {UI_INDIGO}]1-4[/bold {UI_INDIGO}] [{UI_MUTED}]быстро[/{UI_MUTED}]  "
            f"[bold {UI_INDIGO}]0/Esc[/bold {UI_INDIGO}] [{UI_MUTED}]назад[/{UI_MUTED}]"
        )

        key = read_key()
        if key == "UP":
            selected = (selected - 1) % len(rows)
        elif key == "DOWN":
            selected = (selected + 1) % len(rows)
        elif key in ("0", "ESC", "q"):
            save_config(config)
            return
        else:
            action_idx = None
            if key in ("ENTER", "SPACE"):
                action_idx = selected
            elif key in ("1", "2", "3", "4"):
                action_idx = int(key) - 1
                selected = action_idx

            if action_idx == 0:
                config["use_proxy"] = not config.get("use_proxy", False)
            elif action_idx == 1:
                config["proxy_type"] = "http" if config.get("proxy_type", "socks5").lower() == "socks5" else "socks5"
            elif action_idx == 2:
                cur_w = config.get("workers", 1)
                config["workers"] = 1 if cur_w >= 5 else cur_w + 1
            elif action_idx == 3:
                console.print(f"\n  [{UI_MUTED}]Текущий rotation_url:[/{UI_MUTED}] [{UI_INDIGO}]{rich_escape(rot_url or '(пусто)')}[/{UI_INDIGO}]")
                new_url = input("  Введите новую ссылку (или '-' чтобы очистить, Enter — отмена): ").strip()
                if new_url == "-":
                    config["rotation_url"] = ""
                elif new_url:
                    config["rotation_url"] = new_url
            elif action_idx == 4:
                save_config(config)
                return
            save_config(config)


def modules_menu(config: dict):
    """Интерактивное подменю: Тонкая настройка всех 11 модулей (переводит режим в Кастом)"""
    toggles = config.setdefault("toggles", {})
    selected = 0
    key_to_idx = {item[0]: i for i, item in enumerate(ALL_MODULE_ITEMS)}

    while True:
        pad = _ui_pad(76)
        clear_screen()
        console.print()
        console.print(
            f"{pad}[{UI_DIM}]← Назад [0 / Esc][/{UI_DIM}]   "
            f"[bold {UI_INDIGO}]ТОНКАЯ НАСТРОЙКА МОДУЛЕЙ[/bold {UI_INDIGO}]   "
            f"[{UI_DIM}](переключает профиль в «Кастом»)[/{UI_DIM}]"
        )
        console.print(_rule_line(76))

        flat_idx = 0
        for group_title, items in MODULE_GROUPS:
            console.print(f"\n{pad}[bold {UI_DIM}]{group_title}[/bold {UI_DIM}]")
            for k_char, t_key, title, desc in items:
                is_on = bool(toggles.get(t_key, False))
                dot = f"[bold {UI_EMERALD}]●[/bold {UI_EMERALD}]" if is_on else f"[{UI_ROSE}]○[/{UI_ROSE}]"
                k_disp = k_char.upper()
                pad_title = f"{title:<36}"
                if flat_idx == selected:
                    t_style = f"bold {UI_TEXT}" if is_on else UI_MUTED
                    console.print(
                        f"{pad}[bold {UI_INDIGO}{UI_ROW_BG}] » [{k_disp}] [/] {dot} "
                        f"[{t_style}{UI_ROW_BG}] {pad_title} [/] [{UI_DIM}]{desc}[/{UI_DIM}]"
                    )
                else:
                    k_col = UI_EMERALD if is_on else UI_ROSE
                    t_col = UI_TEXT if is_on else UI_MUTED
                    console.print(
                        f"{pad}   [{k_col}][{k_disp}][/{k_col}]  {dot}  [{t_col}]{pad_title}[/{t_col}]  [{UI_DIM}]{desc}[/{UI_DIM}]"
                    )
                flat_idx += 1

        console.print()
        console.print(_rule_line(76))
        console.print(
            f"{pad}[bold {UI_INDIGO}]↑↓[/bold {UI_INDIGO}] [{UI_MUTED}]выбор[/{UI_MUTED}]  "
            f"[bold {UI_INDIGO}]Space/Enter[/bold {UI_INDIGO}] [{UI_MUTED}]вкл/выкл[/{UI_MUTED}]  "
            f"[bold {UI_INDIGO}]1-9/A/B[/bold {UI_INDIGO}] [{UI_MUTED}]быстро[/{UI_MUTED}]  "
            f"[bold {UI_INDIGO}]0/Esc[/bold {UI_INDIGO}] [{UI_MUTED}]сохранить и назад[/{UI_MUTED}]"
        )

        key = read_key()
        if key == "UP":
            selected = (selected - 1) % len(ALL_MODULE_ITEMS)
        elif key == "DOWN":
            selected = (selected + 1) % len(ALL_MODULE_ITEMS)
        elif key in ("SPACE", "ENTER"):
            t_key = ALL_MODULE_ITEMS[selected][1]
            toggles[t_key] = not toggles.get(t_key, False)
            save_config(config)
        elif key in key_to_idx:
            selected = key_to_idx[key]
            t_key = ALL_MODULE_ITEMS[selected][1]
            toggles[t_key] = not toggles.get(t_key, False)
            save_config(config)
        elif key in ("0", "ESC", "q"):
            save_config(config)
            return


def channel_editor(config: dict):
    """Интерактивный редактор базы channels.txt со стрелочной пагинацией (20 каналов/стр)"""
    page = 0
    per_page = 20
    status_msg = ""
    status_color = UI_MUTED

    while True:
        channels = load_channels(config)
        cpr = config.setdefault("channels_per_run", [3, 5])
        total = len(channels)
        total_pages = max(1, (total + per_page - 1) // per_page)
        page = max(0, min(page, total_pages - 1))

        start_i = page * per_page
        chunk = channels[start_i:start_i + per_page]

        pad = _ui_pad(76)
        clear_screen()
        console.print()
        console.print(
            f"{pad}[{UI_DIM}]← Назад [Esc / 0][/{UI_DIM}]   "
            f"[bold {UI_INDIGO}]БАЗА КАНАЛОВ (channels.txt)[/bold {UI_INDIGO}]   "
            f"[{UI_DIM}](всего: {total} · стр. {page + 1}/{total_pages} · запуск: {cpr[0]}-{cpr[1]})[/{UI_DIM}]"
        )
        console.print(_rule_line(76))
        console.print()

        # Компактный вывод страницы в 2 колонки по 10 строк
        half = (len(chunk) + 1) // 2
        for i in range(half):
            left_num = start_i + i + 1
            left_txt = f"[{UI_DIM}]{left_num:>3}.[/{UI_DIM}] [{UI_TEXT}]@{rich_escape(chunk[i]):<26}[/{UI_TEXT}]"
            right_i = i + half
            if right_i < len(chunk):
                right_num = start_i + right_i + 1
                right_txt = f"[{UI_DIM}]{right_num:>3}.[/{UI_DIM}] [{UI_TEXT}]@{rich_escape(chunk[right_i])}[/{UI_TEXT}]"
            else:
                right_txt = ""
            console.print(f"{pad}  {left_txt}   {right_txt}")

        console.print()
        console.print(_rule_line(76))

        if status_msg:
            console.print(f"{pad}[{status_color}]{status_msg}[/{status_color}]")
            console.print()
            status_msg = ""

        console.print(
            f"{pad}[bold {UI_INDIGO}]← / →[/bold {UI_INDIGO}] [{UI_MUTED}]листать страницы[/{UI_MUTED}]   "
            f"[bold {UI_EMERALD}]+[/bold {UI_EMERALD}] [{UI_MUTED}]добавить канал[/{UI_MUTED}]   "
            f"[bold {UI_ROSE}]-[/bold {UI_ROSE}] [{UI_MUTED}]удалить[/{UI_MUTED}]   "
            f"[bold {UI_AMBER}]L[/bold {UI_AMBER}] [{UI_MUTED}]лимит[/{UI_MUTED}]   "
            f"[bold {UI_DIM}]Esc / 0[/bold {UI_DIM}] [{UI_MUTED}]назад[/{UI_MUTED}]"
        )

        key = read_key()

        # 1. Листание страниц (Стрелки ← / →, A / D, Ф / В, PageUp / PageDown, ↑ / ↓)
        if key in ("RIGHT", "d", "в", "PGDN", ">", ".", "DOWN"):
            page = (page + 1) % total_pages
        elif key in ("LEFT", "a", "ф", "PGUP", "<", ",", "UP"):
            page = (page - 1) % total_pages

        # 2. Добавление канала (+ или =)
        elif key in ("+", "=", "INSERT"):
            console.print()
            try:
                new_ch = input("  [+] Введите @канал или ссылку (Enter для отмены) > ").strip()
            except (KeyboardInterrupt, EOFError):
                new_ch = ""
            if new_ch:
                clean = new_ch.replace("https://t.me/", "").replace("t.me/", "").replace("@", "").strip()
                if clean:
                    append_channel_to_file(clean)
                    status_msg = f"[+] Канал @{clean} успешно добавлен в channels.txt!"
                    status_color = UI_EMERALD
                    total = len(load_channels(config))
                    total_pages = max(1, (total + per_page - 1) // per_page)
                    page = total_pages - 1  # перейти на последнюю страницу, где новый канал

        # 3. Удаление канала (- или DELETE)
        elif key in ("-", "_", "DELETE"):
            console.print()
            try:
                del_raw = input(f"  [-] Введите номер канала для удаления (1..{total}, Enter для отмены) > ").strip()
            except (KeyboardInterrupt, EOFError):
                del_raw = ""
            if del_raw.isdigit():
                num = int(del_raw)
                if 1 <= num <= len(channels):
                    removed = channels[num - 1]
                    remove_channel_from_file(removed)
                    status_msg = f"[-] Канал #{num} (@{removed}) удален из базы!"
                    status_color = UI_ROSE

        # 4. Настройка лимитов (L / Д)
        elif key in ("l", "д"):
            console.print()
            try:
                lim_raw = input(f"  [L] Лимит каналов за запуск (текущий {cpr[0]}-{cpr[1]}, например 3-5) > ").strip()
            except (KeyboardInterrupt, EOFError):
                lim_raw = ""
            if lim_raw:
                parts = lim_raw.replace(" ", "").split("-")
                try:
                    lo = int(parts[0])
                    hi = int(parts[1]) if len(parts) > 1 else lo
                    if 1 <= lo <= hi:
                        config["channels_per_run"] = [lo, hi]
                        save_config(config)
                        status_msg = f"[L] Лимит успешно обновлен: {lo}-{hi} каналов за запуск"
                        status_color = UI_AMBER
                except (ValueError, IndexError):
                    pass

        # 5. Выход назад
        elif key in ("0", "ESC", "q", "й", "ENTER", "BACKSPACE"):
            save_config(config)
            break


def show_rules_and_faq():
    """Справочник, FAQ и схема 4-дневной отлежки (Cyber Slate)"""
    pad = _ui_pad(76)
    clear_screen()
    console.print()
    console.print(f"{pad}[{UI_DIM}]← Назад [любая клавиша][/{UI_DIM}]   [bold {UI_INDIGO}]БАЗА ЗНАНИЙ, СХЕМА ОТЛЕЖКИ И FAQ[/bold {UI_INDIGO}]")
    console.print(_rule_line(76))
    console.print()

    table_files = Table(title=f"[bold {UI_TEXT}]1. Папки и расходники[/bold {UI_TEXT}]", border_style=UI_LINE, header_style=f"bold {UI_INDIGO}")
    table_files.add_column("Тип файла", style=UI_TEXT, width=26)
    table_files.add_column("Путь", style=UI_EMERALD, width=16)
    table_files.add_column("Примечание", style=UI_MUTED)

    table_files.add_row("Сессии Telethon", "sessions/", "Готовые .session. Отпечаток закрепляется за сессией навсегда.")
    table_files.add_row("JSON с маркета", "sessions/", "Рядом с .session (phone.session + phone.json) — родной API и устройство.")
    table_files.add_row("Папки TData", "tdatas/", "Пункт [5] — офлайн-конвертация в .session + Desktop .json без утечки IP.")
    table_files.add_row("База каналов", "channels.txt", "160+ проверенных публичных каналов. Докидывайте свои построчно.")
    table_files.add_row("Прокси SOCKS5/HTTP", "proxy.txt", "ip:port:user:pass или socks5://user:pass@ip:port. Включается клавишей [P].")
    console.print(table_files)
    console.print()

    table_warm = Table(title=f"[bold {UI_TEXT}]2. Схема 4-дневной отлежки (переключается через Tab)[/bold {UI_TEXT}]", border_style=UI_LINE, header_style=f"bold {UI_INDIGO}")
    table_warm.add_column("Этап", style=f"bold {UI_AMBER}", width=18)
    table_warm.add_column("Действия", style=UI_TEXT, width=44)
    table_warm.add_column("Режим", style=UI_INDIGO)

    table_warm.add_row("День 1 (Вход / Лайт)", "Поиск + 1 заметка в Избранное + чтение постов.", "День 1")
    table_warm.add_row("День 2 (Чтение + Опросы)", "Поиск + чтение 3-5 каналов + CDN + голос в опросах.", "День 2")
    table_warm.add_row("День 3 (Прогрев + Реакции)", "Чтение + подписки (20%) + мут (80%) + эмодзи + SpamBot.", "День 3")
    table_warm.add_row("День 4+ (Траст + P2P)", "Полный цикл + Spintax P2P диалоги пар + SpamBot.", "День 4+ P2P")
    console.print(table_warm)
    console.print()

    console.print(
        f"  [bold {UI_INDIGO}]Антифрод:[/bold {UI_INDIGO}]\n"
        f"  [{UI_MUTED}]• api_id 2040 (TData/Desktop) использует строго Desktop-отпечатки, Android (6/21724) — смартфоны.\n"
        f"  • Spintax генерирует уникальные заметки и P2P-диалоги — антифрод не видит общую сигнатуру.\n"
        f"  • При указании rotation_url софт автоматически ограничивает запуск до 1 потока.\n"
        f"  • Все логи дублируются в папку logs/telegrambox_YYYY-MM-DD.log.\n"
        f"  • Софт создан для личного удобства и автоматизации рутины. Всегда проверяйте прокси и начинайте с малых пачек.[/{UI_MUTED}]"
    )
    console.print()
    console.print(f"  [{UI_DIM}]Нажмите любую клавишу для возврата в главное меню...[/{UI_DIM}]")
    read_key()


def export_lolz_report(run_stats: dict, total_sessions: int):
    """Генерация отчета в BB-кодах для Lolzteam (корректно различает CLEAN / SPAMBLOCK / UNKNOWN)"""
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    bb_text = f"""[QUOTE][B]Отчет работы TelegramBox от {now}[/B]
Всего сессий в очереди: {total_sessions}
Успешно прогрето: [COLOR=rgb(65, 168, 95)][B]{run_stats['valid']} шт.[/B][/COLOR]
Отлетело / невалид: [COLOR=rgb(235, 107, 86)][B]{run_stats['dead']} шт.[/B][/COLOR]
Ошибок сети / FloodWait: [COLOR=rgb(250, 197, 28)][B]{run_stats['errors']} шт.[/B][/COLOR]

[B]Статусы аккаунтов (@SpamBot):[/B]
[LIST]
"""
    for sname, sres in run_stats.get("spambot_results", {}).items():
        if sres == "CLEAN":
            color, icon = "rgb(65, 168, 95)", "✅"
        elif sres == "SPAMBLOCK":
            color, icon = "rgb(235, 107, 86)", "❌"
        else:
            color, icon = "rgb(250, 197, 28)", "⚠️"
        bb_text += f"[*] [B]{sname}[/B]: [COLOR={color}]{sres} {icon}[/COLOR]\n"

    bb_text += "[/LIST][/QUOTE]\n"

    try:
        with open(REPORT_FILE, "w", encoding="utf-8") as f:
            f.write(bb_text)
        rlog("Отчет в BB-кодах сохранен в: report_lolz.txt (готов к публикации)", "SUCCESS")
    except Exception:
        pass


async def async_main():
    config = load_config()
    SESSIONS_DIR.mkdir(exist_ok=True)
    TDATAS_DIR.mkdir(exist_ok=True)
    DEAD_DIR.mkdir(exist_ok=True)
    LOGS_DIR.mkdir(exist_ok=True)

    daily_tip = random.choice(TIPS_POOL)
    selected_idx = 0
    menu_count = 7  # 1..6 + 0

    while True:
        session_files = list(SESSIONS_DIR.glob("*.session"))
        json_files = list(SESSIONS_DIR.glob("*.json"))
        tdata_dirs = [d for d in TDATAS_DIR.glob("*") if d.is_dir()]
        proxies_count = count_valid_proxies(config)

        analytics = {
            "sessions_count": len(session_files),
            "json_count": len(json_files),
            "tdata_count": len(tdata_dirs),
            "proxy_count": proxies_count,
            "channels_count": len(load_channels(config)),
        }

        render_interactive_dashboard(config, analytics, selected_idx, daily_tip)
        key = read_key()
        toggles = config.setdefault("toggles", {})

        # Навигация стрелками
        if key == "UP":
            selected_idx = (selected_idx - 1) % menu_count
            continue
        elif key == "DOWN":
            selected_idx = (selected_idx + 1) % menu_count
            continue

        # Переключение пресета по Tab / ← / →
        elif key in ("TAB", "RIGHT", "LEFT"):
            cur_p = detect_preset_index(toggles)
            if key == "LEFT":
                next_p = (cur_p - 1) % len(WARMUP_PRESETS) if cur_p < len(WARMUP_PRESETS) else len(WARMUP_PRESETS) - 1
            else:
                next_p = (cur_p + 1) % len(WARMUP_PRESETS) if cur_p < len(WARMUP_PRESETS) else 0
            _, preset_toggles = WARMUP_PRESETS[next_p]
            toggles.update(preset_toggles)
            save_config(config)
            continue

        # Быстрое переключение прокси клавишей P
        elif key == "p":
            config["use_proxy"] = not config.get("use_proxy", False)
            save_config(config)
            continue

        # Быстрый выход
        elif key in ("q", "ESC", "0"):
            save_config(config)
            console.print(f"\n  [{UI_MUTED}]Выход из программы.[/{UI_MUTED}]")
            return

        # Выбор действия (Enter или цифры 1–6)
        action = None
        if key in ("ENTER", "SPACE"):
            action = selected_idx
        elif key in ("1", "2", "3", "4", "5", "6"):
            action = int(key) - 1
            selected_idx = action

        if action == 0:  # Запустить прогрев
            save_config(config)
            if not session_files:
                rlog("В папке sessions/ нет ни одного .session! Положите аккаунты или нажмите [5] для конвертации TData.", "WARN")
                console.print(f"  [{UI_DIM}]Нажмите любую клавишу для возврата в меню...[/{UI_DIM}]")
                read_key()
                continue
            break
        elif action == 1:  # Сеть, прокси и потоки
            network_menu(config)
        elif action == 2:  # Тонкие настройки модулей
            modules_menu(config)
        elif action == 3:  # Редактор каналов
            channel_editor(config)
        elif action == 4:  # Офлайн-конвертер TData
            clear_screen()
            console.print()
            await convert_all_tdatas()
            console.print(f"\n  [{UI_DIM}]Нажмите любую клавишу для возврата в меню...[/{UI_DIM}]")
            read_key()
        elif action == 5:  # База знаний и FAQ
            show_rules_and_faq()
        elif action == 6:  # Выход
            save_config(config)
            console.print(f"\n  [{UI_MUTED}]Выход из программы.[/{UI_MUTED}]")
            return

    # Парсинг прокси с отсевом битых строк
    proxies = []
    if config.get("use_proxy", False):
        if PROXIES_FILE.exists():
            with open(PROXIES_FILE, "r", encoding="utf-8") as f:
                for ln_num, line in enumerate(f, 1):
                    raw = line.strip()
                    if not raw or raw.startswith("#"):
                        continue
                    p = parse_proxy_line(raw, config.get("proxy_type", "socks5"))
                    if p:
                        proxies.append(p)
                    else:
                        rlog(f"Пропуск некорректной строки #{ln_num} в proxy.txt", "WARN")
        if not proxies:
            rlog("Включен режим use_proxy, но валидных прокси не найдено! Остановка ради защиты вашего IP.", "ERROR")
            console.print(f"\n  [{UI_DIM}]Нажмите любую клавишу для выхода...[/{UI_DIM}]")
            read_key()
            return

    run_stats = {"valid": 0, "dead": 0, "errors": 0, "spambot_results": {}}

    pad = _ui_pad(76)
    clear_screen()
    console.print()
    console.print(_rule_line(76))
    console.print(f"{pad}[bold {UI_INDIGO}]TelegramBox[/bold {UI_INDIGO}]  [{UI_MUTED}]Запуск задач · сессий в очереди: {len(session_files)}[/{UI_MUTED}]")
    console.print(_rule_line(76))
    console.print()

    # 1. P2P модуль
    toggles = config.get("toggles", {})
    if toggles.get("enable_p2p", False) and len(session_files) >= 2:
        await run_p2p_mesh(session_files, config, proxies)
        await asyncio.sleep(5)

    # 2. Общий пул воркеров (авто-защита от race condition при rotation_url)
    workers = config.get("workers", 1)
    rotation_url = (config.get("rotation_url") or "").strip()
    if rotation_url and config.get("use_proxy", False) and workers > 1:
        rlog("Задан rotation_url мобильного прокси: принудительно включен 1 поток, чтобы не рвать чужие соединения!", "WARN")
        workers = 1

    sem = asyncio.Semaphore(workers)
    between_sess = config.get("delays", {}).get("between_sessions", [10, 25])
    total_s = len(session_files)
    dead_channels: set[str] = set()

    async def worker_task(idx, sess_path):
        if workers > 1 and idx > 1:
            await asyncio.sleep(random.uniform(1.5, 4.0) * min(idx - 1, workers))

        async with sem:
            th_id = f"{idx}/{total_s}"
            if rotation_url and config.get("use_proxy", False):
                await trigger_proxy_rotation(rotation_url, th_id)
            cur_proxy = proxies[(idx - 1) % len(proxies)] if proxies else None
            await organic_warm_single(sess_path, config, cur_proxy, run_stats, th_id, dead_channels=dead_channels)

            if idx < total_s:
                pause_sec = random.uniform(*between_sess)
                rlog(f"Пауза перед следующей сессией: {pause_sec:.1f} сек...", "INFO", th_id)
                await asyncio.sleep(pause_sec)

    tasks = [worker_task(i, p) for i, p in enumerate(session_files, 1)]
    await asyncio.gather(*tasks)

    # 3. Финальный отчет (Cyber Slate)
    console.print()
    rep_table = Table(title=f"[bold {UI_TEXT}]ИТОГОВЫЙ ОТЧЕТ ПРОГРЕВА[/bold {UI_TEXT}]", border_style=UI_LINE, header_style=f"bold {UI_INDIGO}")
    rep_table.add_column("Показатель", style=UI_MUTED)
    rep_table.add_column("Результат", style=f"bold {UI_TEXT}")

    rep_table.add_row("Всего обработано сессий", f"{total_s} шт.")
    rep_table.add_row("Успешно прогрето", f"[bold {UI_EMERALD}]{run_stats['valid']} шт.[/bold {UI_EMERALD}]")
    rep_table.add_row("Мертвые / Отлетели", f"[bold {UI_ROSE}]{run_stats['dead']} шт.[/bold {UI_ROSE}]")
    rep_table.add_row("Ошибок сети / FloodWait", f"[bold {UI_AMBER}]{run_stats['errors']} шт.[/bold {UI_AMBER}]")
    console.print(rep_table)

    if run_stats["spambot_results"]:
        console.print()
        sb_table = Table(title=f"[bold {UI_TEXT}]СТАТУСЫ @SpamBot[/bold {UI_TEXT}]", border_style=UI_LINE, header_style=f"bold {UI_INDIGO}")
        sb_table.add_column("Сессия", style=UI_TEXT)
        sb_table.add_column("Статус", style="bold")

        for sname, sres in run_stats["spambot_results"].items():
            if sres == "CLEAN":
                color_res = f"[{UI_EMERALD}]● CLEAN (Чистый)[/{UI_EMERALD}]"
            elif sres == "SPAMBLOCK":
                color_res = f"[{UI_ROSE}]× SPAMBLOCK[/{UI_ROSE}]"
            else:
                color_res = f"[{UI_AMBER}]! UNKNOWN (Нет ответа)[/{UI_AMBER}]"
            sb_table.add_row(rich_escape(sname), color_res)
        console.print(sb_table)

    export_lolz_report(run_stats, total_s)
    console.print(f"\n  [bold {UI_EMERALD}]● Готово![/bold {UI_EMERALD}] [{UI_MUTED}]Логи: logs/ · Отчет: report_lolz.txt · Нажмите любую клавишу для выхода...[/{UI_MUTED}]")
    read_key()


if __name__ == "__main__":
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        console.print(f"\n  [{UI_AMBER}]Остановлено пользователем.[/{UI_AMBER}]")
