"""Database operations for XPL Profile Manager."""

import json
import shlex
import subprocess
import time
import platform
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from xpl_manager.config import (
    DB_PATH_ANDROID_BASE,
    DB_PATH_OLD_ANDROID_BASE,
    DB_PATH_WINDOWS,
    PACKAGE_NAME,
    PROFILES_DIR,
    get_db_path,
)
from xpl_manager.hooks import HOOK_TO_SETTING
from xpl_manager.models import Profile


class DatabaseError(Exception):
    pass


def run_root(cmd: str, timeout: int = 30, capture: bool = True) -> subprocess.CompletedProcess:
    """Execute command as root via su.
    
    Args:
        cmd: Command to execute
        timeout: Timeout in seconds
        capture: If True, capture stdout/stderr. If False, redirect to /dev/null.
    """
    if platform.system() == "Windows":
        raise DatabaseError("Root commands require Android/Termux environment (su not available on Windows)")
    if capture:
        full_cmd = ["su", "-c", cmd]
    else:
        full_cmd = ["su", "-c", f"{cmd} >/dev/null 2>&1"]
    try:
        result = subprocess.run(
            full_cmd, capture_output=True, text=True, timeout=timeout, shell=False
        )
        if result.returncode not in (0, 1, 255, -9, 143):
            sys.stdout.write(f"  [DEBUG] run_root rc={result.returncode}: {cmd[:80]}\n")
            sys.stdout.flush()
        return result
    except subprocess.TimeoutExpired as e:
        raise DatabaseError(f"Command timed out: {cmd}") from e


def su_sqlite(query: str, *args) -> str:
    """Execute SQLite query via su."""
    if platform.system() == "Windows":
        raise DatabaseError("SQLite operations require Android/Termux environment (su not available on Windows)")
    if args:
        query = query % tuple("'" + str(a).replace("'", "''") + "'" for a in args)
    db_path = get_db_path()
    cmd = f"sqlite3 {db_path} {shlex.quote(query)} 2>/dev/null"
    result = subprocess.run(["su", "-c", cmd], capture_output=True, text=True)
    if result.returncode != 0:
        raise DatabaseError(f"SQL error: {result.stderr}")
    return result.stdout.strip()


def su_sqlite_many(queries: list[str]) -> str:
    """Execute multiple SQLite queries in one transaction via su."""
    if platform.system() == "Windows":
        raise DatabaseError("SQLite operations require Android/Termux environment (su not available on Windows)")
    sql = "BEGIN TRANSACTION;\n" + ";\n".join(queries) + ";\nCOMMIT;"
    db_path = get_db_path()
    cmd = f"sqlite3 {db_path} {shlex.quote(sql)} 2>/dev/null"
    result = subprocess.run(["su", "-c", cmd], capture_output=True, text=True)
    if result.returncode != 0:
        raise DatabaseError(f"SQL error: {result.stderr}")
    return result.stdout.strip()


def get_package_uid() -> int:
    """Get UID from Android package directory ownership."""
    result = run_root(f"stat -c %u /data/data/{PACKAGE_NAME}")
    if result.returncode != 0 or not result.stdout.strip():
        raise DatabaseError(f"Failed to get package UID from stat")
    try:
        return int(result.stdout.strip())
    except ValueError as e:
        raise DatabaseError(f"Invalid UID: {result.stdout.strip()}") from e


def write_assignments(settings: dict[str, str]) -> int:
    """Write to assignments table for ALL hooks to work."""
    queries = []
    for hook, setting_key in HOOK_TO_SETTING.items():
        if setting_key in settings:
            value = settings[setting_key]
            v_escaped = str(value).replace("'", "''")
            queries.append(
                f"INSERT OR REPLACE INTO assignments("
                f"user,category,hook,installed,used,restricted,exception,old,new) "
                f"VALUES(0,'{PACKAGE_NAME}','{hook}',-1,1,0,'','','{v_escaped}')"
            )
    if queries:
        su_sqlite_many(queries)
    return len(queries)


class DB:
    @staticmethod
    def get_settings() -> dict[str, str]:
        out = su_sqlite("SELECT name,value FROM settings WHERE user=0 AND category=%s", PACKAGE_NAME)
        settings = {}
        for line in out.split('\n'):
            if '|' in line:
                k, v = line.split('|', 1)
                settings[k] = v
        return settings

    @staticmethod
    def apply(settings: dict[str, str]) -> None:
        queries = []
        for k, v in settings.items():
            v_escaped = str(v).replace("'", "''")
            queries.append(
                f"INSERT OR REPLACE INTO settings(user,category,name,value) "
                f"VALUES(0,'{PACKAGE_NAME}','{k}','{v_escaped}')"
            )
        if queries:
            for attempt in range(3):
                try:
                    su_sqlite_many(queries)
                    sys.stdout.write(f"  Applied {len(queries)} settings\n")
                    sys.stdout.flush()
                    break
                except DatabaseError as e:
                    if "database is locked" in str(e) and attempt < 2:
                        wait = (attempt + 1) * 2
                        sys.stdout.write(f"  DB locked, retrying in {wait}s...\n")
                        sys.stdout.flush()
                        time.sleep(wait)
                    else:
                        raise
        uid = get_package_uid()
        count = write_assignments(settings)
        sys.stdout.write(f"  Applied {count} assignment hooks\n")
        sys.stdout.flush()

    @staticmethod
    def backup(name: str | None = None) -> Path:
        settings = DB.get_settings()
        if not name:
            name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        prof = {"name": name, "created": datetime.now().isoformat(), "package": PACKAGE_NAME, "settings": settings}
        p = PROFILES_DIR / f"{name}.json"
        PROFILES_DIR.mkdir(exist_ok=True)
        with open(p, 'w') as f: json.dump(prof, f, indent=2)
        sys.stdout.write(f"  Saved: {p}\n")
        sys.stdout.flush()
        return p

    @staticmethod
    def load(name: str) -> Profile | None:
        p = PROFILES_DIR / f"{name}.json"
        if not p.exists():
            sys.stdout.write(f"  Not found: {name}\n")
            sys.stdout.flush()
            return None
        with open(p) as f: data = json.load(f)
        return Profile.from_dict(data)

    @staticmethod
    def list() -> list[dict[str, Any]]:
        PROFILES_DIR.mkdir(exist_ok=True)
        res = []
        for f in PROFILES_DIR.glob("*.json"):
            try:
                with open(f) as pf: d = json.load(pf)
                res.append({"name": d.get("name", f.stem), "created": d.get("created","?"), "count": len(d.get("settings",{})), "device": d.get("device", "?"), "file": f.name})
            except Exception: pass
        return res

    @staticmethod
    def delete(name: str) -> bool:
        p = PROFILES_DIR / f"{name}.json"
        if p.exists():
            p.unlink()
            return True
        return False


def get_active_profile(profiles: list[dict]) -> str | None:
    if not profiles:
        return None
    if platform.system() == "Windows":
        return None
    current = DB.get_settings()
    for p in profiles:
        prof = DB.load(p['name'])
        if not prof or not prof.settings:
            continue
        s = prof.settings
        if (s.get('device.model') == current.get('device.model') and
            s.get('unique.android.id') == current.get('unique.android.id') and
            s.get('unique.drm.id') == current.get('unique.drm.id')):
            return p['name']
    return None