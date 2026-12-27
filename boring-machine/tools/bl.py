#!/usr/bin/env python3
"""Run Blender headless on assemble.py, at most 2 at once for this project (16 GB machine shared with other jobs).

usage: python3 tools/bl.py [assemble.py args...]
Slots are OS file locks: they free themselves when the process exits.
"""
import fcntl
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
NOISE = re.compile(r"^(Blender [0-9]|Fra:|Saved:|Time:|\s*$)|Read prefs|INFO|Blender quit|Saved: |DeprecationWarning|use_nodes = True")

(ROOT / "build").mkdir(exist_ok=True)
slots = [open(ROOT / f"build/.slot{i}", "w") for i in (1, 2)]
held = None
while held is None:
    for f in slots:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            held = f
            break
        except BlockingIOError:
            pass
    else:
        time.sleep(0.5)
p = subprocess.Popen([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                      str(ROOT / "tools/assemble.py"), "--", *sys.argv[1:]],
                     cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for line in p.stdout:
    if not NOISE.search(line):
        print(line, end="", flush=True)
sys.exit(p.wait())
