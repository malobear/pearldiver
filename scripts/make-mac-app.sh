#!/bin/sh
# Builds Pearldiver.app, so you can start Pearldiver with a double-click on a Mac.
# Keep the app in this folder: it runs the files next to it.
set -e
cd "$(dirname "$0")/.."
rm -rf Pearldiver.app
osacompile -o Pearldiver.app - 2>/dev/null <<'SCRIPT'
set here to do shell script "dirname " & quoted form of (POSIX path of (path to me))
do shell script "cd " & quoted form of here & "; /usr/bin/nohup /usr/bin/python3 pearldiver.py > /dev/null 2>&1 < /dev/null &"
SCRIPT
codesign -v Pearldiver.app
echo "Made Pearldiver.app. Double-click it to start."
