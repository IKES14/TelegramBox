#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Офлайн-конвертер папок TData в Telethon .session + Desktop .json (без утечки IP)
"""
import sys
import json
import hashlib
import asyncio
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    from opentele.td import TDesktop
    from opentele.api import UseCurrentSession
except ImportError:
    print("[-] Ошибка: библиотека opentele не установлена!")
    print("[i] Установите: pip install -r requirements-tdata.txt")
    sys.exit(1)

TDESKTOP_API_ID = 2040
TDESKTOP_API_HASH = "b18441a1ff607e10a989891a5462e627"

DESKTOP_PROFILES = [
    {"device": "Desktop", "sdk": "Windows 11", "app_version": "5.6.3 x64", "lang_code": "ru", "system_lang_code": "ru-RU"},
    {"device": "PC 64bit", "sdk": "Windows 10", "app_version": "5.5.5 x64", "lang_code": "ru", "system_lang_code": "ru-RU"},
    {"device": "ASUS ROG Strix G16", "sdk": "Windows 11", "app_version": "5.6.2 x64", "lang_code": "en", "system_lang_code": "en-US"},
]


async def convert(tdata_path: str, output_session: str) -> bool:
    out_path = Path(output_session)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Офлайн-конвертация (без сети): {tdata_path} -> {out_path}")

    tdesk = TDesktop(tdata_path)
    if not tdesk.isLoaded():
        print("[-] Не удалось прочитать tdata папку!")
        return False

    client = await tdesk.ToTelethon(str(out_path), UseCurrentSession)
    user_id = getattr(client, "UserId", None)
    try:
        client.session.close()
    except Exception:
        pass

    # Автогенерация родного Desktop .json для api_id 2040
    digest = int(hashlib.md5(out_path.stem.encode("utf-8")).hexdigest(), 16)
    fp = DESKTOP_PROFILES[digest % len(DESKTOP_PROFILES)]
    json_meta = {
        "app_id": TDESKTOP_API_ID,
        "app_hash": TDESKTOP_API_HASH,
        **fp,
        "source": "tdata_offline_convert"
    }
    with open(out_path.with_suffix(".json"), "w", encoding="utf-8") as jf:
        json.dump(json_meta, jf, indent=2, ensure_ascii=False)

    uid_str = f" (UserID: {user_id})" if user_id else ""
    print(f"[+] Успешно сконвертировано офлайн: {out_path} + {out_path.with_suffix('.json').name}{uid_str}")
    return True


if __name__ == "__main__":
    default_in = r"tdatas\tdata" if Path(r"tdatas\tdata").exists() else "tdatas"
    tdata_dir = sys.argv[1] if len(sys.argv) > 1 else default_in
    out_file = sys.argv[2] if len(sys.argv) > 2 else r"sessions\converted.session"
    asyncio.run(convert(tdata_dir, out_file))
