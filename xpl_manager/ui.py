"""Rich-based UI for XPL Profile Manager (inspired by MiTool)."""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.align import Align
from rich.columns import Columns
from rich import box
from typing import Any
from xpl_manager.config import VERSION, APP_NAME, ORANGE, WHITE, DIM, RED, GREEN, CYAN, YELLOW, MAGENTA, PACKAGE_NAME, MARKER
from xpl_manager.database import DB, get_active_profile
from xpl_manager.models import Profile
from xpl_manager.devices import DEVICE_PROFILES, DEVICE_PROFILES_BY_ID
from xpl_manager.generators import generate_profile


console = Console()


def print_header():
    """Print the application header (MiTool style)."""
    console.print()
    console.print(f"[{ORANGE}]{MARKER}[/] [{WHITE}]{APP_NAME}[/]  [{DIM}]v{VERSION}[/]")
    console.print(f"  [{DIM}]Target: {PACKAGE_NAME}[/]\n")


def print_menu():
    """Print the main menu."""
    console.print(f"[{ORANGE}]{MARKER}[/] [{WHITE}]Operations[/]\n")

    menu_items = [
        ("1", "List & Apply Profile", f"({len(DB.list())} profiles)"),
        ("2", "Generate New Profile", "Pick device"),
        ("3", "Full Regeneration (regen)", "New account"),
        ("4", "Backup Current Profile", "Custom name"),
        ("5", "Delete Profile(s)", "Multi-select"),
        ("6", "View Current Settings", ""),
        ("7", "Verify Assignments", ""),
        ("0", "Quit", ""),
    ]

    for key, desc, info in menu_items:
        console.print(f"  [{ORANGE}]{key}[/]  {desc}", end="")
        if info:
            console.print(f"  [{DIM}]{info}[/]", end="")
        console.print()

    console.print()


def get_choice() -> str:
    """Get user choice from input."""
    try:
        return Prompt.ask(
            f"[{ORANGE}]{MARKER}[/] [{WHITE}]Choice[/] [{DIM}]›[/]",
            choices=["0", "1", "2", "3", "4", "5", "6", "7", "q"],
            show_choices=False,
        ).strip().lower()
    except (KeyboardInterrupt, EOFError):
        console.print(f"\n[{ORANGE}]Cancelled[/]")
        raise SystemExit(0)


def show_profiles_table(profiles: list[dict], active_name: str | None = None, delete_mode: bool = False):
    """Display profiles in a rich table."""
    if not profiles:
        console.print(Panel("No profiles found. Generate one first!", style=YELLOW))
        return

    table = Table(box=box.ROUNDED, show_header=True, header_style=f"bold {CYAN}")
    table.add_column("#", style=DIM, width=4)
    table.add_column("Name", style=WHITE)
    table.add_column("Device", style=CYAN, width=16)
    table.add_column("Created", style=DIM, width=20)
    table.add_column("Settings", style=GREEN, justify="right", width=8)
    table.add_column("Status", style=YELLOW, width=10)

    sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)

    for i, p in enumerate(sorted_profiles, 1):
        is_active = p['name'] == active_name
        created = p.get('created', '?')
        if created != '?':
            created = created[:19].replace('T', ' ')

        status = ""
        if is_active:
            status = "[ACTIVE]"
        elif delete_mode and p.get('selected', False):
            status = "[OK] SELECTED"

        name_style = WHITE
        if is_active:
            name_style = GREEN
        elif delete_mode and p.get('selected', False):
            name_style = RED

        table.add_row(
            str(i),
            Text(p['name'], style=name_style),
            p.get('device', '?'),
            created,
            str(p['count']),
            status,
        )

    title = "Select Profiles to Delete (Space: toggle)" if delete_mode else "Select Profile to Apply"
    console.print(Panel(table, title=f"[{ORANGE}]{MARKER}[/] [{WHITE}]{title}[/]", border_style=ORANGE))


