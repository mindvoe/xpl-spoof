"""Main entry point for XPL Profile Manager."""

import sys
import subprocess
import shutil
import platform
import os
import json
import datetime
from xpl_manager.config import (
    DB_PATH_WINDOWS, PACKAGE_NAME, VERSION, APP_NAME, MARKER, PROFILES_DIR,
    ORANGE, WHITE, DIM, RED, GREEN, CYAN, YELLOW
)
from xpl_manager.commands import COMMANDS
from xpl_manager.ui import console
from xpl_manager.database import DB, get_active_profile, get_db_path
from xpl_manager.generators import generate_profile
from xpl_manager.shell import pre_apply_workflow
from xpl_manager.devices import DEVICE_PROFILES


def check_database() -> bool:
    if platform.system() == "Windows":
        return True
    if not shutil.which("su"):
        return True
    try:
        subprocess.run(
            ["su", "-c", f"test -f {get_db_path()}"],
            check=True, capture_output=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def print_help():
    console.print(f"\n[{ORANGE}]{MARKER}[/] [{WHITE}]{APP_NAME}[/]  [{DIM}]v{VERSION}[/]")
    console.print(f"  Target: {PACKAGE_NAME}")
    console.print(f"  DB:     {get_db_path()}")
    console.print(f"  Profiles: {PROFILES_DIR}\n")
    for cmd, (_, desc) in COMMANDS.items():
        console.print(f"  [{ORANGE}]{cmd:<12}[/] {desc}")
    console.print()


def interactive_menu():
    """Minimal interactive menu - only List/Apply, Regen, Delete."""
    is_termux = platform.system() == "Linux" and os.path.exists("/data/data/com.termux")
    
    profiles = DB.list()
    active = get_active_profile(profiles)

    while True:
        if is_termux:
            print()
            print(f"> {APP_NAME} v{VERSION}")
            print(f"  Target: {PACKAGE_NAME}")
            print(f"  Profiles: {len(profiles)}  Active: {active or 'none'}")
            print()
            print("  1  List & Apply Profile")
            print("  2  Full Regeneration (regen)")
            print("  3  Delete Profile(s)")
            print("  0  Exit")
            print()
            choice = input("Choice > ").strip().lower()
        else:
            console.print()
            console.print(f"[{ORANGE}]{MARKER}[/] [{WHITE}]{APP_NAME}[/]  [{DIM}]v{VERSION}[/]")
            console.print(f"  Target: {PACKAGE_NAME}")
            console.print(f"  Profiles: {len(profiles)}  [{GREEN}]Active: {active or 'none'}[/]\n")
            for key, desc in [
                ("1", "List & Apply Profile"),
                ("2", "Full Regeneration (regen)"),
                ("3", "Delete Profile(s)"),
                ("0", "Exit"),
            ]:
                console.print(f"  [{ORANGE}]{key}[/]  {desc}")
            console.print()
            choice = console.input(f"[{ORANGE}]{MARKER}[/] [{WHITE}]Choice[/] [{DIM}]>[/] ").strip().lower()

        if choice in ("0", "q", "quit", "exit"):
            if is_termux: print("Goodbye!")
            else: console.print(f"[{ORANGE}]Goodbye![/]")
            break

        elif choice == "1":
            # List & Apply
            if not profiles:
                if is_termux: print("No profiles found. Generate one first!")
                else: console.print(f"[{YELLOW}]No profiles found. Generate one first![/]")
                continue
            sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
            if is_termux:
                for i, p in enumerate(sorted_profiles, 1):
                    created = p.get('created', '?')
                    if created != '?': created = created[:19].replace('T', ' ')
                    marker = " [ACTIVE]" if p['name'] == active else ""
                    print(f"  {i}  {p['name']}{marker}")
                    print(f"      Device: {p.get('device','?'):<12}  Created: {created}  Settings: {p['count']}")
                print()
                sel = input("Select number to apply (Enter to cancel): ").strip()
            else:
                for i, p in enumerate(sorted_profiles, 1):
                    created = p.get('created', '?')
                    if created != '?': created = created[:19].replace('T', ' ')
                    marker = " [ACTIVE]" if p['name'] == active else ""
                    console.print(f"  [{ORANGE}]{i}[/] {p['name']}{marker}")
                    console.print(f"      Device: {p.get('device','?'):<12}  Created: {created}  Settings: {p['count']}")
                console.print()
                sel = console.input("Select number to apply (Enter to cancel): ").strip()
            if sel:
                try:
                    idx = int(sel) - 1
                    if 0 <= idx < len(sorted_profiles):
                        prof_name = sorted_profiles[idx]['name']
                        if is_termux: print(f"\nApplying: {prof_name}")
                        else: console.print(f"\n  Applying: {prof_name}")
                        prof = DB.load(prof_name)
                        if prof:
                            pre_apply_workflow()
                            DB.apply(prof.settings)
                            if is_termux: print("[OK] Profile applied!")
                            else: console.print(f"[{GREEN}][OK][/] Profile applied!")
                except ValueError:
                    if is_termux: print("Invalid input")
                    else: console.print(f"[{RED}]Invalid input[/]")

        elif choice == "2":
            # Full regeneration with auto-save
            if is_termux: print(f"\nFull Account Regeneration")
            else: console.print(f"\n[{ORANGE}]{MARKER}[/] [{WHITE}]Full Account Regeneration[/]")
            pre_apply_workflow()
            if is_termux: print("[OK] Cache cleared")
            else: console.print(f"[{GREEN}][OK][/] Cache cleared")
            prof = generate_profile(name="regen_" + datetime.datetime.now().strftime('%H%M%S'))
            if is_termux: print(f"[OK] Generated: {prof['name']}")
            else: console.print(f"[{GREEN}][OK][/] Generated: {prof['name']}")
            DB.apply(prof['settings'])
            # Auto-save
            path = PROFILES_DIR / f"{prof['name']}.json"
            PROFILES_DIR.mkdir(exist_ok=True)
            with open(path, 'w') as f: json.dump(prof, f, indent=2)
            if is_termux:
                print(f"[OK] Saved: {path}")
                print("[OK] Regeneration complete!")
            else:
                console.print(f"[{GREEN}][OK][/] Saved: {path}")
                console.print(f"[{GREEN}][OK][/] Regeneration complete!")

        elif choice == "3":
            # Delete
            if not profiles:
                if is_termux: print("No profiles to delete")
                else: console.print(f"[{YELLOW}]No profiles to delete[/]")
                continue
            sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
            if is_termux:
                for i, p in enumerate(sorted_profiles, 1):
                    created = p.get('created', '?')
                    if created != '?': created = created[:19].replace('T', ' ')
                    print(f"  {i}  {p['name']}  ({created})")
                print()
                sel = input("Select numbers to delete (space-separated, e.g. 1 3): ").strip()
            else:
                for i, p in enumerate(sorted_profiles, 1):
                    created = p.get('created', '?')
                    if created != '?': created = created[:19].replace('T', ' ')
                    console.print(f"  [{ORANGE}]{i}[/] {p['name']}  ({created})")
                console.print()
                sel = console.input("Select numbers to delete (space-separated, e.g. 1 3): ").strip()
            if not sel: continue
            try:
                indices = [int(x)-1 for x in sel.split()]
                to_delete = [sorted_profiles[i]['name'] for i in indices if 0 <= i < len(sorted_profiles)]
                if not to_delete:
                    if is_termux: print("No valid profiles selected")
                    else: console.print(f"[{YELLOW}]No valid profiles selected[/]")
                    continue
                if is_termux:
                    print(f"\nWill delete {len(to_delete)} profile(s):")
                    for name in to_delete: print(f"  - {name}")
                    confirm = input("Confirm? [y/N]: ").strip().lower()
                else:
                    console.print(f"\n[{RED}]Will delete {len(to_delete)} profile(s):[/]")
                    for name in to_delete: console.print(f"  - {name}")
                    from rich.prompt import Confirm
                    confirm = "y" if Confirm.ask("Confirm?") else "n"
                if confirm in ("y", "yes"):
                    for name in to_delete:
                        if DB.delete(name):
                            if is_termux: print(f"  Deleted: {name}")
                            else: console.print(f"  [{GREEN}]Deleted:[/] {name}")
                    if is_termux: print("Done!")
                    else: console.print(f"[{GREEN}]Done![/]")
                else:
                    if is_termux: print("Cancelled")
                    else: console.print(f"[{YELLOW}]Cancelled[/]")
            except ValueError:
                if is_termux: print("Invalid input")
                else: console.print(f"[{RED}]Invalid input[/]")

        # Refresh
        profiles = DB.list()
        active = get_active_profile(profiles)

        if choice in "123":
            if is_termux: input("\nPress Enter to continue...")
            else: console.input("\nPress Enter to continue...")


def main():
    if len(sys.argv) < 2:
        if not check_database():
            console.print(f"[{RED}]XPL database not found: {get_db_path()}[/]")
            console.print(f"  Make sure XPrivacyLua is installed and root access is granted.")
            sys.exit(1)
        interactive_menu()
        sys.exit(0)

    cmd = sys.argv[1]

    if cmd in ("-h", "--help", "help"):
        print_help()
        sys.exit(0)

    if cmd not in COMMANDS:
        console.print(f"[{RED}]Unknown command: {cmd}[/]")
        print_help()
        sys.exit(1)

    if cmd not in ("alias", "devices", "help"):
        if not check_database():
            console.print(f"[{RED}]XPL database not found: {get_db_path()}[/]")
            console.print(f"  Make sure XPrivacyLua is installed and root access is granted.")
            sys.exit(1)

    try:
        COMMANDS[cmd][0](sys.argv[2:])
    except KeyboardInterrupt:
        console.print(f"\n[{ORANGE}]Cancelled[/]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[{RED}]Error: {e}[/]")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()