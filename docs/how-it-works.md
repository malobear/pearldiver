# How Pearldiver works

Pearldiver is a small Python program and one web page. It has no dependencies to install.

| File | What it does |
|---|---|
| `pearldiver.py` | Reads Chat 2's history and serves the page to your own computer |
| `web/` | The page: nights, search, channels and live updates |
| `demo.py` | Made-up chat for `--demo`, the screenshots and the tests |
| `tests/` | Tests, run on Windows, macOS and Linux for every change |

## Where the history comes from

Chat 2 saves chat to a SQLite database called `chat-sqlite.db` in its plugin folder. Each message has a
time, a channel number, a sender and the text. The sender and text are stored as MessagePack, which
Pearldiver decodes itself.

Pearldiver only reads player chat. System lines, NPC dialogue, loot and battle messages are skipped, and
so is anything Chat 2 has marked as deleted.

## Why it can't break your chat history

The game writes to the database while you play, so Pearldiver never opens it. Instead it:

1. Checks whether the database files have changed.
2. Copies them to a private temporary folder. On a Mac this is an instant clone.
3. Checks that nothing changed during the copy, and tries again if it did.
4. Reads the new messages from the copy.

The copy is deleted when Pearldiver stops normally. If it's force-quit or the computer crashes, the copy
stays in the system's temporary folder until that gets cleaned up.

## Why it stays private

- The page is only served to your own computer (`127.0.0.1`), not to your network.
- Requests addressed to any other name are refused, which stops other websites from reaching it.
- The page isn't allowed to load anything from the internet.
- It makes no outside requests, and has no accounts or analytics.

Other programs running on your computer could still open the page, the same as they could already read
Chat 2's database.

## Nights

A night runs from noon to noon, in your computer's time zone. A session that goes past midnight stays in
one piece, filed under the day it started.

## Limits

- All your player chat is loaded into the page, which keeps search instant. In a test with 300,000
  messages, the first load took about 8 seconds on an Apple M5 Mac, and new messages after that were instant.
- Linkshell numbers belong to a character and can change when you leave one. If you play several
  characters, "Linkshell 1" can mean a different linkshell on each.
- The channels you tick are remembered by your browser, not in a file.