def select_profile_action(profiles: list[dict], active_name: str | None) -> str | None:
    """Handle profile selection for apply/delete."""
    sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)

    while True:
        show_profiles_table(profiles, active_name)
        choice = Prompt.ask(
            "Enter number to select, 'a' to apply, 'q' to quit",
            default="q"
        )

        if choice.lower() in ('q', 'quit', 'exit'):
            return None

        if choice.lower() == 'a':
            # Apply selected or current
            selected = [p for p in profiles if p.get('selected', False)]
            if selected:
                return selected[0]['name']
            # No selection, apply highlighted
            try:
                idx = int(Prompt.ask("Profile number to apply", default="1")) - 1
                if 0 <= idx < len(sorted_profiles):
                    return sorted_profiles[idx]['name']
            except ValueError:
                pass
            continue

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(sorted_profiles):
                # Toggle selection
                prof_name = sorted_profiles[idx]['name']
                for p in profiles:
                    if p['name'] == prof_name:
                        p['selected'] = not p.get('selected', False)
                        break
        except ValueError:
            console.print(f"[{RED}]Invalid input[/]")


def select_device() -> str | None:
    """Show device selection menu."""
    console.print()
    table = Table(box=box.ROUNDED, show_header=True, header_style=f"bold {CYAN}")
    table.add_column("#", style=DIM, width=4)
    table.add_column("Device", style=WHITE)
    table.add_column("SoC", style=CYAN)
    table.add_column("Android", style=GREEN)

    for i, d in enumerate(DEVICE_PROFILES, 1):
        builds = ",".join(d.builds.keys())
        table.add_row(str(i), f"{d.manufacturer} {d.model}", d.soc, builds)

    console.print(Panel(table, title=f"[{ORANGE}]{MARKER}[/] [{WHITE}]Select Device Profile[/]", border_style=ORANGE))

    try:
        choice = Prompt.ask("Enter number (Enter for random)", default="")
        if not choice:
            return None
        idx = int(choice) - 1
        if 0 <= idx < len(DEVICE_PROFILES):
            return DEVICE_PROFILES[idx].id
    except (ValueError, KeyboardInterrupt, EOFError):
        pass
    return None


def generate_profile_ui(device_id: str | None = None):
    """Generate a new profile."""
    from xpl_manager.database import DB

    device = DEVICE_PROFILES_BY_ID.get(device_id) if device_id else None
    if device is None:
        device_id = select_device()
        if device_id:
            device = DEVICE_PROFILES_BY_ID.get(device_id)

    prof = generate_profile(device)
    path = DB.PROFILES_DIR / f"{prof['name']}.json"
    DB.PROFILES_DIR.mkdir(exist_ok=True)

    import json
    with open(path, 'w') as f:
        json.dump(prof, f, indent=2)

    console.print(f"\n[{GREEN}][OK][/] Profile generated:")
    console.print(f"  Name:     {prof['name']}")
    console.print(f"  Device:   {prof['device']} (Android {prof['android']})")
    console.print(f"  Settings: {len(prof['settings'])}")
    console.print(f"  Path:     {path}")


def backup_profile_ui():
    """Backup current profile."""
    from xpl_manager.database import DB

    name = Prompt.ask("Backup name (Enter for auto)", default="")
    path = DB.backup(name if name else None)
    console.print(f"[{GREEN}][OK][/] Backup saved: {path}")


def delete_profiles_ui(profiles: list[dict]):
    """Delete selected profiles."""
    from xpl_manager.database import DB

    selected = [p for p in profiles if p.get('selected', False)]
    if not selected:
        console.print(f"[{YELLOW}]No profiles selected[/]")
        return

    console.print(f"\n[{RED}]Will delete {len(selected)} profile(s):[/]")
    for p in selected:
        console.print(f"  - {p['name']}")

    if Confirm.ask("Confirm deletion?"):
        for p in selected:
            if DB.delete(p['name']):
                console.print(f"  [{GREEN}]Deleted:[/] {p['name']}")
        console.print(f"[{GREEN}]Done![/]")
    else:
        console.print(f"[{YELLOW}]Cancelled[/]")


def view_current_settings():
    """View current XPL settings."""
    from xpl_manager.database import DB

    settings = DB.get_settings()
    console.print(f"\n[{CYAN}]Current Settings[/] (Total: {len(settings)})")

    table = Table(box=box.ROUNDED, show_header=True, header_style=f"bold {CYAN}")
    table.add_column("Key", style=WHITE)
    table.add_column("Value", style=DIM)

    for k in sorted(settings.keys()):
        table.add_row(k, settings[k])

    console.print(Panel(table, border_style=CYAN))


