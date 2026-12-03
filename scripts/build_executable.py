"""Builds a standalone ServeSync executable with PyInstaller.

This is entirely optional - `py -3 main.py` runs the development version
without PyInstaller installed at all. Use this only to hand someone a
single file they can run without a Python install.

Run:
    py -3 -m pip install pyinstaller
    py -3 scripts/build_executable.py

The result is dist/ServeSync.exe (or dist/ServeSync on macOS/Linux).
styles/style_template.qss and assets/fonts/Inter.ttf are bundled as
read-only data (both are loaded by path at runtime); data/*.json is NOT
bundled - core/paths.py makes every repository write next to the
executable instead of into PyInstaller's temporary extraction folder, so
user data persists between runs of the built executable the same way it
does for `py -3 main.py`.
"""

import os
import subprocess
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# PyInstaller's --add-data takes "source<SEP>dest", and that separator is
# platform-specific (";" on Windows collides with PATH-style ":" elsewhere).
SEP = ";" if os.name == "nt" else ":"


def main() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller isn't installed. Run: py -3 -m pip install pyinstaller")
        sys.exit(1)

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name=ServeSync",
        "--onefile",
        "--windowed",
        "--noconfirm",
        f"--add-data=styles/style_template.qss{SEP}styles",
        f"--add-data=assets/fonts/Inter.ttf{SEP}assets/fonts",
        os.path.join(PROJECT_ROOT, "main.py"),
    ]
    print("Running:", " ".join(command))
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)
    print("\nBuilt. Find the executable in dist/.")


if __name__ == "__main__":
    main()
