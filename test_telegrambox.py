#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Автоматизированный тестовый комплекс для проверки telegram_box.py и convert_tdata.py
"""

import sys
import tempfile
import py_compile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(PROJECT_DIR))


class TestTelegramBox(unittest.IsolatedAsyncioTestCase):

    def test_01_syntax_compilation(self):
        """Проверка компиляции всех скриптов без синтаксических ошибок"""
        for fname in ("telegram_box.py", "convert_tdata.py"):
            script_path = PROJECT_DIR / fname
            self.assertTrue(script_path.exists(), f"{fname} не найден!")
            py_compile.compile(str(script_path), doraise=True)
        print("\n[V] Синтаксис telegram_box.py и convert_tdata.py идеален")

    def test_02_config_structure_and_migration(self):
        """Проверка структуры config.json и мягкой миграции"""
        import telegram_box
        config = telegram_box.load_config()
        self.assertIsInstance(config, dict)
        for key in ("api_id", "api_hash", "use_proxy", "channels", "channels_per_run", "toggles", "delays"):
            self.assertIn(key, config, f"Ключ {key} отсутствует в конфиге!")
        self.assertGreaterEqual(len(telegram_box.load_channels(config)), 100)
        self.assertIn("mute_chance_percent", config["toggles"])
        self.assertIn("between_sessions", config["delays"])

        # Тест мягкой миграции старого конфига
        merged = telegram_box._deep_merge_defaults({"workers": 3, "toggles": {"enable_p2p": True}}, config)
        self.assertEqual(merged["workers"], 3)
        self.assertTrue(merged["toggles"]["enable_p2p"])
        self.assertIn("mute_chance_percent", merged["toggles"])
        print("[V] Конфигурация и миграция валидны")

    def test_03_proxy_parser_resilience(self):
        """Проверка парсера прокси на валидных, сложных и битых строках"""
        import telegram_box

        p1 = telegram_box.parse_proxy_line("192.168.1.1:8080")
        self.assertEqual((p1["addr"], p1["port"]), ("192.168.1.1", 8080))

        p2 = telegram_box.parse_proxy_line("10.0.0.1:1080:admin:secret123")
        self.assertEqual((p2["username"], p2["password"]), ("admin", "secret123"))

        # URL со слешем на конце и двоеточием в пароле
        p3 = telegram_box.parse_proxy_line("socks5://log1:pa:ss1@45.12.33.1:9999/")
        self.assertIsNotNone(p3)
        self.assertEqual(p3["addr"], "45.12.33.1")
        self.assertEqual(p3["port"], 9999)
        self.assertEqual(p3["password"], "pa:ss1")

        # Битые и пустые строки не должны кидать исключения
        for bad in ("", "   ", "# comment", "1.2.3.4:notaport", "1.2.3.4:99999", "socks5://broken", "justtext"):
            self.assertIsNone(telegram_box.parse_proxy_line(bad))
        print("[V] Парсер прокси отказоустойчив ко всем форматам и мусору")

    def test_04_fingerprints_and_determinism(self):
        """Проверка согласованности api_id <-> устройство и постоянства отпечатка"""
        import telegram_box

        fake_sess = PROJECT_DIR / "nonexistent_account_999.session"

        # 2040 -> строго Desktop
        meta_desk_1 = telegram_box.get_session_meta(fake_sess, {"api_id": 2040, "api_hash": "h"})
        meta_desk_2 = telegram_box.get_session_meta(fake_sess, {"api_id": 2040, "api_hash": "h"})
        desktop_models = {d["device_model"] for d in telegram_box.DESKTOP_DEVICES}
        self.assertIn(meta_desk_1["device_model"], desktop_models)
        # Детерминизм: два вызова дают строго одинаковое устройство (нет device mismatch!)
        self.assertEqual(meta_desk_1["device_model"], meta_desk_2["device_model"])
        self.assertEqual(meta_desk_1["app_version"], meta_desk_2["app_version"])

        # 6 -> строго Android
        meta_mob = telegram_box.get_session_meta(fake_sess, {"api_id": 6, "api_hash": "h"})
        android_models = {d["device_model"] for d in telegram_box.ANDROID_DEVICES}
        self.assertIn(meta_mob["device_model"], android_models)
        print("[V] Отпечатки согласованы с api_id (Desktop/Android) и постоянны для сессии")

    def test_05_spintax_engine(self):
        """Проверка Spintax-генератора"""
        import telegram_box
        outputs = {telegram_box.render_spintax(telegram_box.SAVED_NOTES_TEMPLATES[0]) for _ in range(30)}
        self.assertGreater(len(outputs), 3)
        for out in outputs:
            self.assertNotIn("{", out)
            self.assertNotIn("}", out)
            self.assertNotIn("|", out)
        print("[V] Spintax-движок генерирует уникальные фразы без артефактов")

    @patch("asyncio.sleep", new_callable=AsyncMock)
    @patch("telegram_box.TelegramClient")
    async def test_06_mocked_warming_flow_full(self, mock_client_cls, mock_sleep):
        """Полный Dry-Run: ReadHistory, CDN thumb=0, Telethon 1.45 TextWithEntities poll, Rich escape"""
        import telegram_box

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock()
        mock_client.disconnect = AsyncMock()
        mock_client.is_user_authorized = AsyncMock(return_value=True)
        mock_client.get_dialogs = AsyncMock(return_value=[])
        mock_client.send_message = AsyncMock()
        mock_client.send_read_acknowledge = AsyncMock()
        mock_client.download_media = AsyncMock()

        # Ник со спецсимволами Rich markup ([VIP]) для проверки защиты от MarkupError
        mock_me = SimpleNamespace(id=123456789, first_name="[VIP] Ivan [/red]", username="ivan_warm", phone="79991234567")
        mock_client.get_me = AsyncMock(return_value=mock_me)

        mock_entity = MagicMock()
        mock_client.get_entity = AsyncMock(return_value=mock_entity)

        # Сообщение с фото (CDN) и опросом в формате Telethon 1.45 (TextWithEntities)
        fake_answer = SimpleNamespace(text=SimpleNamespace(text="Да, огонь!"), option=b"0")
        fake_poll = SimpleNamespace(
            poll=SimpleNamespace(closed=False, answers=[fake_answer]),
            results=SimpleNamespace(results=[])
        )
        mock_reacts = SimpleNamespace(results=[SimpleNamespace(reaction=SimpleNamespace(emoticon="👍"))])
        mock_msg1 = SimpleNamespace(id=101, message="Пост 1", media=True, photo=True, document=None, poll=fake_poll, reactions=mock_reacts)
        mock_msg2 = SimpleNamespace(id=102, message="Пост 2", media=None, photo=None, document=None, poll=None, reactions=mock_reacts)
        mock_client.get_messages = AsyncMock(return_value=[mock_msg1, mock_msg2])
        mock_client.side_effect = AsyncMock(return_value=MagicMock())
        mock_client_cls.return_value = mock_client

        test_cfg = {
            "api_id": 2040,
            "api_hash": "test_hash",
            "channels_per_run": [1, 1],
            "channels": ["test_channel"],
            "toggles": {
                "read_channels": True,
                "simulate_search": True,
                "fetch_media_preview": True,
                "vote_in_polls": True,
                "subscribe_channels": True,
                "subscription_chance_percent": 100,
                "mute_after_join": True,
                "mute_chance_percent": 100,
                "leave_reactions": True,
                "reaction_chance_percent": 100,
                "reactions_pool": ["👍"],
                "warm_saved_messages": True,
                "check_spambot": False,
                "kill_other_sessions": False
            },
            "delays": {
                "between_channels": [0.01, 0.02],
                "between_sessions": [0.01, 0.02],
                "typing_duration": [0.01, 0.02]
            }
        }

        stats = {"valid": 0, "dead": 0, "errors": 0, "spambot_results": {}}
        fake_session = PROJECT_DIR / "red.session"  # Имя 'red' проверяет защиту от Rich тега [red]
        await telegram_box.organic_warm_single(fake_session, test_cfg, proxy_dict=None, stats=stats)

        mock_client.connect.assert_awaited_once()
        mock_client.get_dialogs.assert_awaited_once()
        # Проверяем подгрузку контактов при открытии клиента (GetContactsRequest)
        from telethon.tl.functions.contacts import GetContactsRequest
        self.assertTrue(
            any(isinstance(c.args[0], GetContactsRequest) for c in mock_client.await_args_list if c.args),
            "При старте клиента не был вызван GetContactsRequest!"
        )
        mock_client.send_message.assert_awaited_with("me", unittest.mock.ANY)
        mock_client.get_entity.assert_awaited_with("test_channel")
        mock_client.send_read_acknowledge.assert_awaited_once_with(mock_entity, max_id=101)
        mock_client.download_media.assert_awaited_once()
        # Проверяем, что качается именно легкая миниатюра thumb=0, а не thumb=-1!
        _, dl_kwargs = mock_client.download_media.call_args
        self.assertEqual(dl_kwargs.get("thumb"), 0)
        mock_client.disconnect.assert_awaited_once()
        self.assertEqual(stats["valid"], 1)
        print("[V] Полный Dry-Run (get_dialogs, ReadHistory, thumb=0, Rich escape) пройден на 100%")

    @patch("asyncio.sleep", new_callable=AsyncMock)
    async def test_07_spambot_checker_edge_cases(self, mock_sleep):
        """Проверка @SpamBot: не путает со своим /start, различает CLEAN / SPAMBLOCK / UNKNOWN"""
        import telegram_box

        mock_client = AsyncMock()
        mock_client.get_entity = AsyncMock(return_value=MagicMock())
        mock_client.send_message = AsyncMock(return_value=SimpleNamespace(id=50))

        # Кейс 1: бот не ответил (в истории только наш /start с out=True) -> UNKNOWN, НЕ SPAMBLOCK!
        mock_client.get_messages = AsyncMock(return_value=[SimpleNamespace(id=50, out=True, message="/start")])
        res_timeout = await telegram_box.check_spambot_status(mock_client, "sess1")
        self.assertEqual(res_timeout, "UNKNOWN")

        # Кейс 2: бот ответил, что аккаунт чистый
        mock_client.get_messages = AsyncMock(return_value=[
            SimpleNamespace(id=51, out=False, message="Good news, no limits are currently applied to your account."),
            SimpleNamespace(id=50, out=True, message="/start")
        ])
        res_clean = await telegram_box.check_spambot_status(mock_client, "sess1")
        self.assertEqual(res_clean, "CLEAN")

        # Кейс 3: спамблок
        mock_client.get_messages = AsyncMock(return_value=[
            SimpleNamespace(id=52, out=False, message="Ваш аккаунт ограничен до 20 ноября."),
            SimpleNamespace(id=50, out=True, message="/start")
        ])
        res_block = await telegram_box.check_spambot_status(mock_client, "sess1")
        self.assertEqual(res_block, "SPAMBLOCK")
        print("[V] Чекер @SpamBot корректно различает CLEAN / SPAMBLOCK / UNKNOWN")

    def test_08_dead_session_cleanup_moves_json_and_overwrites(self):
        """Проверка move_to_dead: переносит .session + .json и не падает на Windows при дубле"""
        import telegram_box

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            sess_dir = tmp_root / "sessions"
            dead_dir = tmp_root / "dead_sessions"
            sess_dir.mkdir()
            dead_dir.mkdir()

            s_file = sess_dir / "acc1.session"
            j_file = sess_dir / "acc1.json"
            s_file.write_text("new_session", encoding="utf-8")
            j_file.write_text('{"app_id": 2040}', encoding="utf-8")
            # Создаем заранее существующий файл в dead_sessions (ловушка Windows rename!)
            (dead_dir / "acc1.session").write_text("old_dead", encoding="utf-8")

            with patch.object(telegram_box, "DEAD_DIR", dead_dir):
                telegram_box.move_to_dead(s_file)

            self.assertFalse(s_file.exists())
            self.assertFalse(j_file.exists())
            self.assertTrue((dead_dir / "acc1.session").exists())
            self.assertTrue((dead_dir / "acc1.json").exists())
            self.assertEqual((dead_dir / "acc1.session").read_text(encoding="utf-8"), "new_session")
        print("[V] Перенос мертвых сессий (включая .json и перезапись на Windows) работает безупречно")

    @patch("telegram_box.TelegramClient")
    async def test_09_p2p_single_proxy_guard(self, mock_client_cls):
        """Проверка защиты P2P от переписки двух аккаунтов с одного прокси IP"""
        import telegram_box
        fake_files = [PROJECT_DIR / "a.session", PROJECT_DIR / "b.session"]
        cfg = {"use_proxy": True}
        single_proxy = [{"proxy_type": "socks5", "addr": "1.2.3.4", "port": 1080}]

        await telegram_box.run_p2p_mesh(fake_files, cfg, proxies=single_proxy)
        # Клиенты вообще не должны создаваться при 1 прокси!
        mock_client_cls.assert_not_called()
        print("[V] Антифрод-защита P2P от 1 прокси на пару работает корректно")

    def test_10_interactive_tui_helpers(self):
        """Проверка пресетов, склонений и рендера Interactive Arrow TUI (Вариант 3)"""
        import telegram_box

        # Автоопределение всех 3 пресетов + Кастом
        for expected_idx, (_, preset_map) in enumerate(telegram_box.WARMUP_PRESETS):
            self.assertEqual(telegram_box.detect_preset_index(preset_map), expected_idx)

        custom = dict(telegram_box.WARMUP_PRESETS[1][1])
        custom["kill_other_sessions"] = True
        custom["read_channels"] = False
        self.assertEqual(telegram_box.detect_preset_index(custom), len(telegram_box.WARMUP_PRESETS))

        # Склонения
        self.assertEqual(telegram_box._ru_plural(1, "папка", "папки", "папок"), "1 папка")
        self.assertEqual(telegram_box._ru_plural(2, "папка", "папки", "папок"), "2 папки")
        self.assertEqual(telegram_box._ru_plural(5, "папка", "папки", "папок"), "5 папок")
        self.assertEqual(telegram_box._ru_plural(11, "сессия", "сессии", "сессий"), "11 сессий")

        # Сводка активных модулей
        summary, cnt = telegram_box.summarize_active_modules(telegram_box.WARMUP_PRESETS[1][1])
        self.assertGreater(cnt, 0)
        self.assertIn("Чтение", summary)

        # Рендер главного экрана без падений
        cfg = telegram_box.load_config()
        analytics = {"sessions_count": 2, "json_count": 1, "tdata_count": 1, "proxy_count": 0, "channels_count": len(telegram_box.load_channels(cfg))}
        with patch.object(telegram_box, "clear_screen"):
            telegram_box.render_interactive_dashboard(cfg, analytics, 0, telegram_box.TIPS_POOL[0])
        print("[V] Interactive Arrow TUI (пресеты, склонения, рендер) работает идеально")

    @patch("asyncio.sleep", new_callable=AsyncMock)
    @patch("telegram_box.TelegramClient")
    async def test_11_channels_file_and_dead_cache(self, mock_client_cls, mock_sleep):
        """Проверка channels.txt (160+ каналов) и кэширования мертвых каналов в рантайме"""
        import telegram_box

        pool = telegram_box.load_channels()
        self.assertGreaterEqual(len(pool), 150)
        for ch in pool:
            self.assertFalse(ch.startswith("@"))
            self.assertFalse(ch.startswith("#"))
            self.assertNotIn(" ", ch)

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock()
        mock_client.disconnect = AsyncMock()
        mock_client.is_user_authorized = AsyncMock(return_value=True)
        mock_client.get_me = AsyncMock(return_value=SimpleNamespace(id=1, first_name="Test", username="t", phone="1"))
        mock_client.get_entity = AsyncMock(side_effect=ValueError('No user has "dead_chan_xyz" as username'))
        mock_client.side_effect = AsyncMock(return_value=MagicMock())
        mock_client_cls.return_value = mock_client

        dead_cache = set()
        cfg = {
            "api_id": 2040, "api_hash": "h",
            "channels": ["dead_chan_xyz"], "channels_per_run": [1, 1],
            "toggles": {"read_channels": True, "simulate_search": False, "warm_saved_messages": False, "check_spambot": False},
            "delays": {"between_channels": [0.01, 0.02], "between_sessions": [0.01, 0.02], "typing_duration": [0.01, 0.02]}
        }
        stats = {"valid": 0, "dead": 0, "errors": 0, "spambot_results": {}}
        await telegram_box.organic_warm_single(PROJECT_DIR / "s1.session", cfg, None, stats, dead_channels=dead_cache)
        self.assertIn("dead_chan_xyz", dead_cache)

        # Второй воркер не должен даже пытаться вызывать get_entity для dead_chan_xyz!
        mock_client.get_entity.reset_mock()
        await telegram_box.organic_warm_single(PROJECT_DIR / "s2.session", cfg, None, stats, dead_channels=dead_cache)
        mock_client.get_entity.assert_not_awaited()
        print(f"[V] База channels.txt ({len(pool)} каналов) и кэш мертвых каналов работают идеально")

    @patch("telegram_box.read_key")
    async def test_12_tdata_deduplication_and_arrow_navigation(self, mock_read_key):
        """Проверка защиты от дублирования сессий при конвертации TData и стрелочной навигации в редакторе каналов"""
        import telegram_box
        from unittest.mock import patch, MagicMock

        # 1. Проверка маппинга клавиш (включая стрелки и RU раскладку)
        self.assertEqual(telegram_box._RU_KEY_MAP.get("в"), "d")
        self.assertEqual(telegram_box._RU_KEY_MAP.get("ф"), "a")
        self.assertEqual(telegram_box._RU_KEY_MAP.get("з"), "p")
        self.assertEqual(telegram_box._RU_KEY_MAP.get("й"), "q")

        # 2. Проверка защиты от дублирования сессий в convert_all_tdatas
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            fake_sessions = tmp_path / "sessions"
            fake_tdatas = tmp_path / "tdatas"
            fake_sessions.mkdir()
            fake_tdatas.mkdir()

            # Создаем исходную сессию
            existing_sess = fake_sessions / "acc1.session"
            existing_sess.write_bytes(b"dummy_session_data")

            # Создаем фейковую папку tdata
            fake_acc_dir = fake_tdatas / "acc1"
            fake_acc_dir.mkdir()

            with patch("telegram_box.SESSIONS_DIR", fake_sessions), \
                 patch("telegram_box.TDATAS_DIR", fake_tdatas):
                await telegram_box.convert_all_tdatas()

                # Не должно появиться acc1_1.session, acc1_2.session!
                sess_files = list(fake_sessions.glob("*.session"))
                self.assertEqual(len(sess_files), 1, "Сессия была продублирована вместо пропуска!")
                self.assertEqual(sess_files[0].name, "acc1.session")
                # Автосоздание Desktop .json к существующей сессии
                self.assertTrue((fake_sessions / "acc1.json").exists())

        # 3. Проверка быстрого выхода и навигации в channel_editor (без перезаписи реального config.json)
        mock_read_key.side_effect = ["RIGHT", "LEFT", "ESC"]
        cfg = {"channels_per_run": [3, 5]}
        with patch.object(telegram_box, "save_config"):
            telegram_box.channel_editor(cfg)
        print("[V] Защита от дублей TData и стрелочная навигация channels.txt работают безупречно")

    @patch("telegram_box.TelegramClient")
    async def test_13_organic_reactions_secret_masking_and_p2p_guards(self, mock_client_cls):
        """Проверка умных реакций, маскировки паролей, P2P без прокси и лимита Дня 1"""
        import telegram_box

        # 1. Умные реакции выбирают эмодзи, уже стоящие под постом
        existing_react = SimpleNamespace(reaction=SimpleNamespace(emoticon="🔥"))
        msg_with_react = SimpleNamespace(reactions=SimpleNamespace(results=[existing_react]))
        self.assertEqual(telegram_box._pick_organic_reaction(msg_with_react, ["👍"]), "🔥")

        msg_no_react = SimpleNamespace(reactions=None)
        self.assertIsNone(telegram_box._pick_organic_reaction(msg_no_react, ["👍"]))

        # 1b. P2P при нечётном числе сессий не ставит аккаунт в пару с самим собой
        pairs_odd, skipped = telegram_box._build_p2p_pairs([PROJECT_DIR / "a.session", PROJECT_DIR / "b.session", PROJECT_DIR / "c.session"])
        self.assertEqual(len(pairs_odd), 1)
        self.assertNotEqual(pairs_odd[0][0], pairs_odd[0][1])
        self.assertIsNotNone(skipped)

        # 2. Маскировка логина/пароля прокси в логах
        masked = telegram_box._mask_secrets("Ошибка socks5://myuser:superpass@1.2.3.4:1080 timeout")
        self.assertNotIn("superpass", masked)
        self.assertIn("***:***@1.2.3.4:1080", masked)

        # 3. P2P блокируется и при use_proxy=False, и при 2 одинаковых IP
        fake_files = [PROJECT_DIR / "a.session", PROJECT_DIR / "b.session"]
        await telegram_box.run_p2p_mesh(fake_files, {"use_proxy": False}, proxies=[])
        dup_proxies = [
            {"proxy_type": "socks5", "addr": "1.2.3.4", "port": 1080},
            {"proxy_type": "socks5", "addr": "1.2.3.4", "port": 1080},
        ]
        await telegram_box.run_p2p_mesh(fake_files, {"use_proxy": True}, proxies=dup_proxies)
        mock_client_cls.assert_not_called()

        # 4. На Дне 1 и Дне 2 mute_after_join честно выключен (раз подписки выключены)
        self.assertFalse(telegram_box.WARMUP_PRESETS[0][1]["mute_after_join"])
        self.assertFalse(telegram_box.WARMUP_PRESETS[1][1]["mute_after_join"])
        print("[V] Умные реакции, маскировка секретов, P2P-защита и честные пресеты работают идеально")


if __name__ == "__main__":
    unittest.main()
