#!/usr/bin/env python3

import os
import sys
import json
import time
from pathlib import Path
from urllib.parse import quote

import requests


# ============================================================
# CONFIG
# ============================================================

SERVER = os.environ.get(
    "RAKIB_GALLERY_URL",
    "https://rakib-gallery-api6.onrender.com"
).rstrip("/")

STORAGE = Path(
    os.environ.get(
        "RAKIB_GALLERY_STORAGE",
        "/storage/emulated/0"
    )
)

STATE_FILE = Path.home() / ".rakib_gallery_sync.json"

SYNC_INTERVAL = int(
    os.environ.get("RAKIB_GALLERY_INTERVAL", "60")
)

SKIP_DIRS = {"data", "obb"}


# ============================================================
# STATE
# ============================================================

def load_state():
    if not STATE_FILE.exists():
        return {}

    try:
        return json.loads(
            STATE_FILE.read_text()
        )
    except Exception:
        return {}


def save_state(state):
    STATE_FILE.write_text(
        json.dumps(
            state,
            indent=2
        )
    )


# ============================================================
# PATH HELPERS
# ============================================================

def normalize_path(path):
    return str(path).replace("\\", "/").lstrip("/")


def should_skip(relative_path):
    """
    Android restricts these two shared-storage subfolders on modern versions.
    Everything else under shared internal storage is included.
    """
    parts = Path(relative_path).parts
    return (
        len(parts) >= 2
        and parts[0].lower() == "android"
        and parts[1].lower() in SKIP_DIRS
    )


# ============================================================
# PAIR DEVICE
# ============================================================

def pair(code):

    print()
    print("🔗 Pairing with Rakib Gallery...")
    print("Server:", SERVER)
    print()

    try:
        response = requests.post(
            SERVER + "/api/device/pair/claim",
            json={
                "code": str(code).strip()
            },
            timeout=30
        )
    except Exception as e:
        print("❌ Connection error:", e)
        return False

    try:
        data = response.json()
    except Exception:
        print("❌ Invalid server response")
        print(response.text[:500])
        return False

    if not response.ok or not data.get("ok"):
        print(
            "❌ Pairing failed:",
            data.get("error", "Unknown error")
        )
        return False

    state = {
        "server": SERVER,
        "deviceId": data["device"]["id"],
        "deviceName": data["device"]["name"],
        "token": data["token"],
        "pairedAt": int(time.time()),
        "files": {}
    }

    save_state(state)

    print()
    print("✅ Pairing successful!")
    print()
    print("Device :", state["deviceName"])
    print("ID     :", state["deviceId"])
    print("State  :", STATE_FILE)
    print()

    return True


# ============================================================
# SCAN ALL SHARED INTERNAL STORAGE
# ============================================================

def scan_files():
    """
    Recursively scan all accessible files under shared internal storage.
    No folder allowlist or extension filter is used.
    Android/data and Android/obb are skipped because Android commonly
    blocks access to them for ordinary storage apps on Android 11+.
    """

    if not STORAGE.exists():
        print("❌ Android shared storage not found:", STORAGE)
        print("Run: termux-setup-storage")
        return []

    files = []

    for current_root, dirs, filenames in os.walk(
        STORAGE,
        topdown=True,
        followlinks=False
    ):
        current_path = Path(current_root)

        # Do not follow directory symlinks or descend into Android-restricted
        # app-private folders. Keep hidden folders and files included.
        kept_dirs = []
        for dirname in dirs:
            child = current_path / dirname
            relative_dir = child.relative_to(STORAGE)

            if child.is_symlink():
                continue

            if should_skip(relative_dir):
                continue

            kept_dirs.append(dirname)

        dirs[:] = kept_dirs

        for filename in filenames:
            path = current_path / filename

            try:
                if path.is_symlink() or not path.is_file():
                    continue

                files.append(path)
            except (OSError, PermissionError):
                continue

    return files


# ============================================================
# UPLOAD
# ============================================================

def upload_file(session, token, path):

    try:
        relative = normalize_path(
            path.relative_to(STORAGE)
        )

        size = path.stat().st_size

    except (OSError, ValueError):
        return False

    headers = {
        "x-device-token": token,
        "x-file-path": quote(
            relative,
            safe="/"
        )
    }

    try:

        with path.open("rb") as file:

            response = session.put(
                SERVER + "/api/sync/file",
                headers=headers,
                data=file,
                timeout=300
            )

        if response.ok:

            print(
                "⬆️",
                relative,
                f"({size / 1024 / 1024:.1f} MB)"
            )

            return True

        print(
            "❌ Upload failed:",
            relative,
            response.status_code,
            response.text[:200]
        )

    except Exception as e:

        print(
            "❌ Upload error:",
            relative,
            e
        )

    return False


# ============================================================
# ONE SYNC
# ============================================================

def sync_once():

    state = load_state()

    token = state.get("token")

    if not token:

        print()
        print("❌ Device is not paired.")
        print()
        print("Use:")
        print("python3 sync.py --pair CODE")
        print()

        return False

    session = requests.Session()

    files = scan_files()

    print()
    print(
        f"📱 Found {len(files)} files"
    )
    print()

    uploaded = 0

    known_files = state.setdefault(
        "files",
        {}
    )

    for path in files:

        try:

            relative = normalize_path(
                path.relative_to(STORAGE)
            )

            stat = path.stat()

            current = {
                "size": stat.st_size,
                "mtime": stat.st_mtime_ns
            }

            old = known_files.get(relative)

            if old == current:
                continue

            if upload_file(
                session,
                token,
                path
            ):

                known_files[relative] = current

                save_state(state)

                uploaded += 1

        except (
            FileNotFoundError,
            PermissionError,
            OSError
        ):
            continue

    save_state(state)

    print()
    print(
        f"✅ Sync complete | uploaded: {uploaded}"
    )
    print()

    return True


# ============================================================
# MAIN
# ============================================================

def main():

    if len(sys.argv) >= 3:

        if sys.argv[1] == "--pair":

            pair(sys.argv[2])
            return

    if "--once" in sys.argv:

        sync_once()
        return

    print()
    print("╔══════════════════════════════════════╗")
    print("║       RAKIB GALLERY SYNC             ║")
    print("╚══════════════════════════════════════╝")
    print()

    print("Server :", SERVER)
    print("Storage:", STORAGE)
    print("Every  :", SYNC_INTERVAL, "seconds")
    print()

    while True:

        try:

            sync_once()

        except KeyboardInterrupt:

            print()
            print("👋 Sync stopped.")
            break

        except Exception as e:

            print(
                "❌ Sync error:",
                e
            )

        time.sleep(SYNC_INTERVAL)


if __name__ == "__main__":
    main()

