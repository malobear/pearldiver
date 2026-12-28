import json
import re
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta
from http.client import HTTPConnection
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import demo
import pearldiver

NOW = datetime(2026, 3, 14, 20, 0)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.log = pearldiver.Log(self.folder)
        self.addCleanup(self.log.close)

    def live(self):
        """A database that stays open while we read, like the game's does."""
        con = demo.create(self.folder)
        self.addCleanup(con.close)
        return con


class Reading(Base):
    def test_demo_history(self):
        demo.build(self.folder, NOW)
        data = self.log.since(0, 0)
        self.assertEqual(len(data["messages"]), sum(len(lines) for _, lines in demo.NIGHTS))
        self.assertEqual(data["me"], {0: demo.ME})
        self.assertTrue(all(m["x"] for m in data["messages"]))

    def test_tells_know_who_and_which_way(self):
        con = self.live()
        demo.add(con, NOW, demo.TELL_OUT, demo.HANA, "sent")
        demo.add(con, NOW, demo.TELL_IN, demo.HANA, "received")
        con.commit()
        sent, received = self.log.since(0, 0)["messages"]
        self.assertEqual((sent["n"], sent["k"], sent["c"]), (demo.HANA, "out", "tell"))
        self.assertEqual((received["n"], received.get("k"), received["c"]), (demo.HANA, None, "tell"))

    def test_new_messages_arrive_while_the_game_has_the_database_open(self):
        con = self.live()
        demo.add(con, NOW, demo.CWLS1, demo.TILLY, "first")
        con.commit()
        seen = self.log.since(0, 0)
        for i in range(5):
            demo.add(con, NOW, demo.CWLS1, demo.TILLY, f"line {i}")
            con.commit()
            new = self.log.since(seen["last"], seen["gen"])
            self.assertFalse(new["reset"])
            self.assertEqual([m["x"] for m in new["messages"]], [f"line {i}"])
            seen = new
        self.assertEqual(self.log.since(seen["last"], seen["gen"])["messages"], [])

    def test_never_writes_to_chat2s_folder(self):
        con = self.live()
        demo.add(con, NOW, demo.CWLS1, demo.TILLY, "hello")
        con.commit()
        before = {p.name: p.read_bytes() for p in self.folder.iterdir() if not p.name.endswith("-shm")}
        self.log.since(0, 0)
        after = {p.name: p.read_bytes() for p in self.folder.iterdir() if not p.name.endswith("-shm")}
        self.assertEqual(before, after)

    def test_skips_deleted_and_system_lines(self):
        con = self.live()
        demo.add(con, NOW, demo.CWLS1, demo.TILLY, "deleted", deleted=True)
        demo.add(con, NOW, demo.SYSTEM, "", "system")
        demo.add(con, NOW, demo.CWLS1, demo.TILLY, "kept")
        con.commit()
        self.assertEqual([m["x"] for m in self.log.since(0, 0)["messages"]], ["kept"])

    def test_starts_over_when_history_is_cleared(self):
        con = self.live()
        for word in ("one", "two"):
            demo.add(con, NOW, demo.CWLS1, demo.TILLY, word)
        con.commit()
        seen = self.log.since(0, 0)
        con.execute("delete from messages")
        demo.add(con, NOW, demo.CWLS1, demo.TILLY, "fresh")
        con.commit()
        again = self.log.since(seen["last"], seen["gen"])
        self.assertTrue(again["reset"])
        self.assertEqual([m["x"] for m in again["messages"]], ["fresh"])

    def test_each_character_keeps_their_own_name(self):
        con = self.live()
        demo.add(con, NOW, demo.CWLS1, demo.ME, "main", receiver=2 ** 60)
        demo.add(con, NOW, demo.CWLS1, demo.TILLY, "not me", receiver=5)
        con.commit()
        data = self.log.since(0, 0)
        self.assertEqual(data["me"], {0: demo.ME})
        self.assertEqual([m["r"] for m in data["messages"]], [0, 1])

    def test_names_with_accents_worlds_and_party_numbers(self):
        chunk = lambda t, link=None: [0, [1, link, 14, None, None, False, t]]
        raw = demo.pack([chunk("(\ue091"), chunk("Élan K'tahl", [255, b"x"]), [1, [1, None, 88]], chunk("Gilgamesh"), chunk(") ")])
        msg, own = pearldiver.decode(0, 14, raw, demo.pack([[1, [2, None, 54]], chunk("Hello!"), [1, [2, None, 55]]]))
        self.assertEqual((msg["n"], msg["w"], own), ("Élan K'tahl", "Gilgamesh", False))
        self.assertEqual(msg["x"], "\ue040Hello!\ue041")

    def test_missing_history_says_where_it_looked(self):
        with self.assertRaises(pearldiver.Unavailable) as caught:
            self.log.since(0, 0)
        self.assertIn(str(self.folder), str(caught.exception))


