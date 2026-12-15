"""Configuration constants and paths for XPL Profile Manager."""

from pathlib import Path
from typing import Final
import platform


# Package constants
PACKAGE_NAME: Final[str] = "com.ggv.roworldsea.website"
XPL_PACKAGE: Final[str] = "eu.faircode.xlua"

# Database paths (Windows dev / Android device) - will be auto-detected
DB_PATH_WINDOWS: Final[str] = (
    r"C:\Users\mindvoe\Documents\androidgamespoof"
    r"\xplex-1732d7ca-138c-4554-9ca0-16c6d2557fe0\xlua.db"
)
DB_PATH_ANDROID_BASE: Final[str] = "/data/misc"
DB_PATH_OLD_ANDROID_BASE: Final[str] = "/data/system"

# Profiles directory
PROFILES_DIR: Final[Path] = Path.home() / ".xpl_profiles"

# Version info
VERSION: Final[str] = "2.1.0"
APP_NAME: Final[str] = "XPL Profile Manager"

# Shell paths
TERMUX_BIN: Final[str] = "/data/data/com.termux/files/usr/bin"
SYSTEM_BIN: Final[str] = "/system/bin"

# Guest cache paths
GUEST_PREFS_TO_DELETE: Final[list[str]] = [
    "RIVERSDK_LOGIN_SP_STORAGE.xml",
    "RIVERSDK_REALITIME_LOGIN_SP_STORAGE.xml",
    "RIVERSDK_GLOBAL_LOGIN_SP_STORAGE.xml",
]

GUEST_DBS_TO_DELETE: Final[list[str]] = [
    "RiverSDK*",
    "WebOperations*",
]

GUEST_DIRS_TO_DELETE: Final[list[str]] = [
    "app_webview",
    "river_sdk",
    "river_logs",
    "WebView",
    "cache",
    "code_cache",
    "no_backup",
]

# UI marker (Windows compatible)
MARKER: Final[str] = ">"

# Color theme (MiTool-inspired)
ORANGE: Final[str] = "bold color(208)"
WHITE: Final[str] = "bold white"
DIM: Final[str] = "dim"
RED: Final[str] = "bold red"
GREEN: Final[str] = "bold green"
CYAN: Final[str] = "bold cyan"
YELLOW: Final[str] = "bold yellow"
MAGENTA: Final[str] = "bold magenta"


def get_db_path() -> str:
    """Auto-detect XPL database path (mimics XPL-EX app logic)."""
    if platform.system() == "Windows":
        return DB_PATH_WINDOWS
    
    import subprocess
    import os
    
    # Search /data/misc/xplex-*/xlua.db (new)
    for base in [DB_PATH_ANDROID_BASE, DB_PATH_OLD_ANDROID_BASE]:
        if not os.path.exists(base):
            continue
        result = subprocess.run(
            ["su", "-c", f"ls {base}/xplex-*/xlua.db 2>/dev/null | head -1"],
            capture_output=True, text=True, shell=False
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    
    # Fallback: try old prefix
    for base in [DB_PATH_ANDROID_BASE, DB_PATH_OLD_ANDROID_BASE]:
        if not os.path.exists(base):
            continue
        result = subprocess.run(
            ["su", "-c", f"ls {base}/xlua/xlua.db 2>/dev/null"],
            capture_output=True, text=True, shell=False
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    
    # Default fallback
    return f"{DB_PATH_ANDROID_BASE}/xplex-1732d7ca-138c-4554-9ca0-16c6d2557fe0/xlua.db"