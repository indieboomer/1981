"""
Entry point for 1981.
Run:    python main.py
Build:  python build.py   →  dist/1981/1981.exe
"""
import os
import sys

# Ensure the project root is on the path when run as a frozen EXE
if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(sys.executable))

from game import Game


def main():
    Game().run()


if __name__ == '__main__':
    main()
