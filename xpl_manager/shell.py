"""Shell operations for game and XPL management."""

import shlex
import subprocess
import time
import sys
from xpl_manager.config import (
    PACKAGE_NAME,
    XPL_PACKAGE,
    GUEST_PREFS_TO_DELETE,
    GUEST_DBS_TO_DELETE,
    GUEST_DIRS_TO_DELETE,
)
from xpl_manager.database import run_root


def run_adb(cmd: str, timeout: int = 30) -> subprocess.CompletedProcess:
    """Run ADB am command via su."""
    return run_root(f"am {cmd}", timeout=timeout, capture=False)


def force_stop_game() -> None:
    """Force stop the target game."""
    run_adb(f"force-stop {PACKAGE_NAME}")
    run_root(f"pkill -9 -f {shlex.quote(PACKAGE_NAME)}", capture=False)
    time.sleep(0.5)


def force_stop_xpl() -> None:
    """Force stop XPrivacyLua."""
    run_adb(f"force-stop {XPL_PACKAGE}")
    time.sleep(0.5)


def clear_guest_cache() -> None:
    """Clear guest-specific cache while preserving game assets."""
    prefs_dir = f"/data/data/{PACKAGE_NAME}/shared_prefs"

    # Delete specific preference files
    for pref in GUEST_PREFS_TO_DELETE:
        path = f"{prefs_dir}/{pref}"
        run_root(f"rm -f {shlex.quote(path)}", capture=False)

    data_dir = f"/data/data/{PACKAGE_NAME}"

    # Delete databases matching patterns
    for db_pattern in GUEST_DBS_TO_DELETE:
        run_root(f"find {shlex.quote(data_dir)} -name {shlex.quote(db_pattern)} -delete", capture=False)

    # Delete directories
    for dir_name in GUEST_DIRS_TO_DELETE:
        path = f"{data_dir}/{dir_name}"
        run_root(f"rm -rf {shlex.quote(path)}", capture=False)

    # Additional cache clearing for guest account
    patterns = [
        "*RIVER*", "*LOGIN*", "*GUEST*", "*RIVERSDK*",
        "*Auth*", "*Token*", "*Session*", "*river*",
    ]
    for pattern in patterns:
        run_root(f"find {shlex.quote(prefs_dir)} -name {shlex.quote(pattern)} -delete", capture=False)

    # Clear databases
    run_root(f"find {shlex.quote(data_dir)} -name '*.db' -path '*/databases/*' -delete", capture=False)
    run_root(f"find {shlex.quote(data_dir)} -name 'RiverSDK*' -delete", capture=False)
    run_root(f"find {shlex.quote(data_dir)} -name 'WebOperations*' -delete", capture=False)
    run_root(f"find {shlex.quote(data_dir)} -name 'River*' -delete", capture=False)

    # Clear webview/cache directories
    extra_dirs = ["cache", "code_cache", "no_backup"]
    for dir_name in extra_dirs:
        path = f"{data_dir}/{dir_name}"
        run_root(f"rm -rf {shlex.quote(path)}", capture=False)

    # Clear unity/unity3d cache if exists
    run_root(f"find {shlex.quote(data_dir)} -name '*unity*' -type d -exec rm -rf {{}} +", capture=False)
    run_root(f"find {shlex.quote(data_dir)} -name '*Unity*' -type d -exec rm -rf {{}} +", capture=False)


def reload_xpl() -> None:
    """Force XPL to reload hooks by restarting the module."""
    run_root(f"pkill -9 -f {shlex.quote(XPL_PACKAGE)}", capture=False)
    time.sleep(1)
    run_adb(f"startservice {XPL_PACKAGE}/.VXP")
    time.sleep(1)


def pre_apply_workflow() -> None:
    """Run the required workflow before applying a profile."""
    sys.stdout.write("  Stopping game...\n")
    sys.stdout.flush()
    force_stop_game()
    
    sys.stdout.write("  Stopping XPL...\n")
    sys.stdout.flush()
    force_stop_xpl()
    
    sys.stdout.write("  Clearing guest cache...\n")
    sys.stdout.flush()
    clear_guest_cache()
    
    sys.stdout.write("  Reloading XPL module...\n")
    sys.stdout.flush()
    reload_xpl()
    
    sys.stdout.write("  Pre-apply workflow complete\n")
    sys.stdout.flush()