"""Command implementations for CLI mode."""

import sys
import json
import datetime
from xpl_manager.database import DB, get_active_profile
from xpl_manager.ui import console, ORANGE, WHITE, DIM, RED, GREEN, YELLOW
from xpl_manager.shell import pre_apply_workflow
from xpl_manager.generators import generate_profile
from xpl_manager.devices import DEVICE_PROFILES, DEVICE_PROFILES_BY_ID
from xpl_manager.config import PACKAGE_NAME, PROFILES_DIR


def cmd_list(args: list[str]) -> None:
    """List all profiles."""
    profiles = DB.list()
    if not profiles:
        console.print(f"[{YELLOW}]No profiles found. Use 'gen' to create one.[/]")
        return

    sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
    console.print(f"\n[{ORANGE}]{'>'}[/] [{WHITE}]Profiles[/] (sorted by date, newest first)")

    for i, p in enumerate(sorted_profiles, 1):
        created = p.get('created', '?')
        if created != '?':
            created = created[:19].replace('T', ' ')
        marker = " [ACTIVE]" if p['name'] == get_active_profile(profiles) else ""
        console.print(f"  [{ORANGE}]{i}[/] {p['name']}{marker}")
        console.print(f"      Device: {p.get('device','?'):<12}  Created: {created}  Settings: {p['count']}")


def cmd_gen(args: list[str]) -> None:
    """Generate a new profile."""
    dev_id = args[0] if args else None
    device = DEVICE_PROFILES_BY_ID.get(dev_id) if dev_id else None

    if device is None and dev_id:
        console.print(f"[{RED}]Unknown device: {dev_id}[/]")
        console.print("Available: " + ", ".join(DEVICE_PROFILES_BY_ID.keys()))
        return

    prof = generate_profile(device)
    path = PROFILES_DIR / f"{prof['name']}.json"
    PROFILES_DIR.mkdir(exist_ok=True)

    with open(path, 'w') as f:
        json.dump(prof, f, indent=2)

    console.print(f"\n[{GREEN}][OK][/] Profile Generated")
    console.print(f"  Name:     {prof['name']}")
    console.print(f"  Device:   {prof['device']} (Android {prof['android']})")
    console.print(f"  Settings: {len(prof['settings'])}")
    console.print(f"  Path:     {path}")


def cmd_apply(args: list[str]) -> None:
    """Apply a profile."""
    if not args:
        console.print(f"[{RED}]Usage: apply <name> [--no-confirm][/]")
        return

    prof_name = args[0]
    no_confirm = "--no-confirm" in args

    prof = DB.load(prof_name)
    if not prof:
        return

    console.print(f"\n[{ORANGE}]{'>'}[/] [{WHITE}]Applying Profile[/]")
    console.print(f"  Name:     {prof.name}")
    console.print(f"  Settings: {len(prof.settings)}")

    if not no_confirm and sys.stdin.isatty():
        from rich.prompt import Confirm
        if not Confirm.ask("  Confirm?"):
            console.print(f"[{YELLOW}]Cancelled[/]")
            return

    pre_apply_workflow()
    DB.apply(prof.settings)
    console.print(f"[{GREEN}][OK][/] Profile applied successfully!")


def cmd_regen(args: list[str]) -> None:
    """Full regeneration."""
    console.print(f"\n[{ORANGE}]{'>'}[/] [{WHITE}]Full Account Regeneration[/]")
    pre_apply_workflow()
    console.print(f"[{GREEN}][OK][/] Cache cleared")

    prof = generate_profile(name="regen_" + datetime.datetime.now().strftime('%H%M%S'))
    console.print(f"[{GREEN}][OK][/] Generated: {prof['name']}")
    DB.apply(prof['settings'])
    # Auto-save
    path = PROFILES_DIR / f"{prof['name']}.json"
    PROFILES_DIR.mkdir(exist_ok=True)
    with open(path, 'w') as f:
        json.dump(prof, f, indent=2)
    console.print(f"[{GREEN}][OK][/] Saved: {path}")
    console.print(f"[{GREEN}][OK][/] Regeneration complete!")


