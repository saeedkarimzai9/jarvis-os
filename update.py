import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO_ZIP = "https://github.com/saeedkarimzai9/jarvis-os/archive/refs/heads/main.zip"
ROOT = Path(__file__).resolve().parent
PRESERVE = {".git", ".venv", "models", "__pycache__", "logs", "data"}
PRESERVE_FILES = {"jarvis_memory.json", "settings.json", ".env", ".jarvis_requirements.sha256"}

def log(message):
    print("[JARVIS updater] " + message)

def update_sources():
    with tempfile.TemporaryDirectory(prefix="jarvis-update-") as temp:
        archive = Path(temp) / "latest.zip"
        request = urllib.request.Request(REPO_ZIP, headers={"User-Agent": "JARVIS-OS-Updater"})
        with urllib.request.urlopen(request, timeout=30) as response, archive.open("wb") as out:
            shutil.copyfileobj(response, out)
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(temp)
        roots = [p for p in Path(temp).iterdir() if p.is_dir()]
        if not roots:
            raise RuntimeError("GitHub update archive was empty.")
        source = roots[0]
        for item in source.iterdir():
            if item.name in PRESERVE or item.name in PRESERVE_FILES:
                continue
            destination = ROOT / item.name
            if item.is_dir():
                if destination.exists():
                    shutil.rmtree(destination)
                shutil.copytree(item, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            else:
                temporary = ROOT / (item.name + ".update-tmp")
                shutil.copy2(item, temporary)
                os.replace(temporary, destination)

def install_dependencies_if_changed():
    requirements = ROOT / "requirements.txt"
    if not requirements.exists():
        return
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    marker = ROOT / ".jarvis_requirements.sha256"
    if marker.exists() and marker.read_text(encoding="utf-8").strip() == digest:
        return
    python = ROOT / ".venv" / "Scripts" / "python.exe"
    if not python.exists():
        python = Path(sys.executable)
    log("Installing updated Python packages (only when requirements change)...")
    import subprocess
    subprocess.check_call([str(python), "-m", "pip", "install", "-r", str(requirements)])
    marker.write_text(digest, encoding="utf-8")

def main():
    try:
        log("Checking GitHub for updates...")
        update_sources()
        log("Application files are up to date.")
        install_dependencies_if_changed()
    except Exception as exc:
        log("Update check failed; continuing with the installed version.")
        log(str(exc))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
