#!/usr/bin/env python3
"""Pearldiver: search and read back your FFXIV chat history, saved by the Chat 2 and Messenger plugins.

Runs a small web page on this computer only. It never opens the live database:
it copies the files and reads the copy, so it can't lock or change anything the
game is using.
"""
import argparse
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from collections import Counter, defaultdict
from datetime import datetime
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
DB = "chat-sqlite.db"
IDLE_EXIT = 60 * 60  # quit after an hour with no open page
SAME_LINE = 15_000   # ms: Chat 2 and Messenger stamp the same message up to about a second apart
HOLD = 10_000        # ms: how long to let Chat 2 save a message before trusting Messenger's copy

# Chat 2's ChatType number -> channel. Anything not listed (system lines, NPCs, loot) is skipped.
CHANNELS = {10: "say", 11: "shout", 30: "shout", 12: "tell", 13: "tell", 14: "party",
            32: "party", 15: "alliance", 24: "fc", 27: "novice", 28: "emote", 29: "emote",
            36: "pvp", 37: "cwls1"}
CHANNELS.update({16 + i: f"ls{i + 1}" for i in range(8)})
CHANNELS.update({101 + i: f"cwls{i + 2}" for i in range(7)})

KNOWN = set(CHANNELS.values())  # the page has a name for each of these in every language

# Icons inside messages: 88 separates name and world, 54/55 wrap auto-translate phrases.
ICONS = {88: "\0", 54: "\ue040", 55: "\ue041"}
NAME = re.compile(r"([^\W\d_][\w'\-.]*(?: [^\W\d_][\w'\-.]*)?)(?:\0(\w+))?")


def unpack(buf):
    """Minimal MessagePack reader, covering what Chat 2 writes."""
    pos = 0

    def take(n):
        nonlocal pos
        if pos + n > len(buf):
            raise ValueError("truncated message")
        out = buf[pos:pos + n]
        pos += n
        return out

    def uint(n):
        return int.from_bytes(take(n), "big")

    def value():
        c = uint(1)
        if c < 0x80:
            return c
        if c < 0x90:
            return {str(value()): value() for _ in range(c & 15)}
        if c < 0xA0:
            return [value() for _ in range(c & 15)]
        if c < 0xC0:
            return take(c & 31).decode("utf-8", "replace")
        if c == 0xC0:
            return None
        if c in (0xC2, 0xC3):
            return c == 0xC3
        if 0xC4 <= c <= 0xC6:
            return bytes(take(uint(1 << (c - 0xC4))))
        if c in (0xCA, 0xCB):
            take(4 if c == 0xCA else 8)
            return 0.0
        if 0xCC <= c <= 0xCF:
            return uint(1 << (c - 0xCC))
        if 0xD0 <= c <= 0xD3:
            return int.from_bytes(take(1 << (c - 0xD0)), "big", signed=True)
        if 0xD9 <= c <= 0xDB:
            return take(uint(1 << (c - 0xD9))).decode("utf-8", "replace")
        if c in (0xDC, 0xDD):
            return [value() for _ in range(uint(2 if c == 0xDC else 4))]
        if c >= 0xE0:
            return c - 256
        raise ValueError(f"unsupported type {c:#x}")

    return value()


def flatten(chunks):
    """Chunks are [0, [..., text]] or [1, [..., icon id]]."""
    out = []
    for kind, fields in chunks:
        out.append((fields[-1] or "") if kind == 0 else ICONS.get(fields[-1], ""))
    return "".join(out)


def decode(date, chat_type, sender, content):
    """One database row -> (message for the page, was it sent by this player)."""
    chunks = unpack(sender)
    who = NAME.search(re.sub(r"^\[[^\]]*\]", "", flatten(chunks)))
    msg = {"t": date, "c": CHANNELS[chat_type],
           "n": who[1] if who else "", "x": flatten(unpack(content)).replace("\0", " @ ").strip()}
    if who and who[2]:
        msg["w"] = who[2]
    if chat_type in (28, 29):
        msg["k"] = "emote"
    elif chat_type == 12:
        msg["k"] = "out"
    # The game links everyone's name except your own.
    own = bool(who) and chat_type not in (12, 13, 29) and not any(f[1] for _, f in chunks)
    return msg, own


