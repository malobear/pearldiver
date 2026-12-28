<p align="center"><img src="brand/logo.svg" alt="Pearldiver-Logo: eine Perle in Form einer Sprechblase" width="112"></p>

# Pearldiver: deinen FFXIV-Chatverlauf durchsuchen und nachlesen

[English](README.md) · [日本語](README.ja.md) · **Deutsch** · [Français](README.fr.md)

**Pearldiver ist ein kostenloser Open-Source-Betrachter für Chatlogs aus Final Fantasy XIV (FFXIV).** Er durchsucht den
Verlauf, den die Dalamud-Plugins [Chat 2](https://github.com/Infiziert90/ChatTwo) (ChatTwo) und
[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger) speichern, und zeigt ihn dir Abend für Abend im
Browser, auch wenn das Spiel geschlossen ist. Kontaktkreise, Flüstern, Freie Gesellschaft, Gruppe, Sagen und Emotes
sind alle dabei. Alles bleibt auf deinem Computer.

Gedacht für den Morgen danach: Welches Grundstück war das, wann treffen wir uns, wie hieß das Lied?

**[Herunterladen](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)** · [Installation](#installation) · [Suchtipps](#suchtipps) · [Datenschutz](#datenschutz)

![Pearldiver zeigt auf Deutsch den Chat von gestern Abend, links eine Liste der Abende und Kanäle](docs/screenshots/last-night.de.png)

## Was es kann

- **Liest sich wie ein Gespräch.** Ein Abend geht von Mittag bis Mittag. Was nach Mitternacht weitergeht, bleibt also zusammen.
- **Durchsucht alle Abende auf einmal.** Ein Klick auf einen Treffer zeigt dir die Stelle mit allem, was drumherum gesagt wurde.
- **Funktioniert ohne laufendes Spiel.** Pearldiver liest den Verlauf, den deine Plugins schon gespeichert haben.
- **Versteht Chat 2, Messenger oder beide.** Haben beide dieselbe Nachricht gespeichert, siehst du sie nur einmal.
- **Aktualisiert sich beim Spielen.** Neue Nachrichten erscheinen nach wenigen Sekunden.
- **Zeigt nur die Kanäle, die du willst.** Deinen Kontaktkreisen kannst du eigene Namen geben.
- **Spricht Deutsch, Englisch, Japanisch und Französisch.** Zuerst gilt die Sprache deines Browsers, oben links kannst du sie ändern. Der Chat selbst wird nicht übersetzt.

## Installation

Du brauchst Python 3.9 oder neuer und mindestens eines dieser Plugins, die den Verlauf speichern:

- **[Chat 2](https://github.com/Infiziert90/ChatTwo)** speichert alle Chatkanäle. Das ist die beste Wahl.
- **[XIV Messenger](https://github.com/NightmareXIV/XIVInstantMessenger)** speichert geflüsterte Nachrichten und alle Kanäle, die du als Messenger-Tab geöffnet hast.

1. **[Lade Pearldiver herunter](https://github.com/malobear/pearldiver/archive/refs/heads/main.zip)** und entpacke es an einem Ort, an dem es bleiben kann.
2. **Starte es:**
   - **Windows:** Installiere [Python](https://www.python.org/downloads/), falls es fehlt, und doppelklicke auf `pearldiver.py`.
   - **Mac:** Öffne das Terminal im Ordner und gib `python3 pearldiver.py` ein. Falls dein Mac Entwicklertools installieren möchte, stimme zu.
   - **Linux:** Gib im Ordner `python3 pearldiver.py` ein.
3. Dein Browser öffnet `http://localhost:4714`. Fertig.

Nur mal schauen? `python3 pearldiver.py --demo` zeigt dir erfundenen Chat, ganz ohne Spiel.

## Suchtipps

| Eingabe | Findet |
|---|---|
| `cherry tree` | Nachrichten mit beiden Wörtern, egal in welcher Reihenfolge |
| `"cherry tree"` | Genau diese Wörter hintereinander |
| `from:tilly` | Alles, was Tilly gesagt hat |
| `from:tilly plot` | Tillys Nachrichten mit dem Wort „plot“ |

Durchsucht werden die Kanäle, die du angekreuzt hast. Mit `/` springst du ins Suchfeld.

## Einstellungen

Einstellungen sind freiwillig. Kopiere `settings.example.json` als `settings.json` und ändere, was du brauchst. Mit
`names` benennst du Kanäle um, mit `start_with` legst du fest, welche am Anfang angekreuzt sind. Kontaktkreise heißen dort
`ls1` bis `ls8`, Welten-Kontaktkreise `cwls1` bis `cwls8`. Findet Pearldiver keinen Verlauf, trage bei `folder` den Ordner
von Chat 2 oder bei `messenger_folder` den Log-Ordner von Messenger ein. Mehr dazu steht im
[englischen README](README.md#settings).

## Datenschutz

- **Nichts wird hochgeladen.** Keine Konten, keine Statistiken, keine Verbindungen nach außen.
- **Nur dein Computer kann die Seite öffnen.** Sie ist nicht in deinem Netzwerk sichtbar.
- **Dein Verlauf wird nie verändert.** Pearldiver liest eine Kopie der Datenbank und kann nichts beschädigen, was das Spiel gerade benutzt.
- **Das Spiel bleibt unberührt.** Pearldiver ist kein Plugin und kann keine Nachrichten senden.

In deinem Chat stehen auch die Worte anderer. Frag nach, bevor du Logs oder Screenshots teilst.

## Rückmeldung

Etwas geht nicht oder klingt auf Deutsch seltsam? [Melde es hier](https://github.com/malobear/pearldiver/issues), gern auch auf Deutsch.

Pearldiver ist ein Fanprojekt und steht in keiner Verbindung zu den Entwicklern von Chat 2 oder XIV Messenger, zu Dalamud,
XIVLauncher oder Square Enix. FINAL FANTASY ist eine eingetragene Marke von Square Enix Holdings Co., Ltd. Lizenz: [MIT](LICENSE).
