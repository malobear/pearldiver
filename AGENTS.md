# Project conventions

## Attribution

- No AI attribution anywhere: no co-author or session trailers, no "generated with" lines, and no
  AI branding in branch names, commit messages, pull requests, file names or file contents.
- Commits carry only the repo owner's authorship. Use plain, descriptive branch names.

## Writing

- No em dashes in docs, page copy or commit messages. Use a period, comma, colon or parentheses.
- Write for players, not developers. Say what a thing does before how it works.

## Translations

- Page text lives in `web/lang.js`, in English, Japanese, German and French. Change all four together.
- Use the game's own terms for game things. Its log filter settings have the channel names.
- German says "du", French says "vous", Japanese uses the polite form.
- `README.ja.md`, `README.de.md` and `README.fr.md` are shorter versions of `README.md`. Keep them in step.

## Privacy

- Never commit real chat. Screenshots, tests and examples use the invented chat in `demo.py`.
- `settings.json` and `*.db` files stay out of git.
- Pearldiver stays local: no analytics, no outside requests, no listening beyond this computer.

## Code

- Python standard library only, working on Python 3.9 (the version that ships with Apple's tools).
- Never open or write to Chat 2's live database. Copy it and read the copy.
- Only ever read Messenger's text files.
- Run `python3 -m unittest discover -s tests` before committing.