# XIV Messenger keeps one text file per conversation: "Name@World.txt" for tells, or the channel's name.
MESSENGER_LINE = re.compile(r"^\[([^\]]+)\] From ([^@:]*)(?:@([^:]*))?: (.*)$")
MESSENGER_CHANNELS = {"Say": "say", "Yell": "shout", "Shout": "shout", "Party": "party", "CrossParty": "party",
                      "Alliance": "alliance", "FreeCompany": "fc", "NoviceNetwork": "novice",
                      "CustomEmote": "emote", "StandardEmote": "emote", "PvPTeam": "pvp"}
MESSENGER_CHANNELS.update({f"Ls{i}": f"ls{i}" for i in range(1, 9)})
MESSENGER_CHANNELS.update({f"CrossLinkShell{i}": f"cwls{i}" for i in range(1, 9)})


def messenger_channel(stem):
    return MESSENGER_CHANNELS.get(stem.split("@")[0], "tell")


def decode_messenger(stem, line):
    """One line of a Messenger file -> (message for the page, the name you used), or None for notices."""
    m = MESSENGER_LINE.match(line)
    if not m:
        return None
    when, name, world, body = m.groups()
    if not body.strip():
        return None
    channel = messenger_channel(stem)
    msg = {"t": int(datetime.strptime(when, "%Y.%m.%d %H:%M:%S %z").timestamp() * 1000),
           "c": channel, "n": name, "x": body.strip()}
    if channel == "emote":
        msg["k"] = "emote"
        if stem.startswith("StandardEmote"):
            msg["n"] = ""  # these lines already say who did it
    if channel != "tell" or f"{name}@{world}" == stem:
        return msg, None
    msg.update(n=stem.split("@")[0], k="out")  # your side of a tell: file it under who it was to
    return msg, name


def same_line(msg):
    """Matches a message to its copy from the other plugin, whatever symbols each one kept."""
    letters = re.sub(r"[\W_]+", "", msg["x"]).lower()
    return msg["c"], msg["n"], msg.get("k"), letters or msg["x"]


class Unavailable(Exception):
    """There's nothing to show yet. The page has its own words for each code; details fill the gap in them."""

    def __init__(self, code, text, *details):
        super().__init__(text)
        self.code, self.details = code, [str(d) for d in details]