def verify_assignments():
    """Verify assignments table."""
    from xpl_manager.database import run_root, PACKAGE_NAME

    out = run_root(f"sqlite3 /data/misc/xplex-*/xlua.db \"SELECT category, hook, new FROM assignments WHERE category LIKE '%roworld%';\"")

    console.print(f"\n[{CYAN}]Hook Assignments[/]")

    table = Table(box=box.ROUNDED, show_header=True, header_style=f"bold {CYAN}")
    table.add_column("Hook", style=WHITE)
    table.add_column("Value", style=DIM)

    count = 0
    for line in out.split('\n'):
        if '|' in line:
            parts = line.split('|', 2)
            if len(parts) == 3:
                _, hook, new = parts
                table.add_row(hook, new)
                count += 1

    console.print(Panel(table, border_style=CYAN))
    console.print(f"[{GREEN}]Total: {count} hooks assigned[/]")


def full_regeneration():
    """Full account regeneration."""
    from xpl_manager.database import DB
    from xpl_manager.shell import pre_apply_workflow
    from xpl_manager.generators import generate_profile

    console.print(f"\n[{ORANGE}]{MARKER}[/] [{WHITE}]Full Account Regeneration[/]")

    pre_apply_workflow()
    console.print(f"[{GREEN}][OK][/] Cache cleared")

    prof = generate_profile(name="regen_" + __import__('datetime').datetime.now().strftime('%H%M%S'))
    console.print(f"[{GREEN}][OK][/] Generated: {prof['name']}")

    DB.apply(prof['settings'])
    console.print(f"[{GREEN}][OK][/] Regeneration complete!")


def run_tui():
    """Run the interactive TUI loop."""
    from xpl_manager.shell import pre_apply_workflow
    from xpl_manager.database import DB, get_active_profile
    from xpl_manager.generators import generate_profile

    while True:
        profiles = DB.list()
        active = get_active_profile(profiles)

        print_header()
        print_menu()

        choice = get_choice()

        if choice in ("0", "q", "quit", "exit"):
            console.print(f"[{ORANGE}]Goodbye![/]")
            break

        elif choice == "1":
            # List & Apply
            while True:
                profiles = DB.list()
                active = get_active_profile(profiles)
                show_profiles_table(profiles, active)

                choice = Prompt.ask(
                    "Enter number to apply, 'q' to return",
                    default="q"
                )
                if choice.lower() in ('q', 'quit', 'exit'):
                    break
                try:
                    idx = int(choice) - 1
                    sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
                    if 0 <= idx < len(sorted_profiles):
                        prof_name = sorted_profiles[idx]['name']
                        console.print(f"\n  Applying: {prof_name}")
                        prof = DB.load(prof_name)
                        if prof:
                            pre_apply_workflow()
                            DB.apply(prof.settings)
                            console.print(f"[{GREEN}][OK][/] Profile applied!")
                        break
                except ValueError:
                    console.print(f"[{RED}]Invalid input[/]")

        elif choice == "2":
            # Generate
            generate_profile_ui()

        elif choice == "3":
            # Full regeneration
            full_regeneration()

        elif choice == "4":
            # Backup
            backup_profile_ui()

        elif choice == "5":
            # Delete
            profiles = DB.list()
            if not profiles:
                console.print(f"[{YELLOW}]No profiles to delete[/]")
                continue
            # Multi-select mode
            show_profiles_table(profiles, delete_mode=True)
            selected = [p for p in profiles if p.get('selected', False)]
            console.print(f"\nSelected: {len(selected)}")
            if Confirm.ask("Delete selected?"):
                for p in selected:
                    if DB.delete(p['name']):
                        console.print(f"  [{GREEN}]Deleted:[/] {p['name']}")
                console.print(f"[{GREEN}]Done![/]")
            else:
                console.print(f"[{YELLOW}]Cancelled[/]")

        elif choice == "6":
            view_current_settings()

        elif choice == "7":
            verify_assignments()

        # Pause before next iteration
        if choice in "1234567":
            Prompt.ask("\nPress Enter to continue", default="")