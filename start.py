"""Sets up TicketFactory and starts it. Run: python start.py (add "test" to run the tests)."""

import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PORT = "8001"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*command, folder="backend"):
    subprocess.run(command, cwd=ROOT / folder, check=True)


def main():
    node, npm = shutil.which("node"), shutil.which("npm")
    if sys.version_info < (3, 12):
        sys.exit("TicketFactory needs Python 3.12 or newer: https://www.python.org/downloads/")
    if node is None or npm is None:
        sys.exit("TicketFactory needs Node.js: https://nodejs.org/en/download")
    version = subprocess.run([node, "--version"], capture_output=True, text=True, check=True)
    if int(version.stdout.strip().lstrip("v").split(".")[0]) < 22:
        sys.exit(f"TicketFactory needs Node.js 22 or newer, and this is {version.stdout.strip()}: "
                 "https://nodejs.org/en/download")

    if not PYTHON.exists():
        venv.create(VENV, with_pip=True)
    run(PYTHON, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
        "-r", "requirements.txt")
    # --ignore-scripts stops downloaded packages from running their own code here.
    run(npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund", folder="frontend")
    run(npm, "run", "build", folder="frontend")

    if sys.argv[1:] == ["test"]:
        run(PYTHON, "manage.py", "test")
        return
    run(PYTHON, "manage.py", "migrate", "--verbosity", "0")
    print(f"\nOpen http://localhost:{PORT} in your browser. Press Ctrl+C here to stop.\n", flush=True)
    run(PYTHON, "manage.py", "runserver", f"localhost:{PORT}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as error:
        sys.exit(f"\nStopped: this step failed (its message is above): {error.cmd}")
