<p align="center"><img src="brand/logo.svg" alt="Pearldiver logo: a pearl shaped like a speech bubble" width="112"></p>

# Pearldiver: search and read back your FFXIV chat history

**English** · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Français](README.fr.md)

[![Tests](https://github.com/malobear/pearldiver/actions/workflows/tests.yml/badge.svg)](https://github.com/malobear/pearldiver/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Pearldiver is a free, open-source chat log viewer for Final Fantasy XIV (FFXIV).** It searches the
history saved by the [Chat 2](https://github.com/Infiziert90/ChatTwo) (ChatTwo) and
[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger) Dalamud plugins and lets you read it
back in your browser, night by night, even when the game is closed. Linkshells, tells, free company,
party, say and emotes are all there. Everything stays on your computer.

It's for the morning after: what plot did she say, when are we meeting, what was that song?

**[Download](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)** · [Install](#install) · [Search tips](#search-tips) · [Privacy](#privacy)

![Pearldiver showing last night's FFXIV linkshell chat, with a list of nights and channels on the left](docs/screenshots/last-night.png)

## What it does

- **Reads like a conversation.** Chat is grouped into nights that run noon to noon, so a session that goes
  past midnight stays in one piece. Quiet spells are marked, so you can see where a conversation picked up again.
- **Searches every night at once.** Click a result to jump to that line, with everything said around it.
- **Works with the game closed.** It reads the history your plugins have already saved.
- **Works with Chat 2, Messenger or both.** With both, a tell they each saved shows up once.
- **Updates live while you play.** New messages show up within a couple of seconds.
- **Shows only the channels you want.** Tick one linkshell on its own, or mix in tells, party and emotes.
- **Names your linkshells.** Call them what you like instead of "Cross-world linkshell 5".
- **Speaks English, Japanese, German and French.** It starts in your browser's language, and the menu at the top
  left changes it. The chat itself stays as people wrote it.
- **Has light and dark themes** that follow your computer's setting.

![Searching FFXIV chat history for the word plot, with matches from different nights](docs/screenshots/search.png)

## Install

You need Python 3.9 or newer, and at least one of these plugins, which save the history:

- **[Chat 2](https://github.com/Infiziert90/ChatTwo)** saves every chat channel. This is the one to get.
- **[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger)** saves tells, plus any channels you've
  opened as Messenger tabs.

There's nothing else to install.

1. **[Download Pearldiver](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)** and unzip it
   somewhere you'll keep it.
2. **Start it:**
   - **Windows:** install [Python](https://www.python.org/downloads/) if you don't have it, then double-click `pearldiver.py`.
   - **Mac:** open Terminal in the folder and run `python3 pearldiver.py`. If your Mac offers to install
     developer tools, say yes: that's how it gets Python.
   - **Linux:** run `python3 pearldiver.py` in the folder.
3. Your browser opens at `http://localhost:4714`. That's it.

**Want a Mac app to double-click?** Run `sh scripts/make-mac-app.sh` once. It makes `Pearldiver.app` in the same
folder. Keep it there, because it needs the files next to it.

**Just looking?** `python3 pearldiver.py --demo` opens it with made-up chat, no game needed. The screenshots here
come from the demo.

Pearldiver was built on a Mac with XIV on Mac. The tests also run on Windows and Linux, but it hasn't had much
real use there yet, so please [open an issue](https://github.com/malobear/pearldiver/issues) if something's off.

## Search tips

| Type | To find |
|---|---|
| `cherry tree` | Messages with both words, in any order |
| `"cherry tree"` | Those words together |
| `from:tilly` | Everything Tilly said |
| `from:tilly plot` | Tilly's messages about a plot |

Search looks through the channels you have ticked. Press `/` to jump to the search box.

## Settings

Settings are optional. Copy `settings.example.json` to `settings.json` and change what you need:

```json
{
  "names": { "ls1": "My static", "cwls1": "Midnight Crew" },
  "start_with": ["cwls1", "tell", "party"]
}
```

- **`names`** renames channels. Linkshells are `ls1` to `ls8`, cross-world linkshells are `cwls1` to `cwls8`.
- **`start_with`** picks the channels ticked the first time you open it. The others are `say`, `shout`, `tell`,
  `party`, `alliance`, `fc`, `novice`, `emote` and `pvp`.
- **`messenger_folder`** is Messenger's log folder. You only need it if Pearldiver can't find it: it already
  looks next to Chat 2's folder, and in the folder picked in Messenger's own settings.
- **`folder`** is Chat 2's folder, if Pearldiver can't find it. The usual places are:

| System | Folder |
|---|---|
| Windows | `%APPDATA%\XIVLauncher\pluginConfigs\ChatTwo` |
| Mac (XIV on Mac) | `~/Library/Application Support/XIV on Mac/pluginConfigs/ChatTwo` |
| Linux (XIVLauncher.Core) | `~/.xlcore/pluginConfigs/ChatTwo` |

## Privacy

- **Nothing is uploaded.** No accounts, no analytics, no outside requests.
- **Only your computer can open the page.** It isn't shared on your network.
- **Your history is never changed.** Pearldiver reads a copy, so it can't lock or damage anything the game is using.
- **It doesn't touch the game.** It isn't a plugin, and it can't send messages.

Your chat has other people's words in it too. Ask before you share a log or a screenshot.

There's more in [how it works](docs/how-it-works.md).

## Questions

**Where does FFXIV save chat logs?**
The game keeps its own log files, but they're hard to read and don't go back very far. Chat 2 keeps a fuller
history in a database called `chat-sqlite.db`, and Messenger keeps a text file for each person you send tells
to. Pearldiver reads both.

**How far back does it go?**
To whenever you installed Chat 2, unless you've cleared its history. If you used Messenger before that, your
older tells show up too.

**Does it work with XIV Messenger on its own?**
Yes. You'll see your tells and any channels Messenger logs. Messenger's group tabs are left out, because its
files don't say which channel each message came from.

**Can I read old tells and linkshell messages with the game closed?**
Yes. Open Pearldiver and tick the channels you want.

**Doesn't Chat 2 already have a history window?**
It does: type `/chat2Viewer` in game. Pearldiver is for reading outside the game, by night, with quick search.

**It says no history was found.**
Check that Chat 2 or Messenger is installed and has saved some chat. If they're in an unusual place, set
`folder` or `messenger_folder` in `settings.json`.

**How do I stop it?**
Press Ctrl+C in its window, or just close the page. It stops by itself after an hour with no page open.

## More for FFXIV players

- [XIVKit](https://xivkit.com/): FFXIV tools, links and a Dalamud plugin directory
- [Barkeep](https://github.com/malobear/Barkeep): save, load and share hotbar layouts
- [Lucky Dauber](https://github.com/malobear/lucky-dauber): a bingo helper for venue nights

## Good to know

Pearldiver is a fan-made tool. It isn't made by, or affiliated with, the Chat 2 or XIV Messenger developers, Dalamud,
XIVLauncher or Square Enix. FINAL FANTASY is a registered trademark of Square Enix Holdings Co., Ltd.

## License

[MIT](LICENSE)
