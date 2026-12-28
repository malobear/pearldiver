import json
import sys
import tempfile
import threading
import unittest
from datetime import datetime
from http.client import HTTPConnection
from pathlib import Path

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
        msg, own = pearldiver.decode(1, 0, 14, raw, demo.pack([[1, [2, None, 54]], chunk("Hello!"), [1, [2, None, 55]]]))
        self.assertEqual((msg["n"], msg["w"], own), ("Élan K'tahl", "Gilgamesh", False))
        self.assertEqual(msg["x"], "\ue040Hello!\ue041")

    def test_missing_history_says_where_it_looked(self):
        with self.assertRaises(pearldiver.Unavailable) as caught:
            self.log.since(0, 0)
        self.assertIn(str(self.folder), str(caught.exception))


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
        for path in ("/", "/app.js", "/style.css", "/logo.svg"):
            self.assertEqual(self.get(path)[0], 200, path)
        status, body = self.get("/api/messages")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["labels"]["cwls1"], "Midnight Crew")

    def test_only_answers_to_this_computer(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.get("/api/messages", host="evil.example")[0], 403)

    def test_does_not_serve_other_files(self):
        for path in ("/../settings.json", "/settings.json", "/pearldiver.py", "/web/../demo.py"):
            self.assertEqual(self.get(path)[0], 404, path)

    def test_finds_a_copy_already_running(self):
        self.assertTrue(pearldiver.already_running(self.server.server_port))


if __name__ == "__main__":
    unittest.main()