class Log:
    """Player chat from Chat 2 and Messenger, kept up to date as the game writes to it."""

    def __init__(self, folder, messenger=None):
        self.folder = Path(folder)
        self.messenger = Path(messenger) if messenger else None
        self.lock = threading.Lock()
        self.tmp = Path(tempfile.mkdtemp(prefix="pearldiver-"))  # private to this user
        self.gen = int(time.time())
        self.running = (None, False)
        self.clear()

    def clear(self):
        self.stamp = None    # Chat 2's files when last read; None when there's no Chat 2 history
        self.messages = []
        self.count = 0       # messages are numbered in the order they were read
        self.last_row = 0
        self.read = {}       # Messenger file -> how many bytes have been read
        self.waiting = []    # Messenger lines that Chat 2 may still save itself
        self.shared = set()  # channels Messenger logs, so the only ones that can show up twice
        self.from_chat2 = defaultdict(list)  # same_line -> times not yet matched to a Messenger line
        self.receivers = {}  # character id -> small number, so ids never reach the page
        self.own = {}        # small number -> names seen on that character's own messages

    def signature(self):
        """Changes whenever the game writes a message."""
        out = []
        for name in (DB, DB + "-wal"):
            try:
                s = (self.folder / name).stat()
                out.append((s.st_ino, s.st_size, s.st_mtime_ns))
            except FileNotFoundError:
                out.append(None)
        # Windows can be slow to update file times, so also read SQLite's own change counter.
        try:
            with open(self.folder / (DB + "-shm"), "rb") as f:
                out.append(f.read(48))
        except OSError:
            out.append(None)
        return tuple(out)

    def copy(self, files):
        if sys.platform == "darwin":  # an instant clone that takes no extra disk space
            done = subprocess.run(["/bin/cp", "-c", *map(str, files), str(self.tmp)],
                                  stderr=subprocess.DEVNULL)
            return done.returncode == 0
        try:
            for f in files:
                shutil.copyfile(f, self.tmp / f.name)
            return True
        except OSError:
            return False

    def snapshot(self):
        """Copy database + write-ahead log; only accept a pair that didn't change meanwhile."""
        for _ in range(8):
            before = self.signature()
            if before[0] is None:
                raise Unavailable("busy", "Chat 2's history went missing. Trying again.")
            for old in self.tmp.iterdir():
                old.unlink()
            files = [self.folder / DB]
            if before[1]:
                files.append(self.folder / (DB + "-wal"))
            if self.copy(files) and self.signature() == before:
                return before
            time.sleep(0.05)
        raise Unavailable("busy", "Chat 2's database is busy. Trying again.")

    def start_over(self):
        self.clear()
        self.gen += 1

    def add(self, msg, receiver, own):
        self.count += 1
        msg["i"] = self.count
        msg["r"] = self.receivers.setdefault(receiver, len(self.receivers))
        if own:
            self.own.setdefault(msg["r"], Counter())[own] += 1
        self.messages.append(msg)

    def refresh(self):
        with self.lock:
            files = self.messenger_files()
            chat2 = self.signature()[0] is not None
            if not chat2 and not files:
                looked = [str(p) for p in (self.folder, self.messenger) if p]
                raise Unavailable("missing", f"No Chat 2 or Messenger history found in {' or '.join(looked)}", *looked)
            shared = {messenger_channel(f.stem) for f in files}
            # Start again if Chat 2 was installed or removed, or Messenger began logging another channel.
            if self.count and (chat2 != bool(self.stamp) or not shared <= self.shared):
                self.start_over()
            self.shared = shared
            if chat2:
                self.read_chat2()
            self.read_messenger(files, chat2)

    def read_chat2(self):
        if self.signature() == self.stamp:
            return
        stamp = self.snapshot()
        con = sqlite3.connect(str(self.tmp / DB))
        try:
            top = con.execute("select coalesce(max(rowid), 0) from messages").fetchone()[0]
            if top < self.last_row:  # history was cleared or rebuilt
                shared = self.shared
                self.start_over()
                self.shared = shared
            marks = ",".join("?" * len(CHANNELS))
            rows = con.execute(
                "select Receiver, rowid, Date, ChatType, Sender, Content from messages "
                f"where rowid > ? and Deleted = 0 and ChatType in ({marks}) order by rowid",
                (self.last_row, *CHANNELS)).fetchall()
        except sqlite3.Error as e:
            raise Unavailable("unreadable", f"Couldn't read Chat 2's database: {e}", e)
        finally:
            con.close()
        for receiver, rowid, *row in rows:
            try:
                msg, own = decode(*row)
            except (ValueError, IndexError, TypeError) as e:
                print(f"skipped row {rowid}: {e}", file=sys.stderr)
                continue
            self.add(msg, receiver, msg["n"] if own else None)
            if msg["c"] in self.shared:
                self.from_chat2[same_line(msg)].append(msg["t"])
        self.last_row = top
        self.stamp = stamp

    def messenger_files(self):
        """Conversation files, including the per-character folders made by "separate logs"."""
        if not self.messenger or not self.messenger.is_dir():
            return []
        folders = [self.messenger, *(p for p in self.messenger.iterdir() if "@" in p.name and p.is_dir())]
        # Group tabs mix several channels without saying which, so they're left out.
        return sorted(f for folder in folders for f in folder.glob("*@*.txt")
                      if not f.stem.endswith(("@Eng", "@Super")))

    def read_messenger(self, files, chat2):
        for f in files:
            try:
                size, done = f.stat().st_size, self.read.get(f, 0)
                if size == done:
                    continue
                if size < done:  # the file was cleared or replaced, so read everything again
                    self.start_over()
                    self.shared = {messenger_channel(f.stem) for f in files}
                    if chat2:
                        self.read_chat2()
                    return self.read_messenger(files, chat2)
                with open(f, "rb") as src:
                    src.seek(done)
                    new = src.read()
            except OSError as e:
                print(f"skipped {f.name}: {e}", file=sys.stderr)
                continue
            new = new[:new.rfind(b"\n") + 1]  # leave a half-written line for next time
            self.read[f] = done + len(new)
            for line in new.decode("utf-8-sig", "replace").split("\n"):
                try:
                    found = decode_messenger(f.stem, line.rstrip("\r"))
                except (ValueError, OverflowError):
                    continue
                if found:
                    self.waiting.append(found)
        now, still_waiting = time.time() * 1000, []
        for msg, own in sorted(self.waiting, key=lambda w: w[0]["t"]):
            times = self.from_chat2.get(same_line(msg), [])
            match = min(times, key=lambda t: abs(t - msg["t"]), default=None)
            if match is not None and abs(match - msg["t"]) <= SAME_LINE:
                times.remove(match)
            elif chat2 and now - msg["t"] < HOLD:
                still_waiting.append((msg, own))
            else:
                self.add(msg, self.receiver_named(own), own)
        self.waiting = still_waiting

    def receiver_named(self, own):
        """Messenger knows characters by name, Chat 2 by number. Use Chat 2's where the name is known."""
        for receiver, r in self.receivers.items():
            if own and own in self.own.get(r, ()):
                return receiver
        return own or ""

    def game_running(self):
        at, state = self.running
        if at is None or time.monotonic() - at > 10:
            state = find_game()
            self.running = (time.monotonic(), state)
        return state

    def newer_than(self, row):
        i = len(self.messages)
        while i and self.messages[i - 1]["i"] > row:
            i -= 1
        return self.messages[i:]

    def since(self, row, gen):
        self.refresh()
        with self.lock:
            fresh = gen != self.gen
            return {"gen": self.gen, "reset": fresh, "last": self.count,
                    "messages": self.messages if fresh else self.newer_than(row),
                    "me": {r: names.most_common(1)[0][0] for r, names in self.own.items()},
                    "game": self.game_running()}

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def find_game():
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ffxiv_dx11.exe", "/NH"],
                                 capture_output=True, text=True, creationflags=0x08000000).stdout
            return "ffxiv_dx11.exe" in out
        return subprocess.run(["pgrep", "-f", "ffxiv_dx11.exe"],
                              stdout=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False


def read_settings():
    """settings.json is optional. Anything missing or malformed falls back to the defaults."""
    try:
        raw = json.loads((HERE / "settings.json").read_text("utf-8"))
    except (OSError, ValueError):
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    names, start = raw.get("names"), raw.get("start_with")
    return {
        "names": {k: str(v) for k, v in names.items() if k in KNOWN} if isinstance(names, dict) else {},
        "start": [c for c in start if c in KNOWN] if isinstance(start, list) else [],
        "folder": raw["folder"] if isinstance(raw.get("folder"), str) else None,
        "messenger_folder": raw["messenger_folder"] if isinstance(raw.get("messenger_folder"), str) else None,
    }


def default_folder():
    home = Path.home()
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "XIVLauncher/pluginConfigs/ChatTwo"
    if sys.platform == "darwin":
        return home / "Library/Application Support/XIV on Mac/pluginConfigs/ChatTwo"
    return home / ".xlcore/pluginConfigs/ChatTwo"


def find_messenger(plugins):
    """Messenger's folder, or the one picked in its own settings."""
    folder = Path(plugins) / "Messenger"
    try:
        custom = json.loads((folder / "DefaultConfig.json").read_text("utf-8-sig")).get("LogStorageFolder")
    except (OSError, ValueError, AttributeError):
        custom = None
    if not isinstance(custom, str) or not custom.strip():
        return folder
    if os.name != "nt" and custom[:2].upper() == "Z:":  # how Wine writes a Mac or Linux path
        custom = custom[2:].replace("\\", "/")
    return Path(custom)


STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/lang.js": ("lang.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8"),
          "/logo.svg": ("logo.svg", "image/svg+xml")}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        server = self.server
        # Refuse anything not addressed to this machine by name, so other sites can't reach the log.
        if self.headers.get("Host") not in (f"localhost:{server.server_port}", f"127.0.0.1:{server.server_port}"):
            return self.reply(403, b"Forbidden", "text/plain")
        server.last_seen = time.monotonic()
        url = urlparse(self.path)
        if url.path == "/api/messages":
            q = parse_qs(url.query)
            try:
                since, gen = int(q.get("since", ["0"])[0]), int(q.get("gen", ["0"])[0])
            except ValueError:
                return self.reply(400, b"Bad request", "text/plain")
            try:
                settings = server.settings()
                code, body = 200, {**server.log.since(since, gen), "start": settings["start"],
                                   "names": settings["names"]}
            except Unavailable as e:
                code, body = 503, {"error": str(e), "code": e.code, "details": e.details}
            return self.reply(code, json.dumps(body, ensure_ascii=False).encode(), "application/json")
        if url.path == "/game-font.ttf":  # the game's own symbols, from Chat 2's folder
            try:
                return self.reply(200, (server.log.folder / "FFXIV_Lodestone_SSF.ttf").read_bytes(), "font/ttf")
            except OSError:
                return self.reply(404, b"Not found", "text/plain")
        if url.path in STATIC:
            name, kind = STATIC[url.path]
            return self.reply(200, (WEB / name).read_bytes(), kind)
        self.reply(404, b"Not found", "text/plain")

    def reply(self, code, body, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; "
                         "connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def version_string(self):
        return "Pearldiver"

    def log_message(self, *_):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows this would let two copies share a port

    def __init__(self, log, port, settings=read_settings):
        super().__init__(("127.0.0.1", port), Handler)
        self.log, self.settings, self.last_seen = log, settings, time.monotonic()


def already_running(port):
    try:
        con = HTTPConnection("127.0.0.1", port, timeout=2)
        con.request("GET", "/logo.svg")
        return con.getresponse().getheader("Server") == "Pearldiver"
    except OSError:
        return False


def main():
    p = argparse.ArgumentParser(prog="pearldiver", description="Search and read back your FFXIV chat history.")
    p.add_argument("--folder", help="Chat 2's folder, if it isn't in the usual place")
    p.add_argument("--messenger-folder", help="XIV Messenger's log folder, if it isn't in the usual place")
    p.add_argument("--port", type=int, help="port to use (default 4714)")
    p.add_argument("--demo", action="store_true", help="try it with made-up chat, no game needed")
    p.add_argument("--no-browser", action="store_true", help="don't open the page automatically")
    args = p.parse_args()

    port = args.port or (4715 if args.demo else 4714)
    page = f"http://localhost:{port}/"
    if already_running(port):
        print(f"Pearldiver is already running: {page}")
        if not args.no_browser:
            webbrowser.open(page)
        return

    demo_dir = None
    settings = read_settings
    if args.demo:
        import demo
        demo_dir = tempfile.mkdtemp(prefix="pearldiver-demo-")
        demo.build(demo_dir)
        folder, messenger, settings = demo_dir, Path(demo_dir) / "Messenger", lambda: demo.SETTINGS
    else:
        chosen = read_settings()
        folder = Path(args.folder or chosen["folder"] or default_folder()).expanduser()
        messenger = args.messenger_folder or chosen["messenger_folder"] or find_messenger(folder.parent)

    log = Log(folder, Path(messenger).expanduser())
    try:
        server = Server(log, port, settings)
    except OSError as e:
        log.close()
        sys.exit(f"Couldn't use port {port} ({e.strerror}). Try another one with --port 4720")

    def stop(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()

    def idle():
        while time.monotonic() - server.last_seen < IDLE_EXIT:
            time.sleep(30)
        stop()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    threading.Thread(target=idle, daemon=True).start()
    print(f"Pearldiver is running: {page}\nPress Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        webbrowser.open(page)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        log.close()
        if demo_dir:
            shutil.rmtree(demo_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