class Messenger(Base):
    HANA_TAB = f"{demo.HANA}@{demo.WORLD}"

    def setUp(self):
        super().setUp()
        self.tabs = self.folder / "Messenger"
        self.log = pearldiver.Log(self.folder, self.tabs)
        self.addCleanup(self.log.close)

    def texts(self, seen=None):
        self.seen = self.log.since(*((seen["last"], seen["gen"]) if seen else (0, 0)))
        return [m["x"] for m in self.seen["messages"]]

    def test_shows_a_message_once_when_both_plugins_saved_it(self):
        demo.build(self.folder, NOW)
        self.assertGreater(len(list(self.tabs.glob("*.txt"))), 1)
        self.assertEqual(len(self.texts()), sum(len(lines) for _, lines in demo.NIGHTS))

    def test_works_without_chat2(self):
        demo.add_messenger(self.tabs, NOW, self.HANA_TAB, demo.HANA, "received")
        demo.add_messenger(self.tabs, NOW + timedelta(seconds=5), self.HANA_TAB, demo.ME, "sent: it has a colon")
        self.assertEqual(self.texts(), ["received", "sent: it has a colon"])
        received, sent = self.seen["messages"]
        self.assertEqual((received["c"], received["n"], received.get("k")), ("tell", demo.HANA, None))
        self.assertEqual((sent["c"], sent["n"], sent["k"]), ("tell", demo.HANA, "out"))
        self.assertEqual(self.seen["me"][sent["r"]], demo.ME)
        self.assertEqual(received["t"], int(NOW.timestamp() * 1000))

    def test_adds_tells_from_before_chat2(self):
        con = self.live()
        demo.add(con, NOW, demo.CWLS1, demo.ME, "in chat 2")
        con.commit()
        demo.add_messenger(self.tabs, NOW - timedelta(days=90), self.HANA_TAB, demo.ME, "older")
        self.assertEqual(sorted(self.texts()), ["in chat 2", "older"])
        self.assertEqual(self.seen["me"], {0: demo.ME})  # same character, not a second one

    def test_saying_the_same_thing_twice_stays_twice(self):
        con = self.live()
        for seconds in (0, 4):
            when = NOW + timedelta(seconds=seconds)
            demo.add(con, when, demo.TELL_IN, demo.HANA, "lol")
            demo.add_messenger(self.tabs, when, self.HANA_TAB, demo.HANA, "lol")
        con.commit()
        self.assertEqual(self.texts(), ["lol", "lol"])

    def test_live_tell_waits_for_chat2_then_shows_once(self):
        con = self.live()
        demo.add(con, NOW, demo.TELL_IN, demo.HANA, "earlier")
        con.commit()
        demo.add_messenger(self.tabs, NOW, self.HANA_TAB, demo.HANA, "earlier")
        self.assertEqual(self.texts(), ["earlier"])
        now = datetime.now()
        demo.add_messenger(self.tabs, now, self.HANA_TAB, demo.HANA, "live")
        self.assertEqual(self.texts(self.seen), [])
        demo.add(con, now, demo.TELL_IN, demo.HANA, "live")
        con.commit()
        self.assertEqual(self.texts(self.seen), ["live"])
        with mock.patch.object(pearldiver, "HOLD", 0):
            self.assertEqual(self.texts(self.seen), [])

    def test_live_tell_that_chat2_never_saves_still_shows(self):
        con = self.live()
        demo.add(con, NOW, demo.CWLS1, demo.TILLY, "hello")
        con.commit()
        demo.add_messenger(self.tabs, datetime.now(), self.HANA_TAB, demo.HANA, "only here")
        self.assertEqual(self.texts(), ["hello"])
        with mock.patch.object(pearldiver, "HOLD", 0):
            self.assertEqual(self.texts(self.seen), ["only here"])

    def test_reads_channel_tabs_and_separate_character_logs(self):
        demo.add_messenger(self.tabs, NOW, "FreeCompany@", demo.TILLY, "fc line")
        demo.add_messenger(self.tabs / f"{demo.ME}@{demo.WORLD}", NOW, "CrossLinkShell2@", demo.TILLY, "cwls line")
        demo.add_messenger(self.tabs, NOW, "StandardEmote@", demo.TILLY, "Tilly Quickbarrel waves.")
        self.texts()
        found = {m["c"]: (m["n"], m["x"]) for m in self.seen["messages"]}
        self.assertEqual(found, {"fc": (demo.TILLY, "fc line"), "cwls2": (demo.TILLY, "cwls line"),
                                 "emote": ("", "Tilly Quickbarrel waves.")})

    def test_skips_group_tabs_notices_and_half_written_lines(self):
        demo.add_messenger(self.tabs, NOW, "Raid night@Eng", demo.TILLY, "group")
        demo.add_messenger(self.tabs, NOW, self.HANA_TAB, demo.HANA, "kept")
        tab = self.tabs / f"{self.HANA_TAB}.txt"
        with open(tab, "ab") as f:
            f.write(b"[2026.03.14 20:00:01 -05:00] System: Message could not be sent.\r\n[2026.03.14 20:0")
        self.assertEqual(self.texts(), ["kept"])
        with open(tab, "ab") as f:
            f.write(f"0:02 -05:00] From {self.HANA_TAB}: finished\r\n".encode())
        self.assertEqual(self.texts(self.seen), ["finished"])

    def test_starts_over_when_a_log_is_cleared_or_chat2_appears(self):
        for line in ("one", "two"):
            demo.add_messenger(self.tabs, NOW, self.HANA_TAB, demo.HANA, line)
        self.texts()
        (self.tabs / f"{self.HANA_TAB}.txt").write_bytes(b"")
        demo.add_messenger(self.tabs, NOW, self.HANA_TAB, demo.HANA, "new")
        self.assertEqual(self.texts(self.seen), ["new"])
        self.assertTrue(self.seen["reset"])
        con = self.live()
        demo.add(con, NOW, demo.TELL_IN, demo.HANA, "new")
        con.commit()
        self.assertEqual(self.texts(self.seen), ["new"])
        self.assertTrue(self.seen["reset"])

    def test_finds_the_folder_picked_in_messenger(self):
        self.assertEqual(pearldiver.find_messenger(self.folder), self.tabs)
        self.tabs.mkdir()
        windows = pearldiver.os.name == "nt"
        picked = "C:\\Logs" if windows else "Z:\\home\\me\\Logs"
        for custom, expected in (("", self.tabs), (picked, Path("C:/Logs" if windows else "/home/me/Logs"))):
            (self.tabs / "DefaultConfig.json").write_text(json.dumps({"LogStorageFolder": custom}), "utf-8-sig")
            self.assertEqual(pearldiver.find_messenger(self.folder), expected)


