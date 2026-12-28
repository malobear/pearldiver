"""Made-up chat in the formats Chat 2 and Messenger use, for `--demo`, the screenshots and the tests.

Every character and message here is invented.
"""
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ME, WORLD = "Wren Ashdown", "Demo"
SETTINGS = {"names": {"cwls1": "Midnight Crew"}, "start": ["cwls1", "tell", "emote"], "folder": None,
            "messenger_folder": None}

SAY, TELL_OUT, TELL_IN, PARTY, FC, CUSTOM_EMOTE, STANDARD_EMOTE, CWLS1, SYSTEM = 10, 12, 13, 14, 24, 28, 29, 37, 57
TILLY, OSKAR, HANA = "Tilly Quickbarrel", "Oskar Fenwick", "Hana Moonvale"

# (nights ago, [(time, channel, who, text), ...]). Times before noon belong to the night before.
NIGHTS = [
    (1, [
        ("22:04", CWLS1, TILLY, "evening all"),
        ("22:04", CWLS1, ME, "hey! just finishing dinner, on in five"),
        ("22:06", CWLS1, OSKAR, "maps tonight or are we decorating"),
        ("22:07", CWLS1, TILLY, "decorating first, i won the lottery!!"),
        ("22:07", CWLS1, TILLY, "Lavender Beds, ward 14, plot 32. it's by the water"),
        ("22:08", CWLS1, ME, "NO WAY congratulations"),
        ("22:09", CWLS1, OSKAR, "a house! you're buying the first round then"),
        ("22:41", CUSTOM_EMOTE, TILLY, "throws open the front door and waves everyone inside."),
        ("22:42", STANDARD_EMOTE, "", "Hana Moonvale cheers for Tilly Quickbarrel."),
        ("22:44", CWLS1, HANA, "ok the garden needs a cherry tree, i'll craft it"),
        ("22:45", CWLS1, HANA, "need 3 more spruce logs if anyone has them"),
        ("22:46", CWLS1, ME, "i've got 5, sending them over"),
        ("23:58", CWLS1, OSKAR, "are we still on for thursday? 8pm at the aetheryte"),
        ("00:01", CWLS1, ME, "yes! thursday 8pm. someone remind me tomorrow, i will forget"),
        ("00:02", CWLS1, TILLY, "you always forget"),
        ("00:03", TELL_IN, HANA, "surprise for Tilly: i'm making the big fish tank for the living room"),
        ("00:04", TELL_OUT, HANA, "oh she's going to cry. i'll chip in for the glass"),
        ("00:05", TELL_IN, HANA, "perfect, it's 40k each if we split it"),
        ("01:36", CWLS1, OSKAR, "what was that song from the bar, the slow one"),
        ("01:37", CWLS1, HANA, "it's on the playlist, track 7"),
        ("01:38", CWLS1, ME, "ok i need to sleep. best night in ages"),
        ("01:38", CWLS1, TILLY, "goodnight!! thank you for helping with the house"),
    ]),
    (2, [
        ("21:15", CWLS1, OSKAR, "found a recipe for that spiced cider"),
        ("21:16", CWLS1, OSKAR, "2 cinnamon sticks, 4 cloves, orange peel, simmer 20 min"),
        ("21:18", CWLS1, ME, "saving this forever"),
        ("21:40", FC, TILLY, "anyone up for a quick dungeon?"),
        ("21:41", FC, ME, "me! swapping to healer"),
        ("21:47", PARTY, TILLY, "pulling big, good luck"),
        ("21:59", PARTY, ME, "that was closer than i'd like to admit"),
    ]),
    (4, [
        ("23:10", CWLS1, HANA, "the glamour is finally done, meet me at the fountain"),
        ("23:12", SAY, HANA, "well? what do you think of the coat?"),
        ("23:12", SAY, ME, "it's perfect. the blue really works"),
        ("00:20", CWLS1, HANA, "dye was Midnight Blue if you want to match"),
    ]),
    (7, [
        ("20:30", CWLS1, TILLY, "housing lottery entries close sunday, don't forget"),
        ("20:31", CWLS1, ME, "which plot are you going for?"),
        ("20:33", CWLS1, TILLY, "the small one by the water in the Lavender Beds"),
    ]),
    (9, [
        ("22:00", TELL_OUT, OSKAR, "thanks for the help earlier, i owe you one"),
        ("22:02", TELL_IN, OSKAR, "any time. bring snacks on thursday and we're even"),
    ]),
]


