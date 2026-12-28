# How Pearldiver works

Pearldiver is a small Python program and one web page. It has no dependencies to install.

| File | What it does |
|---|---|
| `pearldiver.py` | Reads the saved history and serves the page to your own computer |
| `web/` | The page: nights, search, channels and live updates |
| `web/lang.js` | Every word on the page, in each language |
| `demo.py` | Made-up chat for `--demo`, the screenshots and the tests |
| `tests/` | Tests, run on Windows, macOS and Linux for every change |

## Where the history comes from

Chat 2 saves chat to a SQLite database called `chat-sqlite.db` in its plugin folder. Each message has a
time, a channel number, a sender and the text. The sender and text are stored as MessagePack, which
Pearldiver decodes itself.

Pearldiver only reads player chat. System lines, NPC dialogue, loot and battle messages are skipped, and
so is anything Chat 2 has marked as deleted.

XIV Messenger saves plain text instead, one file per conversation, named after the other player or the channel.
Each line has a time, who said it and the message. Its own notices, such as "message could not be sent", are
skipped. So are group tabs, because their files don't say which channel a message came from.

## Using both plugins

Chat 2 and Messenger often save the same tell, about a second apart. Pearldiver treats two copies as one message
when they have the same channel, the same person, the same direction and the same words, within 15 seconds.
Each copy can only be matched once, so saying "lol" twice still shows twice.

A new message that only Messenger has saved waits up to 10 seconds, in case Chat 2 is about to save it too.

## Why it can't break your chat history

The game writes to the database while you play, so Pearldiver never opens it. Instead it:

1. Checks whether the database files have changed.
2. Copies them to a private temporary folder. On a Mac this is an instant clone.
3. Checks that nothing changed during the copy, and tries again if it did.
4. Reads the new messages from the copy.

Messenger's text files are only ever read, a little at a time as they grow.

The copy is deleted when Pearldiver stops normally. If it's force-quit or the computer crashes, the copy
stays in the system's temporary folder until that gets cleaned up.

## Why it stays private

- The page is only served to your own computer (`127.0.0.1`), not to your network.
- Requests addressed to any other name are refused, which stops other websites from reaching it.
- The page isn't allowed to load anything from the internet.
- It makes no outside requests, and has no accounts or analytics.

Other programs running on your computer could still open the page, the same as they could already read
your plugins' files.

## Nights

A night runs from noon to noon, in your computer's time zone. A session that goes past midnight stays in
one piece, filed under the day it started.

## Languages

The page starts in your browser's language if it has it, and in English if not. Dates and times follow the
language you pick. Channel names are the ones the game uses in its own log filters. The messages Pearldiver
prints in its own window are in English only.

To fix a translation, change it in `web/lang.js`. To add a language, copy the `en` block there, give it the
language's two-letter code and translate the right-hand side. Keep the words in `{curly brackets}` as they are.
It shows up in the menu by itself.

## Limits

- All your player chat is loaded into the page, which keeps search instant. In a test with 300,000
  messages, the first load took about 8 seconds on an Apple M5 Mac, and new messages after that were instant.
- Linkshell numbers belong to a character and can change when you leave one. If you play several
  characters, "Linkshell 1" can mean a different linkshell on each.
- The channels you tick and the language you pick are remembered by your browser, not in a file.