class Serving(Base):
    def setUp(self):
        super().setUp()
        demo.build(self.folder, NOW)
        self.server = pearldiver.Server(self.log, 0, lambda: demo.SETTINGS)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path, host=None):
        con = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        self.addCleanup(con.close)
        con.request("GET", path, headers={"Host": host} if host else {})
        res = con.getresponse()
        return res.status, res.read()

    def test_page_and_messages(self):
        for path in ("/", "/app.js", "/lang.js", "/style.css", "/logo.svg"):
            self.assertEqual(self.get(path)[0], 200, path)
        status, body = self.get("/api/messages")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["names"]["cwls1"], "Midnight Crew")

    def test_says_what_went_wrong_in_a_way_the_page_can_translate(self):
        self.server.log = pearldiver.Log(self.folder / "nowhere")
        self.addCleanup(self.server.log.close)
        status, body = self.get("/api/messages")
        data = json.loads(body)
        self.assertEqual((status, data["code"]), (503, "missing"))
        self.assertEqual(data["details"], [str(self.folder / "nowhere")])

    def test_only_answers_to_this_computer(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.get("/api/messages", host="evil.example")[0], 403)

    def test_does_not_serve_other_files(self):
        for path in ("/../settings.json", "/settings.json", "/pearldiver.py", "/web/../demo.py"):
            self.assertEqual(self.get(path)[0], 404, path)

    def test_finds_a_copy_already_running(self):
        self.assertTrue(pearldiver.already_running(self.server.server_port))


class Languages(unittest.TestCase):
    def setUp(self):
        text = (pearldiver.WEB / "lang.js").read_text("utf-8")
        self.languages = json.loads(text.split("const LANGUAGES =", 1)[1].strip().rstrip(";"))

    def test_every_language_says_everything(self):
        def gaps(words):  # what gets filled in, such as {name}
            forms = words.values() if isinstance(words, dict) else [words]
            return [set(re.findall(r"{(\w+)}", form)) for form in forms]

        english = self.languages["en"]
        self.assertLessEqual({"en", "ja", "de", "fr"}, set(self.languages))
        for code, words in self.languages.items():
            self.assertEqual(set(words), set(english), code)
            for key in english:
                self.assertTrue(all(g == gaps(english[key])[0] for g in gaps(words[key])), f"{code}: {key}")
                self.assertTrue(isinstance(words[key], str) or "other" in words[key], f"{code}: {key}")

    def test_the_page_only_asks_for_words_that_exist(self):
        english = self.languages["en"]
        page = (pearldiver.WEB / "index.html").read_text("utf-8")
        script = (pearldiver.WEB / "app.js").read_text("utf-8")
        asked = set(re.findall(r'data-(?:text|label)="(\w+)"', page)) | set(re.findall(r'\btr\("(\w+)"', script))
        self.assertGreater(len(asked), 15)
        self.assertLessEqual(asked, set(english))
        self.assertLessEqual({re.sub(r"\d$", "", c) for c in pearldiver.KNOWN}, set(english))
        self.assertLessEqual({"busy", "missing", "unreadable"}, set(english))


if __name__ == "__main__":
    unittest.main()