def cmd_backup(args: list[str]) -> None:
    """Backup current profile."""
    name = args[0] if args else None
    path = DB.backup(name)
    console.print(f"[{GREEN}][OK][/] Backup saved: {path}")


def cmd_current(args: list[str]) -> None:
    """Show current settings."""
    settings = DB.get_settings()
    console.print(f"\n[{ORANGE}]{'>'}[/] [{WHITE}]Current Settings[/] (Package: {PACKAGE_NAME})")
    console.print(f"  Total: {len(settings)} settings")
    for k in sorted(settings.keys()):
        console.print(f"  {k} = {settings[k]}")


def cmd_devices(args: list[str]) -> None:
    """List available devices."""
    console.print(f"\n[{ORANGE}]{'>'}[/] [{WHITE}]Available Device Profiles[/]")
    for d in DEVICE_PROFILES:
        builds = ",".join(d.builds.keys())
        console.print(f"  {d.id}: {d.manufacturer} {d.model} ({d.soc})")
        console.print(f"      Android: {builds}")


def cmd_export(args: list[str]) -> None:
    """Export profile to file."""
    if not args:
        console.print(f"[{RED}]Usage: export <name> [out][/]")
        return

    prof = DB.load(args[0])
    if not prof:
        return

    out = args[1] if len(args) > 1 else f"{prof.name}_export.json"
    with open(out, 'w') as f:
        json.dump(prof.to_dict(), f, indent=2)
    console.print(f"[{GREEN}][OK][/] Exported to: {out}")


def cmd_import(args: list[str]) -> None:
    """Import profile from file."""
    if not args:
        console.print(f"[{RED}]Usage: import <file>[/]")
        return

    with open(args[0]) as f:
        data = json.load(f)

    if "settings" not in data:
        console.print(f"[{RED}]Invalid profile format[/]")
        return

    data["name"] = data.get("name", __import__('pathlib').Path(args[0]).stem)
    data["created"] = datetime.datetime.now().isoformat()

    path = PROFILES_DIR / f"{data['name']}.json"
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)
    console.print(f"[{GREEN}][OK][/] Imported: {data['name']}")


def cmd_delete(args: list[str]) -> None:
    """Delete profile(s)."""
    if not args:
        console.print(f"[{RED}]Usage: delete <name> [name...][/]")
        return

    deleted = 0
    for name in args:
        if DB.delete(name):
            console.print(f"  [{GREEN}]Deleted:[/] {name}")
            deleted += 1
        else:
            console.print(f"  [{YELLOW}]Not found:[/] {name}")
    console.print(f"[{GREEN}]Done! Deleted {deleted} profile(s)[/]")


def cmd_alias(args: list[str]) -> None:
    """Print shell aliases."""
    console.print(f"\n[{ORANGE}]{'>'}[/] [{WHITE}]Shell Aliases[/]")
    alias = f'''# XPL Profile Manager aliases
alias xpl='python3 -m xpl_manager'
alias xpl-regen='python3 -m xpl_manager regen'
alias xpl-list='python3 -m xpl_manager list'
alias xpl-current='python3 -m xpl_manager current'
'''
    console.print(alias)
    console.print(f"[{DIM}]Add to ~/.bashrc:[/]")
    console.print(f"  echo 'alias xpl=\"python3 -m xpl_manager\"' >> ~/.bashrc")
    console.print(f"  source ~/.bashrc")


COMMANDS = {
    "list": (cmd_list, "List profiles"),
    "gen": (cmd_gen, "Generate profile [device_id]"),
    "apply": (cmd_apply, "Apply profile <name> [--no-confirm]"),
    "regen": (cmd_regen, "Full regen: stop, clear cache, randomize + save"),
    "backup": (cmd_backup, "Backup current [name]"),
    "current": (cmd_current, "Show current settings"),
    "devices": (cmd_devices, "List device profiles"),
    "export": (cmd_export, "Export profile <name> [out]"),
    "import": (cmd_import, "Import profile <file>"),
    "delete": (cmd_delete, "Delete profile(s) <name...>"),
    "alias": (cmd_alias, "Print bashrc aliases"),
}