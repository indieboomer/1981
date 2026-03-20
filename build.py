"""
Run this script to build a standalone Windows EXE.
Usage:  python build.py
Output: dist/1981/1981.exe  (folder with all dependencies)
        dist/1981.exe        (single-file, slower startup but portable)

Requires:  pip install pyinstaller
"""
import subprocess
import sys
import os

def build():
    here = os.path.dirname(os.path.abspath(__file__))

    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--name=1981',
        '--onedir',                  # folder build — faster startup
        '--windowed',                # no console window
        '--noconfirm',
        '--clean',
        # Bundle the assets folder
        f'--add-data={os.path.join(here, "assets")};assets',
        os.path.join(here, 'main.py'),
    ]

    print("Building 1981.exe ...")
    result = subprocess.run(cmd, cwd=here)
    if result.returncode == 0:
        print("\nBuild successful.")
        print(f"Executable: {os.path.join(here, 'dist', '1981', '1981.exe')}")
    else:
        print("\nBuild FAILED. Check output above.")
        sys.exit(1)

if __name__ == '__main__':
    build()