def pack(v):
    """Minimal MessagePack writer for the value types Chat 2 stores."""
    if v is None:
        return b"\xc0"
    if v is False:
        return b"\xc2"
    if isinstance(v, int):
        return bytes([v]) if v < 0x80 else b"\xcc" + bytes([v]) if v < 0x100 else b"\xce" + v.to_bytes(4, "big")
    if isinstance(v, bytes):
        return b"\xc4" + bytes([len(v)]) + v
    if isinstance(v, str):
        raw = v.encode("utf-8")
        head = bytes([0xA0 | len(raw)]) if len(raw) < 32 else b"\xda" + len(raw).to_bytes(2, "big")
        return head + raw
    head = bytes([0x90 | len(v)]) if len(v) < 16 else b"\xdc" + len(v).to_bytes(2, "big")
    return head + b"".join(map(pack, v))


def text(value, kind, link=None):
    return [0, [1, link, kind, None, None, False, value]]


def sender(kind, who):
    if kind in (STANDARD_EMOTE, SYSTEM):
        return []
    # The game links other players' names, never your own.
    name = text(who, kind, None if who == ME else [255, b"\x02\x27\x01\x03"])
    before, after = {TELL_OUT: (">> ", ": "), TELL_IN: ("", " >> "), PARTY: ("(", ") "), SAY: ("", ": "),
                     FC: ("[FC]<", "> "), CWLS1: ("[CWLS1]<", "> ")}.get(kind, ("", ""))
    return [text(before, kind), name, text(after, kind)] if before or after else [name]


def add(con, when, kind, who, line, receiver=1, deleted=False):
    if kind == CUSTOM_EMOTE:
        line = " " + line
    con.execute(
        "insert into messages (Id, Receiver, ContentId, Date, Sender, Content, SenderSource, ContentSource, "
        "ExtraChatChannel, Deleted, ChatType) values (?, ?, 0, ?, ?, ?, x'', x'', x'', ?, ?)",
        (uuid.uuid4().bytes, receiver, int(when.timestamp() * 1000), pack(sender(kind, who)),
         pack([text(line, kind)]), deleted, kind))


def create(folder):
    """An empty Chat 2 database, open in the same mode the game uses."""
    con = sqlite3.connect(str(Path(folder) / "chat-sqlite.db"), check_same_thread=False)
    con.execute("pragma journal_mode = wal")
    con.execute(
        "create table messages (Id blob primary key not null, Receiver integer not null, "
        "ContentId integer not null, Date integer not null, Sender blob not null, Content blob not null, "
        "SenderSource blob not null, ContentSource blob not null, ExtraChatChannel blob not null, "
        "Deleted boolean not null default false, ChatType integer, SourceKind integer, TargetKind integer)")
    con.commit()
    return con


def add_messenger(folder, when, tab, who, line):
    """One line in Messenger's text log. `tab` is who the conversation is with, or a channel name."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = when.astimezone(timezone(timedelta(hours=-5)))
    zone = stamp.strftime("%z")
    with open(folder / f"{tab}.txt", "ab") as f:
        f.write(f"[{stamp:%Y.%m.%d %H:%M:%S} {zone[:3]}:{zone[3:]}] From {who}@{WORLD}: {line}\r\n".encode("utf-8"))


def build(folder, now=None):
    now = now or datetime.now()
    today = (now if now.hour >= 12 else now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    if 6 <= now.hour < 12:
        today += timedelta(days=1)  # in the morning, "last night" is the night that just ended
    con = create(folder)
    for ago, lines in sorted(NIGHTS, reverse=True):
        for i, (clock, kind, who, line) in enumerate(lines):
            hour, minute = map(int, clock.split(":"))
            day = today - timedelta(days=ago) + timedelta(days=hour < 12)
            when = day.replace(hour=hour, minute=minute, second=i % 60)
            add(con, when, kind, who, line)
            if kind in (TELL_IN, TELL_OUT):  # both plugins save tells
                add_messenger(Path(folder) / "Messenger", when, f"{who}@{WORLD}", ME if kind == TELL_OUT else who, line)
    add(con, now, SYSTEM, "", "System messages like this one are left out.")
    con.commit()
    con.close()
